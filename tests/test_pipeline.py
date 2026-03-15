"""Tests for the listing parsing and evaluation pipeline."""

from src.telegram_listener import parse_listing
from src.evaluator import evaluate_listing
from src.config import Criteria


SAMPLE_MESSAGE = """ZIMMERWOHNUNG, MÖBLIERT, TIEFGARAGENSTELLPATZ, RUHIGE LAGE!!!
Price: 2330.0 €
Size: 72.0m²
Location: Weißenseestr. 106, 81539 München, Obergiesing
https://www.immobilienscout24.de/expose/166225081"""

SAMPLE_TOO_EXPENSIVE = """3-ZIMMERWOHNUNG
Price: 3500.0 €
Size: 90.0m²
Location: Maximilianstr. 1, 80539 München
https://www.immobilienscout24.de/expose/999999"""

SAMPLE_TOO_SMALL = """2-ZIMMERWOHNUNG
Price: 1200.0 €
Size: 45.0m²
Location: Schleißheimerstr. 200, 80809 München
https://www.immobilienscout24.de/expose/888888"""

CRITERIA = Criteria(max_price=2500, min_size=70, min_rooms=2.5)


def test_parse_listing_valid():
    listing = parse_listing(SAMPLE_MESSAGE)
    assert listing is not None
    assert listing.price == 2330.0
    assert listing.size == 72.0
    assert listing.location == "Weißenseestr. 106, 81539 München, Obergiesing"
    assert listing.expose_id == "166225081"
    assert listing.url == "https://www.immobilienscout24.de/expose/166225081"
    assert "MÖBLIERT" in listing.title


def test_parse_listing_extracts_rooms():
    listing = parse_listing(SAMPLE_TOO_EXPENSIVE)
    assert listing is not None
    assert listing.rooms == 3.0


def test_parse_listing_no_url():
    result = parse_listing("Just some random text without a URL")
    assert result is None


def test_evaluate_passes():
    listing = parse_listing(SAMPLE_MESSAGE)
    assert listing is not None
    # Rooms is None (not in title as "X-ZIMMERWOHNUNG"), so rooms check is skipped
    result = evaluate_listing(listing, CRITERIA)
    assert result.passed is True
    assert result.reasons == []


def test_evaluate_too_expensive():
    listing = parse_listing(SAMPLE_TOO_EXPENSIVE)
    assert listing is not None
    result = evaluate_listing(listing, CRITERIA)
    assert result.passed is False
    assert any("Price too high" in r for r in result.reasons)


def test_evaluate_too_small():
    listing = parse_listing(SAMPLE_TOO_SMALL)
    assert listing is not None
    result = evaluate_listing(listing, CRITERIA)
    assert result.passed is False
    assert any("Too small" in r for r in result.reasons)


def test_evaluate_too_few_rooms():
    listing = parse_listing(SAMPLE_TOO_SMALL)  # 2 rooms
    assert listing is not None
    assert listing.rooms == 2.0
    result = evaluate_listing(listing, CRITERIA)  # min 2.5
    assert result.passed is False
    assert any("Too few rooms" in r for r in result.reasons)


if __name__ == "__main__":
    test_parse_listing_valid()
    test_parse_listing_extracts_rooms()
    test_parse_listing_no_url()
    test_evaluate_passes()
    test_evaluate_too_expensive()
    test_evaluate_too_small()
    test_evaluate_too_few_rooms()
    print("All tests passed!")
