"""
Daily topic-matched updater for OICL AO Medical Officer (BDS) app.
Generates 50 questions PER TOPIC for today's scheduled Day (Jan 1 - Mar 7, 2027).
Before Jan 1, 2027 it generates Day 1 topics so you can test immediately.
"""
import datetime
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Q_PATH = ROOT / "data" / "questions.json"
P_PATH = ROOT / "data" / "playlists.json"
MAX_QUESTIONS = 2000
QUESTIONS_PER_TOPIC = 50
BATCH_SIZE = 25

# Key daily topics mapped from Jan 1, 2027 (Day 1) to Mar 7, 2027 (Day 66)
DAILY_TOPICS = {
    1: [("Quantitative Aptitude", "Simplification & Approximation"), ("Reasoning Ability", "Inequalities"), ("English Language", "Grammar Rules 1-10")],
    2: [("Quantitative Aptitude", "Missing Number Series"), ("Reasoning Ability", "Syllogism (Only a few)"), ("English Language", "Grammar Rules 11-25")],
    3: [("Quantitative Aptitude", "Quadratic Equations"), ("Reasoning Ability", "Blood Relations & Direction"), ("English Language", "Reading Comprehension")],
    4: [("Quantitative Aptitude", "Prelims Mixed Speed Maths"), ("Reasoning Ability", "Prelims Mixed Reasoning"), ("English Language", "Grammar Rules 26-40")],
    5: [("Quantitative Aptitude", "Percentage & Ratio"), ("Reasoning Ability", "Chinese Coding-Decoding"), ("English Language", "Cloze Test")],
    6: [("Quantitative Aptitude", "Profit, Loss & Discount"), ("Reasoning Ability", "Order & Ranking"), ("English Language", "Grammar Rules 41-55")],
    7: [("Quantitative Aptitude", "Table Data Interpretation"), ("English Language", "Para Jumbles")],
    8: [("Quantitative Aptitude", "Simple & Compound Interest"), ("Reasoning Ability", "Linear Seating Arrangement"), ("English Language", "Grammar Rules 56-70")],
    9: [("Quantitative Aptitude", "Bar & Pie Data Interpretation"), ("Reasoning Ability", "Circular Seating Arrangement"), ("English Language", "Reading Comprehension")],
    11: [("Quantitative Aptitude", "Time & Work / Pipes"), ("Reasoning Ability", "Floor & Flat Puzzles")],
    12: [("Quantitative Aptitude", "Line Chart Data Interpretation"), ("Reasoning Ability", "Box & Stack Puzzles"), ("English Language", "Grammar Rules 71-90")],
    13: [("Quantitative Aptitude", "Time, Speed, Distance & Boats"), ("Reasoning Ability", "Month & Date Puzzles"), ("English Language", "Error Spotting")],
    14: [("Quantitative Aptitude", "Mixture, Alligation & Ages"), ("English Language", "Grammar Rules 91-120")],
    16: [("Quantitative Aptitude", "Wrong Number Series"), ("Quantitative Aptitude", "Caselet DI")],
    26: [("General & Insurance Awareness", "History of Indian Insurance & OICL"), ("Medical & BDS Knowledge", "Anatomy & Physiology Basics")],
    27: [("General & Insurance Awareness", "IRDAI & Principles of Insurance"), ("Medical & BDS Knowledge", "General Pharmacology I (Antibiotics & NSAIDs)")],
    28: [("General & Insurance Awareness", "Health Insurance Terms (TPA, Cashless, Co-pay)"), ("Medical & BDS Knowledge", "General Pharmacology II (Emergency Drugs)")],
    29: [("Medical & BDS Knowledge", "Microbiology & Sterilization")],
    32: [("Medical & BDS Knowledge", "General Pathology & Hematology"), ("Reasoning Ability", "Machine Input-Output")],
    33: [("General & Insurance Awareness", "Union Budget & Health Schemes")],
    34: [("Reasoning Ability", "Critical Reasoning"), ("General & Insurance Awareness", "Ayushman Bharat & PM-JAY")],
    35: [("Medical & BDS Knowledge", "PSM & Epidemiology")],
    36: [("Medical & BDS Knowledge", "General Medicine Emergencies")],
    37: [("General & Insurance Awareness", "Government Insurance Schemes"), ("Quantitative Aptitude", "Data Sufficiency")],
    39: [("Quantitative Aptitude", "Mensuration & Probability"), ("Medical & BDS Knowledge", "Oral Pathology")],
    40: [("General & Insurance Awareness", "RBI Monetary Policy & Banking"), ("Medical & BDS Knowledge", "Biomedical Waste Management")],
    42: [("Medical & BDS Knowledge", "Dental Materials")],
    43: [("Medical & BDS Knowledge", "Medical Ethics & Medico-Legal Basics")],
    47: [("Medical & BDS Knowledge", "Endocrine, GI & Renal Medicine")],
    48: [("Medical & BDS Knowledge", "Oral Medicine & Radiology")],
    49: [("Medical & BDS Knowledge", "Infectious Diseases & Vaccines")],
    50: [("General & Insurance Awareness", "Health Insurance Underwriting & Claims")],
    53: [("Medical & BDS Knowledge", "Cardiology & Pulmonology")],
}

FALLBACK_ROTATION = [
    [("Quantitative Aptitude", "Data Interpretation & Arithmetic"), ("Reasoning Ability", "Puzzles & Seating Arrangement")],
    [("General & Insurance Awareness", "Insurance Awareness & Current Affairs"), ("Medical & BDS Knowledge", "Clinical Medicine & BDS Revision")],
]

def load_json(path, fallback):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return fallback

def get_today_day_number():
    # IST = UTC + 5:30
    ist_now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
    start = datetime.date(2027, 1, 1)
    day = (ist_now - start).days + 1
    if day < 1:
        return 1  # Before Jan 1, prepare Day 1 topics
    return min(day, 66)

def call_gemini(api_key, prompt):
    candidates = [
        os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "gemini-3.1-flash-lite",
        "gemini-3.8-flash",
    ]
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"}
    }).encode("utf-8")

    last_err = None
    for model in dict.fromkeys(candidates):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=45) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
                print(f"OK using {model}")
                return json.loads(text)
            except urllib.error.HTTPError as e:
                last_err = e
                print(f"{model} attempt {attempt + 1}: HTTP {e.code}")
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(5)
                    continue
                break
            except Exception as e:
                last_err = e
                print(f"{model} attempt {attempt + 1}: {e}")
                time.sleep(3)
    raise last_err

def build_prompt(subject, topic, count, batch_num):
    return f"""Generate exactly {count} UNIQUE, high-yield, exam-accurate multiple-choice questions for the OICL AO Scale-I Medical Specialist (BDS eligible) exam.
STRICT REQUIREMENT: Every question MUST be strictly on this single topic:
- Subject: {subject}
- Topic: {topic}
(Batch {batch_num}: cover EVERY possible examiner variation, trap, difficulty level P1/P2/P3, and twist.)

Return ONLY a valid JSON array (no markdown fences) where each object has exact keys:
"subject": "{subject}",
"topic": "{topic}",
"priority": "P1" | "P2" | "P3",
"variation": short 2-4 word twist label,
"q": question text,
"opts": array of 4 or 5 concise option strings,
"ans": 0-based integer index of the correct option,
"exp": concise 1-2 sentence explanation or shortcut.
"""

def refresh_questions():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("No GEMINI_API_KEY secret set; skipping.")
        return

    existing = load_json(Q_PATH, [])
    if not isinstance(existing, list):
        existing = []
    seen = {str(x.get("q", "")).strip().lower() for x in existing}

    day_num = get_today_day_number()
    topics = DAILY_TOPICS.get(day_num, FALLBACK_ROTATION[day_num % len(FALLBACK_ROTATION)])
    print(f"Preparing Day {day_num} topics: {topics}")

    total_added = 0
    for subject, topic in topics:
        already = sum(1 for x in existing if x.get("topic", "").lower() == topic.lower())
        needed = QUESTIONS_PER_TOPIC - already
        if needed <= 0:
            print(f"Topic '{topic}' already has {already} questions. Skipping.")
            continue

        batch_num = 1
        while needed > 0:
            ask = min(BATCH_SIZE, needed)
            print(f"Generating {ask} Qs for [{subject}] {topic} (batch {batch_num})...")
            try:
                items = call_gemini(api_key, build_prompt(subject, topic, ask, batch_num))
            except Exception as e:
                print(f"Batch failed for {topic}: {e}")
                break

            added_batch = 0
            for i, item in enumerate(items if isinstance(items, list) else []):
                if not isinstance(item, dict):
                    continue
                q = str(item.get("q", "")).strip()
                opts = item.get("opts")
                ans = item.get("ans")
                if not q or q.lower() in seen or not isinstance(opts, list) or len(opts) < 2 or len(opts) > 5 or not isinstance(ans, int) or not (0 <= ans < len(opts)):
                    continue
                existing.append({
                    "id": f"d{day_num}_{int(time.time())}_{total_added}_{i}",
                    "subject": subject[:60],
                    "topic": topic[:60],
                    "priority": item.get("priority") if item.get("priority") in ("P1", "P2", "P3") else "P1",
                    "variation": f"Day {day_num} · " + str(item.get("variation", "Practice"))[:38],
                    "q": q[:800],
                    "opts": [str(o)[:240] for o in opts],
                    "ans": ans,
                    "exp": str(item.get("exp", ""))[:800]
                })
                seen.add(q.lower())
                total_added += 1
                added_batch += 1

            needed -= added_batch
            batch_num += 1
            if needed > 0:
                time.sleep(5)  # Respect free-tier RPM limit
            if added_batch == 0:
                break

    existing = existing[-MAX_QUESTIONS:]
    Q_PATH.parent.mkdir(parents=True, exist_ok=True)
    Q_PATH.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done! Added {total_added} new questions (total in bank: {len(existing)}).")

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
        videos = [
            {
                "title": it.get("snippet", {}).get("title", ""),
                "channel": it.get("snippet", {}).get("channelTitle", ""),
                "url": f"https://www.youtube.com/watch?v={it.get('id', {}).get('videoId')}",
                "publishedAt": it.get("snippet", {}).get("publishedAt", "")
            }
            for it in res.get("items", []) if it.get("id", {}).get("videoId")
        ]
        data = {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "top_videos": videos}
        P_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Checked YouTube: saved {len(videos)} fresh videos.")
    except Exception as e:
        print("YouTube check failed:", e)

if __name__ == "__main__":
    refresh_questions()
    check_youtube()
    
