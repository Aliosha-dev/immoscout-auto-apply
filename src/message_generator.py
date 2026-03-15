import logging

import anthropic

from .config import ClaudeConfig, UserProfile
from .telegram_listener import Listing

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are writing a short apartment application message (Bewerbungsschreiben) in German \
for someone looking for an apartment in Munich. Write 3-4 sentences that are polite, \
professional, and reference specific details of the listing. The tone should be warm \
but not overly casual. Do not use placeholder brackets — write the final message directly.\
"""


def generate_message(
    listing: Listing,
    profile: UserProfile,
    claude_config: ClaudeConfig,
) -> str:
    """Generate a personalized application message using Claude API."""
    try:
        client = anthropic.Anthropic(api_key=claude_config.api_key)

        user_prompt = (
            f"Write a short apartment application message for this listing:\n"
            f"- Title: {listing.title}\n"
            f"- Location: {listing.location}\n"
            f"- Price: {listing.price:.0f}€\n"
            f"- Size: {listing.size:.0f}m²\n\n"
            f"About the applicant:\n"
            f"- Name: {profile.name}\n"
            f"- Profession: {profile.profession}\n"
            f"- Income: {profile.income_range}\n"
            f"- Intro: {profile.intro}\n\n"
            f"Write the message in German. Keep it to 3-4 sentences."
        )

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        message = response.content[0].text.strip()
        logger.info("Generated personalized message for %s", listing.expose_id)
        return message

    except Exception as e:
        logger.warning("Claude API failed (%s), using fallback template", e)
        return _fallback_message(listing, profile)


def _fallback_message(listing: Listing, profile: UserProfile) -> str:
    """Static fallback message if Claude API is unavailable."""
    return (
        f"Sehr geehrte Damen und Herren,\n\n"
        f"mit großem Interesse habe ich Ihre Anzeige für die Wohnung "
        f"in {listing.location} gesehen. Ich bin {profile.name}, "
        f"{profile.profession}, und suche eine neue Wohnung in München. "
        f"{profile.intro}\n\n"
        f"Ich würde mich sehr über die Möglichkeit einer Besichtigung freuen. "
        f"Anbei finden Sie meine Bewerbermappe.\n\n"
        f"Mit freundlichen Grüßen,\n"
        f"{profile.name}\n"
        f"Tel: {profile.phone}\n"
        f"E-Mail: {profile.email}"
    )
