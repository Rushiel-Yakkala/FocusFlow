from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional

from analyzer import classify_webpage
from state import app_state
import database

app = FastAPI(title="FocusFlow AI Brain", description="The AI Procrastination Killer Backend")

# Enable CORS for the Chrome Extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows requests from any Chrome extension origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TabData(BaseModel):
    url: str
    title: str

class GoalRequest(BaseModel):
    goal: str

class RuleRequest(BaseModel):
    domain: str
    category: str

class PomodoroRequest(BaseModel):
    goal: str
    duration_minutes: Optional[int] = 25

@app.post("/analyze")
async def analyze_tab(data: TabData):
    """
    Receives tab title and URL, classifies it using the AI engine,
    and updates session history and blocking status.
    """
    # 1. Fetch current goal
    current_goal = database.get_current_goal()

    # 2. Classify the page
    classification = classify_webpage(data.url, data.title, current_goal)
    category = classification["category"]
    reason = classification["reason"]
    warning_message = classification["warning_message"]

    # 3. Add to session history and check block conditions
    action, focus_score = app_state.add_visit(data.url, data.title, category, reason)

    print(f"[FocusFlow Backend] Tab: {data.title} | Cat: {category} | Action: {action} | Score: {focus_score}")

    # 4. Formulate response
    if action == "BLOCK":
        block_msg = warning_message if warning_message else "Get back to work! You are slipping down a rabbit hole."
        return {
            "action": "BLOCK",
            "message": block_msg,
            "category": category,
            "reason": reason,
            "focus_score": focus_score
        }

    return {
        "action": "OK",
        "category": category,
        "reason": reason,
        "focus_score": focus_score
    }

@app.post("/ping")
async def ping_active():
    """Ping endpoint to track time duration on the active tab."""
    app_state.ping_active_visit()
    return {"status": "success"}

@app.get("/history")
async def get_history():
    """
    Returns the recent rabbit hole path, current Focus Score, streak, active goal, and Pomodoro.
    """
    streak_data = database.get_latest_streak()
    active_pomo = database.get_active_pomodoro()
    return {
        "history": app_state.get_history(),
        "focus_score": app_state.get_focus_score(),
        "streak": streak_data.get("streak_count", 0),
        "current_goal": database.get_current_goal(),
        "active_pomodoro": active_pomo
    }

# Goal Endpoints
@app.post("/goal")
async def set_goal(data: GoalRequest):
    database.set_current_goal(data.goal)
    return {"status": "success", "goal": data.goal}

@app.get("/goal")
async def get_goal():
    return {"goal": database.get_current_goal()}

# Pomodoro Endpoints
@app.post("/pomodoro/start")
async def start_session(data: PomodoroRequest):
    # Set the current goal automatically to the Pomodoro goal
    database.set_current_goal(data.goal)
    session_id = database.start_pomodoro(data.goal, data.duration_minutes)
    return {"status": "success", "session_id": session_id}

@app.post("/pomodoro/stop")
async def stop_session():
    active = database.get_active_pomodoro()
    if not active:
        raise HTTPException(status_code=400, detail="No active Pomodoro session.")
    database.mark_pomodoro_status(active["id"], "abandoned")
    return {"status": "success"}

# Rule Endpoints (Whitelist/Blacklist)
@app.post("/rules")
async def add_rule(data: RuleRequest):
    if data.category not in ["Productive", "Neutral", "Distraction"]:
        raise HTTPException(status_code=400, detail="Invalid category.")
    database.save_rule(data.domain, data.category)
    return {"status": "success"}

@app.get("/rules")
async def get_rules():
    return database.get_rules()

@app.delete("/rules/{domain}")
async def delete_rule(domain: str):
    database.delete_rule(domain)
    return {"status": "success"}

# Analytics Data Endpoint
@app.get("/analytics/data")
async def get_analytics_data():
    return database.get_analytics_data()

# Web Analytics Dashboard HTML
@app.get("/dashboard", response_class=HTMLResponse)
async def serve_dashboard():
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>FocusFlow Brain Analytics</title>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            :root {
                --bg-dark: #080C14;
                --bg-card: rgba(17, 24, 39, 0.6);
                --text-main: #F8FAFC;
                --text-muted: #94A3B8;
                --accent: #3B82F6;
                --accent-glow: rgba(59, 130, 246, 0.15);
                --productive: #10B981;
                --neutral: #F59E0B;
                --distraction: #EF4444;
            }

            body {
                margin: 0;
                padding: 0;
                font-family: 'Outfit', sans-serif;
                background-color: var(--bg-dark);
                background-image: radial-gradient(circle at 50% 0%, #1e293b 0%, #080c14 70%);
                color: var(--text-main);
                min-height: 100vh;
                box-sizing: border-box;
            }

            .container {
                max-width: 1200px;
                margin: 0 auto;
                padding: 40px 20px;
            }

            /* Header */
            header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 40px;
                padding-bottom: 20px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }

            .brand {
                display: flex;
                align-items: center;
                gap: 12px;
            }

            .logo {
                font-size: 32px;
            }

            .name {
                font-size: 28px;
                font-weight: 800;
                letter-spacing: -1px;
                background: linear-gradient(135deg, #60A5FA, #3B82F6);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }

            .live-indicator {
                display: flex;
                align-items: center;
                gap: 8px;
                font-weight: 600;
                font-size: 13px;
                background: rgba(16, 185, 129, 0.1);
                color: var(--productive);
                padding: 8px 16px;
                border-radius: 30px;
                border: 1px solid rgba(16, 185, 129, 0.2);
            }

            .dot {
                width: 8px;
                height: 8px;
                background: var(--productive);
                border-radius: 50%;
                box-shadow: 0 0 10px var(--productive);
                animation: pulse 2s infinite;
            }

            @keyframes pulse {
                0% { transform: scale(0.9); opacity: 0.5; }
                50% { transform: scale(1.2); opacity: 1; box-shadow: 0 0 14px var(--productive); }
                100% { transform: scale(0.9); opacity: 0.5; }
            }

            /* Dashboard Grid */
            .metrics-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 20px;
                margin-bottom: 40px;
            }

            .card {
                background: var(--bg-card);
                backdrop-filter: blur(12px);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 24px;
                padding: 24px;
                box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
                transition: transform 0.3s ease, border-color 0.3s ease;
            }

            .card:hover {
                transform: translateY(-4px);
                border-color: rgba(255, 255, 255, 0.15);
            }

            .card-title {
                font-size: 14px;
                color: var(--text-muted);
                text-transform: uppercase;
                letter-spacing: 0.5px;
                margin: 0 0 8px 0;
            }

            .card-value {
                font-size: 32px;
                font-weight: 800;
                margin: 0;
                letter-spacing: -0.5px;
            }

            .card-subtitle {
                font-size: 13px;
                color: var(--text-muted);
                margin: 8px 0 0 0;
            }

            /* Charts Section */
            .charts-grid {
                display: grid;
                grid-template-columns: 1fr 2fr;
                gap: 20px;
                margin-bottom: 40px;
            }

            @media(max-width: 900px) {
                .charts-grid {
                    grid-template-columns: 1fr;
                }
            }

            .chart-card {
                min-height: 350px;
                display: flex;
                flex-direction: column;
            }

            .chart-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 20px;
            }

            .chart-title {
                font-size: 18px;
                font-weight: 700;
                margin: 0;
            }

            .chart-wrap {
                flex-grow: 1;
                position: relative;
                width: 100%;
                height: 100%;
                display: flex;
                align-items: center;
                justify-content: center;
            }

            /* Lists Section */
            .details-grid {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
            }

            @media(max-width: 900px) {
                .details-grid {
                    grid-template-columns: 1fr;
                }
            }

            .list-item {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 16px;
                border-radius: 16px;
                background: rgba(255, 255, 255, 0.02);
                border: 1px solid rgba(255, 255, 255, 0.04);
                margin-bottom: 12px;
                transition: background 0.2s ease;
            }

            .list-item:hover {
                background: rgba(255, 255, 255, 0.04);
            }

            .list-meta {
                display: flex;
                flex-direction: column;
                gap: 4px;
                min-width: 0;
                flex-grow: 1;
            }

            .list-title {
                font-weight: 600;
                font-size: 14px;
                margin: 0;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }

            .list-sub {
                font-size: 11px;
                color: var(--text-muted);
                margin: 0;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }

            .badge {
                font-size: 10px;
                font-weight: 700;
                padding: 4px 10px;
                border-radius: 20px;
                text-transform: uppercase;
            }

            .badge-productive { background: rgba(16, 185, 129, 0.1); color: var(--productive); border: 1px solid rgba(16, 185, 129, 0.2); }
            .badge-neutral { background: rgba(245, 158, 11, 0.1); color: var(--neutral); border: 1px solid rgba(245, 158, 11, 0.2); }
            .badge-distraction { background: rgba(239, 68, 68, 0.1); color: var(--distraction); border: 1px solid rgba(239, 68, 68, 0.2); }

            .time-txt {
                font-weight: 700;
                font-size: 13px;
                color: var(--text-main);
                white-space: nowrap;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <div class="brand">
                    <span class="logo">🌊</span>
                    <span class="name">FocusFlow Brain</span>
                </div>
                <div class="live-indicator">
                    <span class="dot"></span>
                    <span>ANALYTICS ENGINE ONLINE</span>
                </div>
            </header>

            <!-- Metrics -->
            <div class="metrics-grid">
                <div class="card">
                    <p class="card-title">Live Focus Score</p>
                    <p class="card-value" id="score-val">--</p>
                    <p class="card-subtitle">Aggregated recent state</p>
                </div>
                <div class="card">
                    <p class="card-title">Streak</p>
                    <p class="card-value" id="streak-val">-- 🔥</p>
                    <p class="card-subtitle">Days with score >= 70</p>
                </div>
                <div class="card">
                    <p class="card-title">Current Focus Goal</p>
                    <p class="card-value" id="goal-val" style="font-size: 20px; min-height: 48px; display: flex; align-items: center;">--</p>
                    <p class="card-subtitle">AI-assisted context</p>
                </div>
                <div class="card">
                    <p class="card-title">Pomodoro Rate</p>
                    <p class="card-value" id="pomo-val">--</p>
                    <p class="card-subtitle">Sessions completed</p>
                </div>
            </div>

            <!-- Charts -->
            <div class="charts-grid">
                <div class="card chart-card">
                    <div class="chart-header">
                        <h3 class="chart-title">Time Allocation</h3>
                    </div>
                    <div class="chart-wrap">
                        <canvas id="timeChart"></canvas>
                    </div>
                </div>
                <div class="card chart-card">
                    <div class="chart-header">
                        <h3 class="chart-title">7-Day Focus Trend</h3>
                    </div>
                    <div class="chart-wrap">
                        <canvas id="trendChart"></canvas>
                    </div>
                </div>
            </div>

            <!-- Detailed Tables -->
            <div class="details-grid">
                <div class="card">
                    <h3 style="margin-top: 0; margin-bottom: 20px;">🐇 Top Visited Rabbit Holes</h3>
                    <div id="top-sites-list">
                        <!-- Dynamic items -->
                    </div>
                </div>
                <div class="card">
                    <h3 style="margin-top: 0; margin-bottom: 20px;">⏱️ Recent Session History</h3>
                    <div id="recent-list">
                        <!-- Dynamic items -->
                    </div>
                </div>
            </div>
        </div>

        <script>
            // Format time helper
            function formatTime(seconds) {
                if (!seconds) return "0s";
                if (seconds < 60) return seconds + "s";
                const mins = Math.floor(seconds / 60);
                const secs = seconds % 60;
                return mins + "m " + (secs > 0 ? secs + "s" : "");
            }

            async function fetchMetrics() {
                try {
                    const res = await fetch('/history');
                    const historyData = await res.json();
                    
                    document.getElementById('score-val').textContent = historyData.focus_score;
                    document.getElementById('streak-val').textContent = historyData.streak + ' 🔥';
                    document.getElementById('goal-val').textContent = historyData.current_goal || 'None Set';
                    
                    // Render recent visits
                    const recentContainer = document.getElementById('recent-list');
                    recentContainer.innerHTML = '';
                    if (historyData.history.length === 0) {
                        recentContainer.innerHTML = '<div style="color: var(--text-muted)">No data recorded yet.</div>';
                    } else {
                        historyData.history.forEach(item => {
                            const domain = new URL(item.url).hostname.replace('www.', '');
                            const badgeClass = `badge-${item.category.toLowerCase()}`;
                            recentContainer.innerHTML += `
                                <div class="list-item">
                                    <div class="list-meta">
                                        <p class="list-title" title="${item.title}">${item.title}</p>
                                        <p class="list-sub">${domain} • ${item.reason || ''}</p>
                                    </div>
                                    <span class="badge ${badgeClass}">${item.category}</span>
                                </div>
                            `;
                        });
                    }
                } catch(e) {
                    console.error("Error fetching core history", e);
                }
            }

            async function fetchAnalytics() {
                try {
                    const res = await fetch('/analytics/data');
                    const data = await res.json();
                    
                    // Pomodoro Rate
                    const pomo = data.pomodoro_counts;
                    const completed = pomo.completed || 0;
                    const abandoned = pomo.abandoned || 0;
                    const totalPomo = completed + abandoned;
                    const pomoPercent = totalPomo > 0 ? Math.round((completed / totalPomo) * 100) + '%' : '0%';
                    document.getElementById('pomo-val').textContent = pomoPercent + ` (${completed}/${totalPomo})`;

                    // Top Sites
                    const topSitesContainer = document.getElementById('top-sites-list');
                    topSitesContainer.innerHTML = '';
                    if (data.top_sites.length === 0) {
                        topSitesContainer.innerHTML = '<div style="color: var(--text-muted)">No rabbit holes recorded yet.</div>';
                    } else {
                        data.top_sites.forEach(item => {
                            const domain = new URL(item.url).hostname.replace('www.', '');
                            const durationText = formatTime(item.total_duration);
                            topSitesContainer.innerHTML += `
                                <div class="list-item">
                                    <div class="list-meta">
                                        <p class="list-title" title="${item.title}">${item.title}</p>
                                        <p class="list-sub">${domain} • Visited ${item.visit_count} times</p>
                                    </div>
                                    <span class="time-txt">${durationText}</span>
                                </div>
                            `;
                        });
                    }

                    // Render Time Allocation Chart
                    const times = data.category_times;
                    new Chart(document.getElementById('timeChart'), {
                        type: 'doughnut',
                        data: {
                            labels: ['Productive', 'Neutral', 'Distraction'],
                            datasets: [{
                                data: [times.Productive || 0, times.Neutral || 0, times.Distraction || 0],
                                backgroundColor: ['#10B981', '#F59E0B', '#EF4444'],
                                borderWith: 0,
                                borderColor: 'transparent'
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: {
                                    position: 'bottom',
                                    labels: { color: '#F8FAFC', font: { family: 'Outfit' } }
                                }
                            }
                        }
                    });

                    // Render 7-day focus score trend
                    const daily = data.daily_history;
                    const labels = daily.map(d => d.day);
                    const scores = daily.map(d => Math.round(d.daily_score));
                    new Chart(document.getElementById('trendChart'), {
                        type: 'line',
                        data: {
                            labels: labels.length > 0 ? labels : ['Today'],
                            datasets: [{
                                label: 'Daily Average Focus Score',
                                data: scores.length > 0 ? scores : [100],
                                borderColor: '#3B82F6',
                                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                                fill: true,
                                tension: 0.3
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: { display: false }
                            },
                            scales: {
                                y: {
                                    min: 0,
                                    max: 100,
                                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                                    ticks: { color: '#94A3B8', font: { family: 'Outfit' } }
                                },
                                x: {
                                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                                    ticks: { color: '#94A3B8', font: { family: 'Outfit' } }
                                }
                            }
                        }
                    });

                } catch(e) {
                    console.error("Error loading analytics data", e);
                }
            }

            // Run on load
            fetchMetrics();
            fetchAnalytics();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)