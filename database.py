import sqlite3
from datetime import datetime, timedelta

DB_PATH = "/home/ccuser/workspaces/ai-news-monitor/news.db"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _connect()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS news_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                source TEXT,
                published_at TEXT,
                raw_content TEXT,
                summary TEXT,
                importance_score INTEGER DEFAULT 5,
                category TEXT DEFAULT 'research',
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()
    finally:
        conn.close()


def save_articles(articles: list):
    conn = _connect()
    try:
        conn.executemany(
            """
            INSERT OR IGNORE INTO news_items
                (title, url, source, published_at, raw_content, summary, importance_score, category)
            VALUES
                (:title, :url, :source, :published_at, :raw_content, :summary, :importance_score, :category)
            """,
            [
                {
                    "title": a.get("title", ""),
                    "url": a.get("url", ""),
                    "source": a.get("source", ""),
                    "published_at": str(a.get("published_at", "")),
                    "raw_content": a.get("raw_content", ""),
                    "summary": a.get("summary", ""),
                    "importance_score": a.get("importance_score", 5),
                    "category": a.get("category", "research"),
                }
                for a in articles
            ],
        )
        conn.commit()
    finally:
        conn.close()


def get_recent(hours: int = 1) -> list[dict]:
    since = (datetime.utcnow() - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    conn = _connect()
    try:
        rows = conn.execute(
            """
            SELECT * FROM news_items
            WHERE created_at >= ?
            ORDER BY importance_score DESC
            """,
            (since,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_today_top(limit: int = 10) -> list[dict]:
    today = datetime.utcnow().strftime("%Y-%m-%d")
    conn = _connect()
    try:
        rows = conn.execute(
            """
            SELECT * FROM news_items
            WHERE date(created_at) = ?
            ORDER BY importance_score DESC
            LIMIT ?
            """,
            (today, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
