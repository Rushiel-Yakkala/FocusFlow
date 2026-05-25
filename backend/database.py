import sqlite3
import os
import time
from typing import List, Dict, Tuple, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "focusflow.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Visits table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        url TEXT NOT NULL,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        reason TEXT,
        timestamp REAL NOT NULL,
        duration_seconds INTEGER DEFAULT 0
    )
    """)
    
    # Custom Rules table (Whitelist/Blacklist override)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS rules (
        domain TEXT PRIMARY KEY,
        category TEXT NOT NULL
    )
    """)
    
    # Pomodoro Sessions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pomodoro_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        start_time REAL NOT NULL,
        end_time REAL NOT NULL,
        target_goal TEXT NOT NULL,
        completed_seconds INTEGER DEFAULT 0,
        status TEXT NOT NULL -- 'active', 'completed', 'abandoned'
    )
    """)
    
    # Streaks and Daily Metrics
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS streaks (
        date TEXT PRIMARY KEY, -- YYYY-MM-DD
        score INTEGER NOT NULL,
        streak_count INTEGER DEFAULT 0
    )
    """)
    
    # Current active goal / config (single row)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS app_config (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    
    conn.commit()
    conn.close()

# Visit Functions
def save_visit(url: str, title: str, category: str, reason: str) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = time.time()
    cursor.execute(
        "INSERT INTO visits (url, title, category, reason, timestamp) VALUES (?, ?, ?, ?, ?)",
        (url, title, category, reason, timestamp)
    )
    visit_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return visit_id

def update_visit_duration(visit_id: int, duration: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE visits SET duration_seconds = duration_seconds + ? WHERE id = ?", (duration, visit_id))
    conn.commit()
    conn.close()

def get_recent_visits(limit: int = 5) -> List[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM visits ORDER BY timestamp DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Custom Rules
def save_rule(domain: str, category: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO rules (domain, category) VALUES (?, ?)", (domain, category))
    conn.commit()
    conn.close()

def get_rules() -> Dict[str, str]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rules")
    rows = cursor.fetchall()
    conn.close()
    return {r["domain"]: r["category"] for r in rows}

def delete_rule(domain: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM rules WHERE domain = ?", (domain,))
    conn.commit()
    conn.close()

# Goal Functions
def set_current_goal(goal: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO app_config (key, value) VALUES ('current_goal', ?)", (goal,))
    conn.commit()
    conn.close()

def get_current_goal() -> str:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM app_config WHERE key = 'current_goal'")
    row = cursor.fetchone()
    conn.close()
    return row["value"] if row else ""

# Pomodoro Functions
def start_pomodoro(goal: str, duration_minutes: int = 25) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    # Cancel any previous active pomodoro sessions
    cursor.execute("UPDATE pomodoro_sessions SET status = 'abandoned' WHERE status = 'active'")
    
    start_time = time.time()
    end_time = start_time + (duration_minutes * 60)
    cursor.execute(
        "INSERT INTO pomodoro_sessions (start_time, end_time, target_goal, status) VALUES (?, ?, ?, 'active')",
        (start_time, end_time, goal)
    )
    session_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return session_id

def get_active_pomodoro() -> Optional[Dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pomodoro_sessions WHERE status = 'active'")
    row = cursor.fetchone()
    conn.close()
    if row:
        data = dict(row)
        # Calculate remaining time
        remaining = max(0, int(data["end_time"] - time.time()))
        data["remaining_seconds"] = remaining
        if remaining == 0:
            # Auto mark completed
            mark_pomodoro_status(data["id"], "completed")
            data["status"] = "completed"
        return data
    return None

def mark_pomodoro_status(session_id: int, status: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE pomodoro_sessions SET status = ? WHERE id = ?", (status, session_id))
    conn.commit()
    conn.close()

def update_pomodoro_progress(session_id: int, elapsed: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE pomodoro_sessions SET completed_seconds = completed_seconds + ? WHERE id = ?", (elapsed, session_id))
    conn.commit()
    conn.close()

# Streak Functions
def save_daily_metric(date_str: str, score: int, streak_count: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO streaks (date, score, streak_count) VALUES (?, ?, ?)",
        (date_str, score, streak_count)
    )
    conn.commit()
    conn.close()

def get_latest_streak() -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM streaks ORDER BY date DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return {"date": "", "score": 100, "streak_count": 0}

# Analytics Functions
def get_analytics_data() -> Dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Total time spent per category
    cursor.execute("SELECT category, SUM(duration_seconds) as total_time FROM visits GROUP BY category")
    category_times = {row["category"]: row["total_time"] or 0 for row in cursor.fetchall()}
    for cat in ["Productive", "Neutral", "Distraction"]:
        if cat not in category_times:
            category_times[cat] = 0
            
    # 2. Most visited domains (Productive vs Distraction)
    cursor.execute("SELECT url, title, COUNT(*) as visit_count, SUM(duration_seconds) as total_duration FROM visits GROUP BY url ORDER BY visit_count DESC LIMIT 10")
    top_sites = [dict(r) for r in cursor.fetchall()]
    
    # 3. Focus score over the last 7 days
    # Let's aggregate average daily focus score
    cursor.execute("""
        SELECT date(timestamp, 'unixepoch', 'localtime') as day, 
               AVG(CASE WHEN category = 'Productive' THEN 100 WHEN category = 'Neutral' THEN 50 ELSE 0 END) as daily_score,
               SUM(duration_seconds) as active_time
        FROM visits 
        GROUP BY day 
        ORDER BY day DESC 
        LIMIT 7
    """)
    daily_history = [dict(r) for r in cursor.fetchall()]
    daily_history.reverse() # chronologically ascending
    
    # 4. Pomodoro Completion Ratio
    cursor.execute("SELECT status, COUNT(*) as count FROM pomodoro_sessions GROUP BY status")
    pomodoro_counts = {row["status"]: row["count"] for row in cursor.fetchall()}
    
    conn.close()
    
    return {
        "category_times": category_times,
        "top_sites": top_sites,
        "daily_history": daily_history,
        "pomodoro_counts": pomodoro_counts
    }

# Run initialization
init_db()
