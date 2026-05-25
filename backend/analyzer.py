import os
import json
import random
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Groq client
# Fallback to None if API key is not configured yet (will use fallback classification in API)
groq_api_key = os.environ.get("GROQ_API_KEY")
is_xai = False
if groq_api_key and groq_api_key != "your_groq_api_key_here":
    if groq_api_key.startswith("xai-"):
        is_xai = True
        client = Groq(api_key=groq_api_key, base_url="https://api.x.ai/v1")
        print("\nINFO: Initializing xAI client (detected 'xai-' key prefix).\n")
    else:
        client = Groq(api_key=groq_api_key)
        print("\nINFO: Initializing Groq client.\n")
else:
    client = None
    print("\nWARNING: GROQ_API_KEY is not set. Classification will fallback to mock rules.\n")

SYSTEM_PROMPT = """You are the AI brain of FocusFlow, a procrastination killer and rabbit hole tracker.
Your job is to analyze the active tab's URL and Title, relate it to the user's Current Focus Goal, and classify it into one of three categories:
- "Productive": Coding, development, reading documentation, writing, studying, planning, work tools (e.g. GitHub, FastAPI, StackOverflow, Google Docs, Figma, Jira), OR any site/video that is directly relevant or helpful for achieving the user's Current Focus Goal.
- "Neutral": Search engines (Google, Bing), translation tools, login pages, bank portals, or utility pages that are necessary for basic web browsing but not explicitly work-related.
- "Distraction": Social media, entertainment, video streaming, online shopping, gaming, sports news, or general browsing rabbit holes (e.g. YouTube, Twitter/X, Reddit, Instagram, Facebook, Amazon, Netflix) that do NOT align with the user's Current Focus Goal.

Note on Goals: If the user has set a Current Focus Goal (e.g., "Learn React") and they are visiting a page normally classified as a Distraction (e.g., a YouTube tutorial on React Hooks), you should classify it as "Productive" because it directly aligns with their goal.

You MUST respond ONLY with a JSON object. The JSON object must contain the following keys:
1. "category": Must be exactly one of: "Productive", "Neutral", "Distraction"
2. "reason": A short (1 sentence) explanation of your classification.
3. "warning_message": If the page is a "Distraction", provide a stern, sarcastic, or witty roast to snap the user out of procrastination. The roast MUST target the specific website they are visiting and contrast it with their Current Focus Goal (e.g. If the goal is 'Finish coding dashboard' and they're on 'YouTube funny cats', roast them for watching cats instead of building dashboards). If the page is "Productive" or "Neutral", leave this field as an empty string.

Ensure your response is valid JSON and nothing else. Do not wrap it in markdown codeblocks.
"""

def classify_webpage(url: str, title: str, current_goal: str = "") -> dict:
    """
    Classifies a webpage using the Groq API (llama3-8b-8192 model) in JSON mode.
    Falls back to heuristics if the Groq client is not initialized or fails.
    """
    if not client:
        return _fallback_classify(url, title, current_goal)

    goal_str = current_goal if current_goal else "General Productive Work"
    user_content = f"Current Focus Goal: {goal_str}\nURL: {url}\nTitle: {title}"

    model_name = "grok-2" if is_xai else "llama3-8b-8192"

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content}
            ],
            model=model_name,
            response_format={"type": "json_object"},
            temperature=0.7,  # slightly higher temperature for more creative/witty roasts
            max_tokens=256
        )

        response_text = chat_completion.choices[0].message.content
        result = json.loads(response_text)
        
        # Validate output schema
        category = result.get("category", "Neutral").strip().capitalize()
        if category not in ["Productive", "Neutral", "Distraction"]:
            category = "Neutral"
            
        return {
            "category": category,
            "reason": result.get("reason", ""),
            "warning_message": result.get("warning_message", "")
        }

    except Exception as e:
        print(f"Error calling Groq API: {e}. Falling back to heuristics...")
        return _fallback_classify(url, title, current_goal)

def _fallback_classify(url: str, title: str, current_goal: str = "") -> dict:
    """A fallback rule-based classifier when Groq is unavailable."""
    url_lower = url.lower()
    title_lower = title.lower()
    goal_lower = current_goal.lower() if current_goal else ""

    distraction_keywords = [
        "youtube.com", "reddit.com", "twitter.com", "x.com", "facebook.com", 
        "instagram.com", "netflix.com", "twitch.tv", "amazon.com", "ebay.com",
        "aliexpress", "tiktok.com", "gaming", "play", "shop", "pinterest", "tumblr"
    ]
    
    productive_keywords = [
        "github.com", "stackoverflow.com", "docs.python.org", "fastapi", 
        "medium.com", "notion.so", "jira", "figma", "canvas", "meet.google", 
        "teams.microsoft", "localhost", "127.0.0.1", "wikipedia.org", "edu",
        "w3schools", "geeksforgeeks", "leetcode", "hackerrank"
    ]

    # Goal exception checks (e.g. if watching youtube react tutorial when goal is react)
    is_goal_exception = False
    if goal_lower:
        # Check if the goal keywords are present in the page title (a common scenario for tutorials)
        words = [w for w in goal_lower.split() if len(w) > 3]
        if words and any(w in title_lower for w in words):
            is_goal_exception = True

    # Heuristic matching
    if any(k in url_lower for k in distraction_keywords):
        if is_goal_exception:
            return {
                "category": "Productive",
                "reason": f"Matches goal exception: Title relates to '{current_goal}'.",
                "warning_message": ""
            }
            
        # Generate a fallback funny roast
        roasts = [
            f"Oh, look! '{title}' is definitely going to help you achieve your goal: '{current_goal or 'be productive'}'. Not.",
            f"Are you trying to outsource your goal ('{current_goal or 'work'}') to influencers on this site?",
            f"FocusFlow Alert: '{current_goal or 'Your tasks'}' won't complete themselves while you're procrastinating here!",
            f"Is this page helping you with '{current_goal or 'your work'}', or are we just witnessing another session of high-class slacking?",
            f"Close this tab right now. '{current_goal or 'Your goals'}' are waiting for you!"
        ]
        return {
            "category": "Distraction",
            "reason": "Matches known distraction domains.",
            "warning_message": random.choice(roasts)
        }
    elif any(k in url_lower for k in productive_keywords) or any(k in title_lower for k in productive_keywords):
        return {
            "category": "Productive",
            "reason": "Matches known productive domains/keywords.",
            "warning_message": ""
        }
    else:
        return {
            "category": "Neutral",
            "reason": "Unrecognized domain. Defaulting to Neutral.",
            "warning_message": ""
        }
