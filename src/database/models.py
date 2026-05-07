import aiosqlite
import os
from ..config import config


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS monitors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(telegram_id),
    departure_station TEXT NOT NULL DEFAULT '대전',
    arrival_station TEXT NOT NULL DEFAULT '서울',
    target_date TEXT NOT NULL,
    time_from TEXT NOT NULL,
    time_to TEXT NOT NULL,
    train_type TEXT DEFAULT 'ALL',
    seat_class TEXT DEFAULT 'ALL',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(telegram_id),
    day_of_week TEXT,
    departure_time TEXT NOT NULL,
    departure_station TEXT DEFAULT '대전',
    arrival_station TEXT DEFAULT '서울',
    label TEXT
);

CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(telegram_id),
    train_date TEXT NOT NULL,
    train_time TEXT NOT NULL,
    minutes_before INTEGER DEFAULT 30,
    notified BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS trip_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(telegram_id),
    train_number TEXT,
    departure_station TEXT,
    arrival_station TEXT,
    departure_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


async def init_db() -> None:
    """Initialize the database, creating tables if needed."""
    db_dir = os.path.dirname(config.DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()
