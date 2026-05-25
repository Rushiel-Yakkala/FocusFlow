# 🌊 FocusFlow

**AI Procrastination Killer & Rabbit Hole Tracker**

FocusFlow is a hybrid project combining a **Manifest V3 Chrome Extension** and a **FastAPI Python Backend** to help you stay productive. Using real-time AI classification (via Groq / xAI), FocusFlow analyzes your active tabs, tracks time spent on websites, warns you with sarcastic roasts when you procrastinate, and provides a rich analytics dashboard to visualize your focus trends.

---

## 🚀 Key Features

*   **AI-Powered Tab Classification**: Uses LLMs (`llama3-8b-8192` or `grok-2` via Groq/xAI) to automatically classify webpage visits into **Productive**, **Neutral**, or **Distraction**.
*   **Goal-Aware Filtering**: If your goal is *“Learn React”*, a YouTube React tutorial will be marked as **Productive**, whereas a YouTube funny cat video will trigger a block.
*   **Witty AI Roasts**: Procrastination triggers sarcastic/witty roasts specifically targeted at what you're browsing compared to what you should be doing.
*   **Automatic Tab Blocker**: Temporarily locks you out of rabbit holes if you visit too many consecutive distraction tabs (threshold is `3` during normal mode, and `2` during Pomodoro).
*   **Pomodoro Mode**: Lock in a 25-minute session toward a specific goal with tighter AI rules and progress tracking.
*   **Custom Rules Override**: Manually whitelist or blacklist domains (e.g. marking a specific site as Productive/Neutral/Distraction) directly from the extension popup.
*   **Analytics Dashboard**: A sleek, dark-themed, glassmorphic dashboard (`http://localhost:8000/dashboard`) showing:
    *   **Live Focus Score** (based on your recent browsing history)
    *   **Productivity Streak** (days with an average score of $\ge$ 70)
    *   **Doughnut Time Allocation Chart** (Productive vs Neutral vs Distraction time)
    *   **7-Day Focus Score Trend Line Chart**
    *   **Top Visited Rabbit Holes** with actual duration tracking
    *   **Recent Session History** with reasons for classification

---

## 📁 Repository Structure

```text
FocusFlow/
│
├── backend/                  # FastAPI Web Server & AI Engine
│   ├── main.py               # API routes, server setup & dashboard HTML
│   ├── analyzer.py           # AI classification logic (Groq / xAI client)
│   ├── database.py           # SQLite db schema and operations
│   ├── state.py              # In-memory session manager, streaks, and scoring
│   ├── requirements.txt      # Python dependencies
│   ├── .env                  # Configuration for API keys
│   └── focusflow.db          # SQLite Database file (generated)
│
└── extention/                # Chrome / Edge Browser Extension (MV3)
    ├── manifest.json         # Extension config, permissions, and host permissions
    ├── background.js         # Service worker tracking tabs, handling block injects, & pinging server
    ├── pop.html              # Dropdown popup layout
    └── pop.js                # Popup logic, timers, and backend synchronization
```

*Note: The browser extension directory is named `extention` (with an `o`).*

---

## 🛠️ Installation & Setup

### 1. Run the Python Backend
First, ensure you have Python 3.8+ installed.

1.  Navigate into the `backend` directory:
    ```bash
    cd backend
    ```
2.  Create and activate a virtual environment:
    ```bash
    python -m venv venv
    # On Windows:
    .\venv\Scripts\activate
    # On macOS/Linux:
    source venv/bin/activate
    ```
3.  Install the required dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Configure your API key. Create a `.env` file in the `backend` folder (you can use `.env.example` as a template):
    ```env
    GROQ_API_KEY=your_groq_api_key_or_xai_key_here
    ```
    *Note: The backend automatically detects keys starting with `xai-` and routes requests to xAI's API endpoint.*
5.  Start the FastAPI server:
    ```bash
    uvicorn main:app --reload
    ```
    The server will start running at `http://127.0.0.1:8000`.

---

### 2. Install the Chrome Extension
1.  Open Chrome or any Chromium-based browser (Edge, Brave, Opera).
2.  Go to `chrome://extensions/` (or `edge://extensions/`).
3.  Enable **Developer mode** using the toggle switch in the top-right corner.
4.  Click the **Load unpacked** button in the top-left.
5.  Select the `extention` folder located in the project root directory.
6.  Pin the **FocusFlow** extension to your toolbar.

---

## 🎯 How to Use

1.  **Set a Goal**: Click the FocusFlow extension icon and enter a goal (e.g. *“Code Python Backend”*) and click **Set**.
2.  **Start Browsing**: The extension runs in the background. If you open distracting sites (like YouTube, Twitter, or Reddit) that do not align with your goal, you will see a warning message or roast. After multiple consecutive distractions, a full-page blocker overlay will lock the tab.
3.  **Snooze / Quit**: On the block page, you can choose to "Get Back to Work" (which closes the tab or navigates back) or click "Snooze 5 Min" to temporarily bypass the blocks.
4.  **Manage Rules**: If a site is classified incorrectly, click the extension icon and override its classification dynamically (Prod / Neut / Dist).
5.  **View Analytics**: Click the 📊 **Dashboard** button in the extension popup or navigate to `http://localhost:8000/dashboard` in your browser to check your live metrics.

---

## 🛡️ Technologies Used
*   **Backend**: FastAPI, SQLite3, Uvicorn, Pydantic, Groq SDK.
*   **Frontend/Extension**: HTML5, CSS3 (Vanilla), JavaScript (Chrome Extensions API, Chart.js for dashboard visualizations).
*   **LLM integration**: Groq Cloud / xAI (`llama3-8b-8192` or `grok-2`).
