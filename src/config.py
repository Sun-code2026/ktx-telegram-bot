import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    TELEGRAM_BOT_TOKEN: str = os.environ["TELEGRAM_BOT_TOKEN"]
    KORAIL_ID: str = os.environ["KORAIL_ID"]
    KORAIL_PW: str = os.environ["KORAIL_PW"]
    MONITOR_INTERVAL_SECONDS: int = int(os.getenv("MONITOR_INTERVAL_SECONDS", "30"))
    DEFAULT_DEPARTURE: str = os.getenv("DEFAULT_DEPARTURE", "대전")
    DEFAULT_ARRIVAL: str = os.getenv("DEFAULT_ARRIVAL", "서울")
    DB_PATH: str = os.getenv("DB_PATH", "./data/ktx_bot.db")
    # Minimum allowed monitor interval (seconds) to avoid Korail API blocks
    MIN_MONITOR_INTERVAL: int = 20
    # Max active monitors per user
    MAX_MONITORS_PER_USER: int = 5


config = Config()
