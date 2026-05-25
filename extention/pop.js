// FocusFlow - Popup Dashboard Script

document.addEventListener("DOMContentLoaded", () => {
  const circle = document.getElementById("progress-circle");
  const scoreNumber = document.getElementById("score-number");
  const scoreText = document.getElementById("score-text");
  const scoreDesc = document.getElementById("score-desc");
  const historyContainer = document.getElementById("history-container");
  
  // Goal Elements
  const goalInput = document.getElementById("goal-input");
  const setGoalBtn = document.getElementById("set-goal-btn");

  // Pomodoro Elements
  const pomoTimer = document.getElementById("pomo-timer");
  const pomoStartBtn = document.getElementById("pomo-start-btn");
  const pomoStopBtn = document.getElementById("pomo-stop-btn");

  // Custom Rules Elements
  const currentDomainText = document.getElementById("current-domain");
  const ruleProdBtn = document.getElementById("rule-prod");
  const ruleNeutBtn = document.getElementById("rule-neut");
  const ruleDistBtn = document.getElementById("rule-dist");

  // Dashboard Link
  const openDashboardBtn = document.getElementById("open-dashboard");

  // SVG Gauge dimensions (matching pop.html: r=33)
  const radius = 33;
  const circumference = 2 * Math.PI * radius; // Approx 207.34

  let activeTabUrl = "";
  let activeTabDomain = "";
  let pomoInterval = null;

  // Initialize progress ring
  circle.style.strokeDasharray = `${circumference} ${circumference}`;
  circle.style.strokeDashoffset = circumference;

  function setProgress(percent) {
    const cleanPercent = Math.min(Math.max(percent, 0), 100);
    const offset = circumference - (cleanPercent / 100) * circumference;
    circle.style.strokeDashoffset = offset;

    if (cleanPercent >= 80) {
      circle.style.stroke = "url(#grad-productive)";
    } else if (cleanPercent >= 50) {
      circle.style.stroke = "url(#grad-neutral)";
    } else {
      circle.style.stroke = "url(#grad-distraction)";
    }
  }

  function getDomain(urlStr) {
    try {
      const url = new URL(urlStr);
      let domain = url.hostname;
      if (domain.startsWith("www.")) {
        domain = domain.substring(4);
      }
      return domain;
    } catch (e) {
      return "";
    }
  }

  function isSystemPage(url) {
    return url.startsWith("chrome://") || 
           url.startsWith("edge://") || 
           url.startsWith("about:") || 
           url.startsWith("chrome-extension://");
  }

  // Load state and history from backend
  async function loadDashboard() {
    try {
      // Get current active tab domain first
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (tab && tab.url) {
        activeTabUrl = tab.url;
        if (isSystemPage(tab.url)) {
          activeTabDomain = "";
          currentDomainText.textContent = "System Page";
          ruleProdBtn.style.opacity = 0.5;
          ruleNeutBtn.style.opacity = 0.5;
          ruleDistBtn.style.opacity = 0.5;
          ruleProdBtn.style.pointerEvents = "none";
          ruleNeutBtn.style.pointerEvents = "none";
          ruleDistBtn.style.pointerEvents = "none";
        } else {
          activeTabDomain = getDomain(tab.url);
          currentDomainText.textContent = activeTabDomain || "Unknown Page";
          ruleProdBtn.style.opacity = 1;
          ruleNeutBtn.style.opacity = 1;
          ruleDistBtn.style.opacity = 1;
          ruleProdBtn.style.pointerEvents = "auto";
          ruleNeutBtn.style.pointerEvents = "auto";
          ruleDistBtn.style.pointerEvents = "auto";
        }
      }

      const res = await fetch("http://localhost:8000/history");
      if (!res.ok) throw new Error("Backend offline");

      const data = await res.json();
      const score = data.focus_score ?? 100;
      const history = data.history ?? [];
      const currentGoal = data.current_goal ?? "";
      const activePomo = data.active_pomodoro;

      // 1. Update Focus Score Gauge
      scoreNumber.textContent = score;
      setProgress(score);

      // 2. Update Brain State descriptions
      if (score >= 80) {
        scoreText.textContent = "Flow State";
        scoreText.style.color = "var(--productive-color)";
        scoreDesc.textContent = "Outstanding focus! Keep up the great work!";
      } else if (score >= 50) {
        scoreText.textContent = "Transition";
        scoreText.style.color = "var(--neutral-color)";
        scoreDesc.textContent = "Slightly distracted. Monitor your tabs.";
      } else {
        scoreText.textContent = "Rabbit Hole!";
        scoreText.style.color = "var(--distraction-color)";
        scoreDesc.textContent = "High procrastination threat! Close distracting tabs.";
      }

      // 3. Update Goal Input
      if (currentGoal) {
        goalInput.value = currentGoal;
      }

      // 4. Update Pomodoro View
      if (activePomo) {
        pomoStartBtn.style.display = "none";
        pomoStopBtn.style.display = "inline-block";
        startLocalTimer(activePomo.remaining_seconds);
      } else {
        pomoStartBtn.style.display = "inline-block";
        pomoStopBtn.style.display = "none";
        pomoTimer.textContent = "25:00";
        if (pomoInterval) clearInterval(pomoInterval);
      }

      // 5. Update Whitelist/Blacklist Rules highlights
      await loadCustomRules();

      // 6. Render Path History
      renderHistory(history);

    } catch (err) {
      console.error("[FocusFlow] Dashboard connection error:", err);
      // Offline State
      scoreNumber.textContent = "--";
      setProgress(0);
      scoreText.textContent = "Offline";
      scoreText.style.color = "var(--text-muted)";
      scoreDesc.textContent = "Start the Python FastAPI backend server to check your stats.";
      historyContainer.innerHTML = `
        <div class="empty-state">
          ⚠️ Backend server offline.<br>Run <code>uvicorn main:app</code> inside the backend directory.
        </div>
      `;
    }
  }

  function renderHistory(history) {
    historyContainer.innerHTML = "";
    if (history.length === 0) {
      historyContainer.innerHTML = `<div class="empty-state">No history recorded.</div>`;
      return;
    }

    const reversedHistory = [...history].reverse();
    reversedHistory.forEach(item => {
      const li = document.createElement("li");
      li.className = "history-item";
      const catClass = item.category.toLowerCase();
      const domain = getDomain(item.url);

      li.innerHTML = `
        <div class="item-meta">
          <p class="item-title" title="${item.title}">${item.title}</p>
          <p class="item-url">${domain}</p>
        </div>
        <span class="badge badge-${catClass}">${item.category}</span>
      `;
      historyContainer.appendChild(li);
    });
  }

  // Load Custom Rules override status
  async function loadCustomRules() {
    if (!activeTabDomain) return;
    try {
      const res = await fetch("http://localhost:8000/rules");
      const rules = await res.json();
      
      // Reset highlights
      ruleProdBtn.classList.remove("rule-active");
      ruleNeutBtn.classList.remove("rule-active");
      ruleDistBtn.classList.remove("rule-active");

      const activeRule = rules[activeTabDomain];
      if (activeRule === "Productive") ruleProdBtn.classList.add("rule-active");
      if (activeRule === "Neutral") ruleNeutBtn.classList.add("rule-active");
      if (activeRule === "Distraction") ruleDistBtn.classList.add("rule-active");
    } catch (e) {
      // offline, ignore
    }
  }

  // Handle setting a goal
  setGoalBtn.addEventListener("click", async () => {
    const goal = goalInput.value.trim();
    if (!goal) return;
    try {
      const res = await fetch("http://localhost:8000/goal", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal })
      });
      if (res.ok) {
        alert(`Goal set: "${goal}"`);
        loadDashboard();
      }
    } catch (e) {
      alert("Failed to set goal. Is backend offline?");
    }
  });

  // Handle Pomodoro Start
  pomoStartBtn.addEventListener("click", async () => {
    const goal = goalInput.value.trim() || "Deep Work Session";
    try {
      const res = await fetch("http://localhost:8000/pomodoro/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal, duration_minutes: 25 })
      });
      if (res.ok) {
        goalInput.value = goal;
        loadDashboard();
      }
    } catch (e) {
      alert("Failed to start Pomodoro session.");
    }
  });

  // Handle Pomodoro Stop
  pomoStopBtn.addEventListener("click", async () => {
    try {
      const res = await fetch("http://localhost:8000/pomodoro/stop", {
        method: "POST"
      });
      if (res.ok) {
        loadDashboard();
      }
    } catch (e) {
      alert("Failed to stop Pomodoro session.");
    }
  });

  function startLocalTimer(remainingSeconds) {
    if (pomoInterval) clearInterval(pomoInterval);
    
    let timeRemaining = remainingSeconds;
    updateTimerText(timeRemaining);

    pomoInterval = setInterval(() => {
      timeRemaining--;
      if (timeRemaining <= 0) {
        clearInterval(pomoInterval);
        pomoTimer.textContent = "Completed! 🎉";
        setTimeout(loadDashboard, 1500);
      } else {
        updateTimerText(timeRemaining);
      }
    }, 1000);
  }

  function updateTimerText(sec) {
    const mins = Math.floor(sec / 60);
    const secs = sec % 60;
    pomoTimer.textContent = `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }

  // Handle Rules Buttons
  async function applyRule(category) {
    if (!activeTabDomain) return;
    try {
      const res = await fetch("http://localhost:8000/rules", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ domain: activeTabDomain, category })
      });
      if (res.ok) {
        loadDashboard();
      }
    } catch (e) {
      alert("Failed to save category override.");
    }
  }

  ruleProdBtn.addEventListener("click", () => applyRule("Productive"));
  ruleNeutBtn.addEventListener("click", () => applyRule("Neutral"));
  ruleDistBtn.addEventListener("click", () => applyRule("Distraction"));

  // Handle opening dashboard
  openDashboardBtn.addEventListener("click", () => {
    chrome.tabs.create({ url: "http://localhost:8000/dashboard" });
  });

  // Load Dashboard immediately
  loadDashboard();
});