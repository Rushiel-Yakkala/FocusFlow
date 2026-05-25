// FocusFlow - Background Service Worker (Manifest V3)

// Set alarms for periodic checks (every 1 minute)
chrome.alarms.create("tabCheck", { periodInMinutes: 1.0 });

// Respond to the alarm
chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name === "tabCheck") {
    await checkActiveTab();
  }
});

// Periodic ping to accumulate active time (runs while service worker is active)
setInterval(async () => {
  try {
    const win = await chrome.windows.getLastFocused();
    if (!win || !win.focused) return; // Only ping if Chrome window is actively focused

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab && tab.url && !isSystemPage(tab.url)) {
      await fetch("http://localhost:8000/ping", { method: "POST" });
    }
  } catch (err) {
    // Backend offline, ignore
  }
}, 10000); // Ping every 10 seconds

// Tab and Window event listeners for event-driven tracking
chrome.tabs.onActivated.addListener(() => checkActiveTab());
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.url || changeInfo.title) {
    checkActiveTab();
  }
});
chrome.windows.onFocusChanged.addListener((windowId) => {
  if (windowId !== chrome.windows.WINDOW_ID_NONE) {
    checkActiveTab();
  }
});

function isSystemPage(url) {
  return url.startsWith("chrome://") || 
         url.startsWith("edge://") || 
         url.startsWith("about:") || 
         url.startsWith("chrome-extension://");
}

// Helper function to check and analyze the active tab
async function checkActiveTab() {
  try {
    const win = await chrome.windows.getLastFocused();
    if (!win || !win.focused) return; // Only track if Chrome window is focused

    // 1. Get the currently active tab in the focused window
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    
    // 2. Safety checks: ignore missing tabs, empty URLs, or system pages
    if (!tab || !tab.url || !tab.title) return;
    if (isSystemPage(tab.url)) return;

    console.log(`[FocusFlow] Periodic check for: ${tab.title} (${tab.url})`);

    // 3. Check if snooze is active
    const storage = await chrome.storage.local.get(["snooze_until"]);
    const snoozeUntil = storage.snooze_until || 0;
    const isSnoozed = Date.now() < snoozeUntil;

    // 4. Send tab data to the FastAPI backend
    const response = await fetch("http://localhost:8000/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: tab.url, title: tab.title })
    });

    if (!response.ok) {
      throw new Error(`Server returned status: ${response.status}`);
    }

    const data = await response.json();

    // 5. If the AI detects a rabbit hole and returns BLOCK, inject blocker page (unless snoozed)
    if (data.action === "BLOCK" && !isSnoozed) {
      console.log(`[FocusFlow] Block triggered! Reason: ${data.reason}`);
      
      await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func: injectBlockerOverlay,
        args: [data.message]
      });
    }
  } catch (err) {
    console.error("[FocusFlow] API connection error. Is backend server running?", err);
  }
}

// Blocker injection function (executes in the webpage context)
function injectBlockerOverlay(message) {
  // Prevent double injection if overlay already exists
  if (document.getElementById("focusflow-blocker-overlay")) return;

  // Prevent scrolling
  document.body.style.overflow = "hidden";

  // Create the overlay container
  const overlay = document.createElement("div");
  overlay.id = "focusflow-blocker-overlay";
  overlay.style.position = "fixed";
  overlay.style.top = "0";
  overlay.style.left = "0";
  overlay.style.width = "100vw";
  overlay.style.height = "100vh";
  overlay.style.background = "rgba(10, 10, 12, 0.98)";
  overlay.style.backdropFilter = "blur(20px)";
  overlay.style.webkitBackdropFilter = "blur(20px)";
  overlay.style.zIndex = "2147483647";
  overlay.style.display = "flex";
  overlay.style.flexDirection = "column";
  overlay.style.alignItems = "center";
  overlay.style.justifyContent = "center";
  overlay.style.fontFamily = "'Outfit', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
  overlay.style.color = "#F8FAFC";
  overlay.style.textAlign = "center";
  overlay.style.padding = "20px";
  overlay.style.boxSizing = "border-box";

  // Write HTML content with animations and styling
  overlay.innerHTML = `
    <div style="
      max-width: 500px;
      background: rgba(20, 20, 25, 0.85);
      border: 1px solid rgba(239, 68, 68, 0.4);
      border-radius: 28px;
      padding: 40px;
      box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.6), 0 0 50px rgba(239, 68, 68, 0.2);
      animation: focusflow-pulse-glow 3s infinite ease-in-out;
    ">
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&display=swap');
        @keyframes focusflow-pulse-glow {
          0%, 100% { transform: scale(1); box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.6), 0 0 50px rgba(239, 68, 68, 0.2); }
          50% { transform: scale(1.02); box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.6), 0 0 70px rgba(239, 68, 68, 0.45); }
        }
        .btn-group {
          display: flex;
          gap: 16px;
          justify-content: center;
          margin-top: 24px;
        }
        .focusflow-btn {
          padding: 14px 28px;
          font-size: 15px;
          border: none;
          border-radius: 12px;
          cursor: pointer;
          font-weight: 700;
          transition: all 0.2s ease-in-out;
          outline: none;
          font-family: 'Outfit', sans-serif;
        }
        .focusflow-primary {
          background: linear-gradient(135deg, #EF4444, #DC2626);
          color: #FFFFFF;
          box-shadow: 0 4px 14px rgba(239, 68, 68, 0.4);
        }
        .focusflow-primary:hover {
          transform: translateY(-2px);
          box-shadow: 0 6px 20px rgba(239, 68, 68, 0.6);
          background: linear-gradient(135deg, #F87171, #EF4444);
        }
        .focusflow-secondary {
          background: rgba(255, 255, 255, 0.08);
          color: #E2E8F0;
          border: 1px solid rgba(255, 255, 255, 0.1);
        }
        .focusflow-secondary:hover {
          transform: translateY(-2px);
          background: rgba(255, 255, 255, 0.15);
          color: #FFFFFF;
        }
        .focusflow-btn:active {
          transform: translateY(0);
        }
      </style>
      <div style="font-size: 72px; margin-bottom: 24px; line-height: 1;">🚫</div>
      <h1 style="
        font-size: 32px;
        font-weight: 800;
        margin: 0 0 16px 0;
        background: linear-gradient(135deg, #F87171, #EF4444);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.5px;
      ">Rabbit Hole Blocked</h1>
      <p style="
        font-size: 17px;
        line-height: 1.6;
        color: #E2E8F0;
        margin: 0 0 32px 0;
        font-style: italic;
        background: rgba(239, 68, 68, 0.05);
        border-left: 4px solid #EF4444;
        padding: 16px 20px;
        border-radius: 12px;
        text-align: left;
      ">
        "${message}"
      </p>
      <div class="btn-group">
        <button class="focusflow-btn focusflow-primary" id="focusflow-back-btn">
          Get Back to Work
        </button>
        <button class="focusflow-btn focusflow-secondary" id="focusflow-snooze-btn">
          Snooze 5 Min
        </button>
      </div>
    </div>
  `;

  document.body.appendChild(overlay);

  // Add listener to back to work button
  document.getElementById("focusflow-back-btn").addEventListener("click", () => {
    document.body.style.overflow = "";
    overlay.remove();

    if (window.history.length > 1) {
      window.history.back();
    } else {
      chrome.runtime.sendMessage({ action: "closeTab" });
    }
  });

  // Add listener to snooze button
  document.getElementById("focusflow-snooze-btn").addEventListener("click", () => {
    document.body.style.overflow = "";
    overlay.remove();
    chrome.runtime.sendMessage({ action: "snooze" });
  });
}

// Respond to messages from the injected script
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "snooze") {
    const snoozeUntil = Date.now() + 5 * 60 * 1000; // 5 minutes in ms
    chrome.storage.local.set({ snooze_until: snoozeUntil }, () => {
      console.log(`[FocusFlow] Snoozed until: ${new Date(snoozeUntil).toLocaleTimeString()}`);
    });
  } else if (message.action === "closeTab" && sender.tab) {
    chrome.tabs.remove(sender.tab.id);
  }
});

// Initial check when background script loads
chrome.runtime.onInstalled.addListener(() => {
  console.log("[FocusFlow] Service Worker installed. Active tab polling set up.");
  setTimeout(checkActiveTab, 1000);
});