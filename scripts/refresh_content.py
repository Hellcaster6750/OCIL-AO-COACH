"""
Zero-dependency free daily updater for OICL AO Medical Officer (BDS) app.
Uses GitHub Actions secrets:
  - GEMINI_API_KEY (required for daily AI questions; free tier from Google AI Studio)
  - YOUTUBE_API_KEY (optional; verifies YouTube playlist health & top new videos)
"""
import json
import os
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Q_PATH = ROOT / "data" / "questions.json"
P_PATH = ROOT / "data" / "playlists.json"
MAX_QUESTIONS = 180

PROMPT = """Generate 6 high-yield, original, exam-accurate multiple-choice questions for the OICL AO Scale-I Medical Specialist (BDS eligible) exam.
Include:
- 2 Medical & BDS Knowledge (Pharmacology, Microbiology, Emergencies, PSM, Oral Path, Biomedical Waste)
- 1 General & Insurance Awareness (IRDAI, Health Insurance terms, OICL, Principles, Govt Health Schemes)
- 1 Quantitative Aptitude (Approximation, Number Series, Quadratic, Arithmetic, or DI)
- 1 Reasoning Ability (Inequality, Syllogism 'only a few', Coding-Decoding, Blood Relation, or Direction)
- 1 English Language (Error spotting, Conditional, Phrase replacement, or Double filler)

Return ONLY a valid JSON array (no markdown fences) where each object has exact keys:
"subject" (one of: "Quantitative Aptitude", "Reasoning Ability", "English Language", "General & Insurance Awareness", "Medical & BDS Knowledge"),
"topic" (short string),
"priority" ("P1", "P2", or "P3"),
"variation" (short twist label),
"q" (question text),
"opts" (array of 4 or 5 concise option strings),
"ans" (0-based integer index of the correct option),
"exp" (concise 1-2 sentence explanation).
"""

def load_json(path, fallback):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return fallback

def fetch_gemini_questions(api_key):
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = json.dumps({
        "contents": [{"parts": [{"text": PROMPT}]}],
        "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"}
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text)

def refresh_questions():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    existing = load_json(Q_PATH, [])
    if not isinstance(existing, list):
        existing = []
    if not api_key:
        print("No GEMINI_API_KEY secret set; skipping AI generation.")
        return
    new_items = fetch_gemini_questions(api_key)
    seen = {str(x.get("q", "")).strip().lower() for x in existing}
    added = 0
    for i, item in enumerate(new_items):
        if not isinstance(item, dict):
            continue
        q = str(item.get("q", "")).strip()
        opts = item.get("opts")
        ans = item.get("ans")
        if not q or q.lower() in seen or not isinstance(opts, list) or len(opts) < 2 or len(opts) > 5 or not isinstance(ans, int) or not (0 <= ans < len(opts)):
            continue
        existing.append({
            "id": f"gh_{int(time.time())}_{i}",
            "subject": str(item.get("subject", "Medical & BDS Knowledge"))[:60],
            "topic": str(item.get("topic", "Daily AI"))[:60],
            "priority": item.get("priority") if item.get("priority") in ("P1", "P2", "P3") else "P1",
            "variation": str(item.get("variation", "AI Fresh"))[:50],
            "q": q[:800],
            "opts": [str(o)[:240] for o in opts],
            "ans": ans,
            "exp": str(item.get("exp", ""))[:800]
        })
        seen.add(q.lower())
        added += 1
    existing = existing[-MAX_QUESTIONS:]
    Q_PATH.parent.mkdir(parents=True, exist_ok=True)
    Q_PATH.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Added {added} new questions (total {len(existing)}).")

def check_youtube():
    yt_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    data = load_json(P_PATH, {"checked_at": None, "top_videos": []})
    if not yt_key:
        print("No YOUTUBE_API_KEY secret set; skipping YouTube check.")
        P_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return
    url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&maxResults=5&q=OICL+AO+Medical+Officer+preparation+2026+2027&order=date&key={yt_key}"
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        videos = []
        for it in res.get("items", []):
            vid = it.get("id", {}).get("videoId")
            sn = it.get("snippet", {})
            if vid:
                videos.append({
                    "title": sn.get("title", ""),
                    "channel": sn.get("channelTitle", ""),
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "publishedAt": sn.get("publishedAt", "")
                })
        data = {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "top_videos": videos}
        P_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Checked YouTube: saved {len(videos)} fresh videos.")
    except Exception as e:
        print("YouTube check failed:", e)

if __name__ == "__main__":
    refresh_questions()
    check_youtube()
    
