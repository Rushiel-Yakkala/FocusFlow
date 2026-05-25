import time
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from urllib.parse import urlparse
import database

class FocusState:
    def __init__(self):
        self.active_visit_id: Optional[int] = None
        self.last_ping_time: float = 0.0
        self.consecutive_distractions = 0

    def add_visit(self, url: str, title: str, category: str, reason: str = "") -> Tuple[str, int]:
        """
        Records a webpage visit in the SQLite database, manages active visit tracking,
        computes consecutive distractions, and determines blocking action.
        """
        # Normalise category
        norm_category = category.strip().capitalize()
        if norm_category not in ["Productive", "Neutral", "Distraction"]:
            norm_category = "Neutral"

        # Apply rule overrides if any
        domain = self.get_domain(url)
        rules = database.get_rules()
        if domain in rules:
            norm_category = rules[domain]

        # 1. Close off previous active visit duration
        now = time.time()
        if self.active_visit_id is not None and self.last_ping_time > 0:
            duration = int(now - self.last_ping_time)
            if duration > 0:
                database.update_visit_duration(self.active_visit_id, min(duration, 600)) # Cap single jump at 10 mins in case of computer sleep

        # 2. Save the new visit
        visit_id = database.save_visit(url, title, norm_category, reason)
        self.active_visit_id = visit_id
        self.last_ping_time = now

        # 3. Check if Pomodoro session is active
        active_pomo = database.get_active_pomodoro()
        is_pomodoro = active_pomo is not None

        # 4. Consecutive distraction check
        if norm_category == "Distraction":
            self.consecutive_distractions += 1
        elif norm_category == "Productive":
            self.consecutive_distractions = 0
        # If Neutral, we don't reset consecutive distractions, but we don't increment it either

        # 5. Determine action (Aggressive block under Pomodoro: 2 distractions; Normal: 3 distractions)
        threshold = 2 if is_pomodoro else 3
        action = "OK"
        if self.consecutive_distractions >= threshold:
            action = "BLOCK"
            self.consecutive_distractions = 0  # Reset counter after block

        # 6. Calculate focus score and update streak
        focus_score = self.get_focus_score()
        self.update_streaks(focus_score)

        return action, focus_score

    def ping_active_visit(self):
        """Periodically called to increment duration on the current active tab."""
        now = time.time()
        if self.active_visit_id is not None and self.last_ping_time > 0:
            elapsed = int(now - self.last_ping_time)
            if 0 < elapsed <= 30: # Only count if ping interval is reasonable (e.g. extension actively running)
                database.update_visit_duration(self.active_visit_id, elapsed)
                
                # Also update active Pomodoro session if running
                active_pomo = database.get_active_pomodoro()
                if active_pomo:
                    database.update_pomodoro_progress(active_pomo["id"], elapsed)
        self.last_ping_time = now

    def get_focus_score(self) -> int:
        """Calculates score based on 5 most recent visits: Productive=100, Neutral=50, Distraction=0"""
        history = database.get_recent_visits(5)
        if not history:
            return 100
        
        total_weight = 0
        for visit in history:
            cat = visit["category"]
            if cat == "Productive":
                total_weight += 100
            elif cat == "Neutral":
                total_weight += 50
            else:
                total_weight += 0
        return int(total_weight / len(history))

    def get_history(self) -> List[Dict]:
        return database.get_recent_visits(5)

    def get_domain(self, url: str) -> str:
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            if domain.startswith("www."):
                domain = domain[4:]
            return domain
        except Exception:
            return ""

    def update_streaks(self, current_score: int):
        """Calculates and updates productivity streaks in the database."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        yesterday_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        
        # Get yesterday's streak record
        conn = database.get_db_connection()
        cursor = conn.cursor()
        
        # Get current day streak if it exists
        cursor.execute("SELECT * FROM streaks WHERE date = ?", (today_str,))
        today_row = cursor.fetchone()
        
        # Get yesterday's streak count
        cursor.execute("SELECT streak_count FROM streaks WHERE date = ?", (yesterday_str,))
        yesterday_row = cursor.fetchone()
        yesterday_streak = yesterday_row["streak_count"] if yesterday_row else 0
        
        # Average score for today
        cursor.execute("""
            SELECT AVG(CASE WHEN category = 'Productive' THEN 100 WHEN category = 'Neutral' THEN 50 ELSE 0 END) as avg_score
            FROM visits 
            WHERE date(timestamp, 'unixepoch', 'localtime') = ?
        """, (today_str,))
        score_row = cursor.fetchone()
        today_avg = int(score_row["avg_score"]) if score_row and score_row["avg_score"] is not None else current_score
        
        # Calculate new streak count
        if today_avg >= 70:
            # If we already have a record for today, don't double increment from yesterday
            if today_row:
                new_streak = max(today_row["streak_count"], yesterday_streak + 1)
            else:
                new_streak = yesterday_streak + 1
        else:
            new_streak = 0
            
        conn.close()
        
        database.save_daily_metric(today_str, today_avg, new_streak)

# Singleton state instance
app_state = FocusState()
