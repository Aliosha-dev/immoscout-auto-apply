# ImmoScout Auto-Apply Bot

Automated apartment application bot for ImmoScout24. Receives new listings from a Telegram bot, evaluates them against your criteria, generates a personalized one-pager PDF and cover message, then automatically applies.

## How It Works

```
Telegram Bot (existing) → pushes new listings
       ↓
This Application
  1. Parses listing (price, size, rooms, location, URL)
  2. Evaluates against your criteria
  3. Generates personalized cover message (via Claude API)
  4. Creates a one-pager PDF tailored to the listing
  5. Applies via ImmoScout24 contact form (Playwright)
  6. Notifies you via Telegram with the result
```

## Setup

### 1. Install dependencies

```bash
pip install -e .
playwright install chromium
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your values
```

### 3. Add your profile photo (optional)

Place your photo at `templates/profile_photo.jpg` for the one-pager.

### 4. Run

```bash
# Dry run (no actual applications sent)
python -m src.main --dry-run

# Live mode
python -m src.main
```

## Configuration

All settings are in `.env`. Key values:

| Variable | Description |
|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token |
| `TELEGRAM_CHAT_ID` | Chat ID where listings are posted |
| `IMMOSCOUT_EMAIL` | ImmoScout24 login email |
| `IMMOSCOUT_PASSWORD` | ImmoScout24 login password |
| `ANTHROPIC_API_KEY` | Claude API key for message generation |
| `MAX_PRICE` | Maximum warm rent in EUR |
| `MIN_SIZE` | Minimum apartment size in m² |
| `MIN_ROOMS` | Minimum number of rooms |

## Testing

```bash
python -m pytest tests/ -v
```
