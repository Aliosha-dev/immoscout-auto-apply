import re
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

IMMOSCOUT_URL_PATTERN = re.compile(
    r"https?://www\.immobilienscout24\.de/expose/(\d+)"
)
PRICE_PATTERN = re.compile(r"Price:\s*([\d.,]+)\s*€")
SIZE_PATTERN = re.compile(r"Size:\s*([\d.,]+)\s*m²")
LOCATION_PATTERN = re.compile(r"Location:\s*(.+)")
ROOMS_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?)\s*-?\s*ZIMMER", re.IGNORECASE)


@dataclass
class Listing:
    title: str
    price: float
    size: float
    rooms: float | None
    location: str
    url: str
    expose_id: str


def parse_listing(text: str) -> Listing | None:
    """Parse a Telegram message into a Listing object.

    Expected format:
        TITLE LINE
        Price: 2330.0 €
        Size: 72.0m²
        Location: Street, City, District
        https://www.immobilienscout24.de/expose/123456
    """
    url_match = IMMOSCOUT_URL_PATTERN.search(text)
    if not url_match:
        logger.debug("No ImmoScout URL found in message")
        return None

    url = url_match.group(0)
    expose_id = url_match.group(1)

    price_match = PRICE_PATTERN.search(text)
    size_match = SIZE_PATTERN.search(text)
    location_match = LOCATION_PATTERN.search(text)

    if not price_match or not size_match:
        logger.warning("Could not parse price or size from message: %s", text[:100])
        return None

    # Title is the first non-empty line
    lines = [line.strip() for line in text.strip().split("\n") if line.strip()]
    title = lines[0] if lines else "Unknown"

    # Try to extract rooms from title (e.g., "2-ZIMMERWOHNUNG" or "3,5 ZIMMER")
    rooms_match = ROOMS_PATTERN.search(title)
    rooms = None
    if rooms_match:
        rooms = float(rooms_match.group(1).replace(",", "."))

    price = float(price_match.group(1).replace(",", "."))
    size = float(size_match.group(1).replace(",", "."))
    location = location_match.group(1).strip() if location_match else "Unknown"

    listing = Listing(
        title=title,
        price=price,
        size=size,
        rooms=rooms,
        location=location,
        url=url,
        expose_id=expose_id,
    )
    logger.info("Parsed listing: %s (%.0f€, %.0fm², %s)", title[:50], price, size, location)
    return listing
