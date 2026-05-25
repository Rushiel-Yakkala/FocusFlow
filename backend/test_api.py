import urllib.request
import json

def make_post(url, data):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode("utf-8"))

def make_get(url):
    with urllib.request.urlopen(url) as response:
        return json.loads(response.read().decode("utf-8"))

base_url = "http://127.0.0.1:8000"

print("--- Step 1: Send Productive Visit ---")
res1 = make_post(f"{base_url}/analyze", {"url": "https://github.com/google/gemini", "title": "GitHub - Google/Gemini"})
print(json.dumps(res1, indent=2))

print("\n--- Step 2: Send Distraction Visit 1 ---")
res2 = make_post(f"{base_url}/analyze", {"url": "https://youtube.com/watch?v=123", "title": "Funny Cat Videos"})
print(json.dumps(res2, indent=2))

print("\n--- Step 3: Send Distraction Visit 2 ---")
res3 = make_post(f"{base_url}/analyze", {"url": "https://twitter.com/home", "title": "Twitter Feed"})
print(json.dumps(res3, indent=2))

print("\n--- Step 4: Send Distraction Visit 3 (Should trigger BLOCK) ---")
res4 = make_post(f"{base_url}/analyze", {"url": "https://instagram.com/p/123", "title": "Instagram post"})
print(json.dumps(res4, indent=2))

print("\n--- Step 5: Check History and Focus Score ---")
hist = make_get(f"{base_url}/history")
print(json.dumps(hist, indent=2))
