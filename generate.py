#!/usr/bin/env python3
"""Generate per-lesson quizzes + English dictation words for «أنا عبقري».

Free only: lesson lists come from the public playlist pages (no YouTube API key),
content comes from Gemini 2.5 Flash free tier (GEMINI_API_KEY secret).
Output: quizzes/<gradeKey>-<subjectSlug>.json
  { "<videoId>": { "questions": [ {"q","options":[4],"answer":0} ], "words": [ {"w","m"} ] } }
"""
import json, os, re, sys, time, urllib.request

CATALOG = os.environ.get("CATALOG", "catalog.json")
OUT_DIR = os.environ.get("OUT_DIR", "quizzes")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
KEY = os.environ.get("GEMINI_API_KEY", "").strip()
API = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % MODEL


def slug(name):
    name = re.sub(r"\s+", "-", (name or "").strip())
    return re.sub(r"[^\w\u0600-\u06FF-]", "", name) or "subject"


def playlist_videos(playlist_url):
    req = urllib.request.Request(playlist_url, headers={
        "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124 Mobile Safari/537.36",
        "Accept-Language": "ar,en;q=0.8"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    found, seen = [], set()
    for vid in re.findall(r'"videoId":"([\w-]{11})"', html):
        if vid in seen:
            continue
        seen.add(vid)
        m = re.search(r'"videoId":"%s".{0,600}?"text":"(.*?)"' % vid, html)
        title = m.group(1) if m else ""
        if "\\u" in title:
            title = title.encode().decode("unicode_escape", "ignore")
        found.append({"id": vid, "title": title})
    return found


def ask_gemini(subject, grade, title):
    prompt = ("أنت مدرس مصري. الدرس: «%s» — مادة %s — %s.\n"
              "اكتب ٥ أسئلة اختيار من متعدد مناسبة للمنهج المصري (٤ اختيارات لكل سؤال، "
              "والـ answer رقم الاختيار الصح من 0 لـ3).\n"
              "ولو المادة إنجليزي: أضف ٨ كلمات إنجليزية مهمة في الدرس مع معناها بالعربي.\n"
              'رد بـJSON فقط بالشكل: {"questions":[{"q":"...","options":["..","..","..",".."],"answer":0}],'
              '"words":[{"w":"..","m":".."}]}') % (title, subject, grade)
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}}).encode("utf-8")
    req = urllib.request.Request(API + "?key=" + KEY, data=body, headers={"Content-Type": "application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=90).read().decode("utf-8"))
    return json.loads(data["candidates"][0]["content"]["parts"][0]["text"])


def main():
    if not KEY:
        print("GEMINI_API_KEY missing", file=sys.stderr)
        return 1
    catalog = json.load(open(CATALOG, encoding="utf-8"))
    os.makedirs(OUT_DIR, exist_ok=True)
    total = 0
    for entry in catalog:
        grade, subject, url = entry["gradeKey"], entry["subject"], entry.get("playlist")
        if not url:
            continue
        target = os.path.join(OUT_DIR, "%s-%s.json" % (grade, slug(subject)))
        existing = json.load(open(target, encoding="utf-8")) if os.path.exists(target) else {}
        try:
            videos = playlist_videos(url)
        except Exception as e:
            print("playlist failed %s %s: %s" % (grade, subject, e), file=sys.stderr)
            continue
        for v in videos:
            if v["id"] in existing:
                continue
            try:
                existing[v["id"]] = ask_gemini(subject, entry.get("gradeName", grade), v["title"])
                total += 1
                print("ok %s %s %s" % (grade, subject, v["id"]))
            except Exception as e:
                print("gemini failed %s: %s" % (v["id"], e), file=sys.stderr)
            time.sleep(1.2)
        json.dump(existing, open(target, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("generated %d lessons" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
