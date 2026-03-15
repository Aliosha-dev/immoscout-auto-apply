import asyncio
import json
import logging
import sys
from pathlib import Path

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

from .config import load_config, Config
from .telegram_listener import parse_listing, Listing
from .evaluator import evaluate_listing
from .one_pager import generate_one_pager
from .message_generator import generate_message
from .applier import ImmoScoutApplier
from .notifier import Notifier

logger = logging.getLogger(__name__)

APPLIED_PATH = Path(__file__).parent.parent / "applied_listings.json"
PHOTO_PATH = Path(__file__).parent.parent / "templates" / "profile_photo.jpg"

# Global state
DRY_RUN = "--dry-run" in sys.argv


def _load_applied() -> set[str]:
    if APPLIED_PATH.exists():
        return set(json.loads(APPLIED_PATH.read_text()))
    return set()


def _save_applied(applied: set[str]) -> None:
    APPLIED_PATH.write_text(json.dumps(sorted(applied)))


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Main handler: receives a Telegram message, processes the listing pipeline."""
    if not update.message or not update.message.text:
        return

    config: Config = context.bot_data["config"]
    notifier: Notifier = context.bot_data["notifier"]
    applier: ImmoScoutApplier = context.bot_data["applier"]
    applied: set[str] = context.bot_data["applied"]

    text = update.message.text

    # 1. Parse
    listing = parse_listing(text)
    if not listing:
        return  # Not an ImmoScout listing message, ignore

    # 2. Duplicate check
    if listing.expose_id in applied:
        logger.info("Already applied to %s, skipping", listing.expose_id)
        return

    # 3. Evaluate
    result = evaluate_listing(listing, config.criteria)
    if not result.passed:
        await notifier.notify_rejected(listing, result)
        return

    # 4. Generate personalized message
    message = generate_message(listing, config.profile, config.claude)

    # 5. Generate one-pager PDF
    photo = str(PHOTO_PATH) if PHOTO_PATH.exists() else None
    one_pager_path = generate_one_pager(listing, config.profile, message, photo)

    if DRY_RUN:
        logger.info("DRY RUN — would apply to %s", listing.expose_id)
        logger.info("Message:\n%s", message)
        logger.info("One-pager: %s", one_pager_path)
        await notifier.notify_applied(listing)
        return

    # 6. Apply via ImmoScout24
    success = await applier.apply(listing, message, one_pager_path)

    if success:
        applied.add(listing.expose_id)
        _save_applied(applied)
        await notifier.notify_applied(listing)
    else:
        await notifier.notify_failed(
            listing, "Could not submit via ImmoScout24 contact form"
        )


def main() -> None:
    """Entry point: start the Telegram bot listener."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                Path(__file__).parent.parent / "output" / "log.txt",
                encoding="utf-8",
            ),
        ],
    )

    # Ensure output dir exists
    (Path(__file__).parent.parent / "output").mkdir(exist_ok=True)

    config = load_config()

    logger.info("Starting ImmoScout Auto-Apply Bot")
    logger.info(
        "Criteria: max %.0f€, min %.0fm², min %.1f rooms",
        config.criteria.max_price,
        config.criteria.min_size,
        config.criteria.min_rooms,
    )
    if DRY_RUN:
        logger.info("DRY RUN MODE — no actual applications will be sent")

    app = ApplicationBuilder().token(config.telegram.bot_token).build()

    # Store shared state in bot_data
    app.bot_data["config"] = config
    app.bot_data["notifier"] = Notifier(config.telegram)
    app.bot_data["applier"] = ImmoScoutApplier(config.immoscout)
    app.bot_data["applied"] = _load_applied()

    # Listen to all text messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot is listening for messages...")
    app.run_polling()


if __name__ == "__main__":
    main()
