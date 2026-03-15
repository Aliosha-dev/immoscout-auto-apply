import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class TelegramConfig:
    bot_token: str
    chat_id: str


@dataclass
class ImmoScoutConfig:
    email: str
    password: str


@dataclass
class ClaudeConfig:
    api_key: str


@dataclass
class SmtpConfig:
    host: str
    port: int
    email: str
    password: str


@dataclass
class Criteria:
    max_price: float
    min_size: float
    min_rooms: float


@dataclass
class UserProfile:
    name: str
    profession: str
    income_range: str
    intro: str
    phone: str
    email: str


@dataclass
class Config:
    telegram: TelegramConfig
    immoscout: ImmoScoutConfig
    claude: ClaudeConfig
    smtp: SmtpConfig
    criteria: Criteria
    profile: UserProfile


def load_config() -> Config:
    return Config(
        telegram=TelegramConfig(
            bot_token=os.environ["TELEGRAM_BOT_TOKEN"],
            chat_id=os.environ["TELEGRAM_CHAT_ID"],
        ),
        immoscout=ImmoScoutConfig(
            email=os.environ["IMMOSCOUT_EMAIL"],
            password=os.environ["IMMOSCOUT_PASSWORD"],
        ),
        claude=ClaudeConfig(
            api_key=os.environ["ANTHROPIC_API_KEY"],
        ),
        smtp=SmtpConfig(
            host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
            port=int(os.getenv("SMTP_PORT", "587")),
            email=os.getenv("SMTP_EMAIL", ""),
            password=os.getenv("SMTP_PASSWORD", ""),
        ),
        criteria=Criteria(
            max_price=float(os.getenv("MAX_PRICE", "2500")),
            min_size=float(os.getenv("MIN_SIZE", "70")),
            min_rooms=float(os.getenv("MIN_ROOMS", "2.5")),
        ),
        profile=UserProfile(
            name=os.environ["USER_NAME"],
            profession=os.environ["USER_PROFESSION"],
            income_range=os.environ["USER_INCOME_RANGE"],
            intro=os.environ["USER_INTRO"],
            phone=os.getenv("USER_PHONE", ""),
            email=os.getenv("USER_EMAIL", ""),
        ),
    )
