import logging

from telegram import Bot

from .config import TelegramConfig
from .telegram_listener import Listing
from .evaluator import EvaluationResult

logger = logging.getLogger(__name__)


class Notifier:
    """Sends status notifications back to the user via Telegram."""

    def __init__(self, config: TelegramConfig):
        self.bot = Bot(token=config.bot_token)
        self.chat_id = config.chat_id

    async def notify_rejected(self, listing: Listing, result: EvaluationResult) -> None:
        reasons = "\n".join(f"  - {r}" for r in result.reasons)
        text = (
            f"REJECTED: {listing.title[:60]}\n"
            f"{listing.location}\n"
            f"{reasons}\n"
            f"{listing.url}"
        )
        await self._send(text)

    async def notify_applied(self, listing: Listing) -> None:
        text = (
            f"APPLIED: {listing.title[:60]}\n"
            f"{listing.location}\n"
            f"Price: {listing.price:.0f}€ | Size: {listing.size:.0f}m²\n"
            f"Message sent + one-pager attached\n"
            f"{listing.url}"
        )
        await self._send(text)

    async def notify_failed(self, listing: Listing, error: str) -> None:
        text = (
            f"FAILED: {listing.title[:60]}\n"
            f"{listing.location}\n"
            f"Error: {error}\n"
            f"Manual action needed: {listing.url}"
        )
        await self._send(text)

    async def notify_captcha(self, listing: Listing) -> None:
        text = (
            f"CAPTCHA: {listing.title[:60]}\n"
            f"{listing.location}\n"
            f"CAPTCHA detected — please apply manually:\n"
            f"{listing.url}"
        )
        await self._send(text)

    async def _send(self, text: str) -> None:
        try:
            await self.bot.send_message(chat_id=self.chat_id, text=text)
            logger.info("Notification sent: %s", text[:80])
        except Exception as e:
            logger.error("Failed to send notification: %s", e)
