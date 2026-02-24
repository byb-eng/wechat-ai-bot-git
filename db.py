"""
db.py — SQLite 对话历史管理
"""

import sqlite3
import threading
import logging
from datetime import datetime, timedelta
from config import Config

log = logging.getLogger(__name__)
DB_PATH = "chat_history.db"
_lock = threading.Lock()

def _conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with _lock:
        c = _conn()
        c.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                who        TEXT NOT NULL,
                role       TEXT NOT NULL,
                content    TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        c.execute("CREATE INDEX IF NOT EXISTS idx_who ON messages(who)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_created ON messages(created_at)")
        c.commit()
        c.close()

def save_message(who: str, role: str, content: str):
    now = datetime.now().isoformat()
    with _lock:
        c = _conn()
        c.execute(
            "INSERT INTO messages (who, role, content, created_at) VALUES (?, ?, ?, ?)",
            (who, role, content, now)
        )
        c.commit()
        c.close()

def get_history(who: str, cfg: Config) -> list:
    with _lock:
        c = _conn()
        rows = c.execute("""
            SELECT role, content, created_at FROM messages
            WHERE who = ?
            ORDER BY id DESC
            LIMIT ?
        """, (who, cfg.HISTORY_LIMIT)).fetchall()
        c.close()

    if not rows:
        return []

    latest = datetime.fromisoformat(rows[0]["created_at"])
    if datetime.now() - latest > timedelta(hours=cfg.HISTORY_TIMEOUT_HOURS):
        log.info(f"[DB] {who} 对话超时，开启全新话题")
        return []

    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

def clear_old_history(keep_hours: int = 72):
    cutoff = (datetime.now() - timedelta(hours=keep_hours)).isoformat()
    with _lock:
        c = _conn()
        n = c.execute("DELETE FROM messages WHERE created_at < ?", (cutoff,)).rowcount
        c.commit()
        c.close()
    if n:
        log.info(f"[DB] 清理了 {n} 条远古记忆")

def clear_all_history():
    """清空所有聊天记录（物理失忆）"""
    with _lock:
        c = _conn()
        c.execute("DROP TABLE IF EXISTS messages")  # 直接把旧表炸掉
        c.commit()
        c.close()
    
    init_db()  # 重新建一张干干净净的新表
    log.info("[DB] 启动完成：已彻底清空上一轮的历史聊天记忆！")

init_db()