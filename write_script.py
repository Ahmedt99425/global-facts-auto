"""Finds a topic, writes a script from its Wikipedia article, checks every line, picks free pictures.

usage: python write_script.py        # writes scripts/NNN-topic.json and prints its path last
"""
import base64, datetime, json, os, re, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
UA = {"User-Agent": "global-facts-auto/1.0 (https://github.com/Ahmedt99425/global-facts-auto)"}
MODELS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3-flash-preview"]
SMALL = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]    # topic ideas only: they miss mistakes when checking
CATEGORIES = ["space", "history", "strange places", "science", "unbelievable true stories", "mysterious events",
              "animals and nature", "inventions and engineering"]
FREE = re.compile(r"^(public domain|pd\b.*|cc0.*|cc by \d\.\d( [a-z]{2,3})?|cc-by-\d\.\d)$", re.I)
S, A, O = "STRING", "ARRAY", "OBJECT"


BUSY = {}                     # model -> time until which it is skipped
DEADLINE = time.time() + 20 * 60


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------- Gemini ----------
def gemini(parts, schema, temperature=0.7, models=MODELS):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("PROBLEM: the GEMINI_API_KEY secret is missing")
    if isinstance(parts, str):
        parts = [{"text": parts}]
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"temperature": temperature, "responseMimeType": "application/json",
                                 "responseSchema": schema}}
    last = ""
    for pause in (0, 20, 60, 120, 240):
        time.sleep(pause)
        for model in models:
            if BUSY.get(model, 0) > time.time() and pause < 60:
                continue
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key}, json=body, timeout=90)
                if r.status_code == 200:
                    text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]
                                   if not p.get("thought"))
                    out = json.loads(text)
                    log("  model:", model)
                    return out
                last = f"{model} {r.status_code}"
            except (requests.RequestException, KeyError, IndexError, ValueError) as e:
                last = f"{model} {type(e).__name__}"
            BUSY[model] = time.time() + 240
            log("  busy:", last)
    raise SystemExit(f"PROBLEM: Gemini did not answer ({last}). Try again later.")


# ---------- Wikipedia and Commons ----------
def wiki(site, **params):
    r = requests.get(f"https://{site}/w/api.php", headers=UA, timeout=40,
                     params={"format": "json", "formatversion": 2, "action": "query", **params})
    r.raise_for_status()
    return r.json().get("query", {})


def article(title):
    pages = wiki("en.wikipedia.org", prop="extracts|info|pageprops", inprop="url", explaintext=1, redirects=1,
                 titles=title).get("pages", [])
    page = pages[0] if pages else {}
    text = page.get("extract", "")
    if len(text) < 3000 or "disambiguation" in page.get("pageprops", {}):
        return None
    text = re.split(r"\n== *(?:See also|References|Notes|External links|Further reading) *==", text)[0]
    return page["title"], page["fullurl"], text[:40000]


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


def pictures(title):
    """Photos on the article page, then a Commons search. Only public domain, CC0 and CC BY."""
    info = dict(prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=1920)
    pages = wiki("en.wikipedia.org", generator="images", gimlimit=50, titles=title, **info).get("pages", [])
    pages += wiki("commons.wikimedia.org", generator="search", gsrnamespace=6, gsrlimit=30,
                  gsrsearch=f"{title} filetype:bitmap", **info).get("pages", [])
    found, seen = [], set()
    for p in pages:
        i = (p.get("imageinfo") or [{}])[0]
        meta = {k: plain(v.get("value") if isinstance(v.get("value"), str) else "")
                for k, v in (i.get("extmetadata") or {}).items()}
        name = p["title"].split(":", 1)[1]
        if (name in seen or i.get("mime") not in ("image/jpeg", "image/png") or min(i["width"], i["height"]) < 700
                or not FREE.match(meta.get("LicenseShortName", "")) or meta.get("Restrictions")
                or max(i["width"], i["height"]) / min(i["width"], i["height"]) > 2.6):
            continue
        seen.add(name)
        found.append({"name": name, "url": i["thumburl"] if i["width"] > 1920 else i["url"],
                      "about": meta.get("ImageDescription", "")[:200],
                      "credit": f"{re.sub(r'[.][A-Za-z]+$', '', name)[:80]} - {meta.get('Artist', 'unknown')[:60]}, "
                                f"{meta['LicenseShortName']}, Wikimedia Commons"})
    return found[:14]


# ---------- steps ----------
def used_topics():
    out = ["Venus"]
    for f in sorted(SCRIPTS.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        out.append(d.get("topic") or d["title"])
    return out


def propose(category, used):
    return gemini(
        f"""Suggest 8 topics for a 35-second YouTube Short in English for a worldwide audience. Category: {category}.
Each topic must be the exact title of an existing English Wikipedia article about ONE concrete thing: a place, object,
event, animal, mission, machine. It needs one surprising fact that a viewer would repeat to a friend, and the article
should have several photographs. Prefer things that few people know over famous list-type facts.
Not allowed: living people, politics of the last 60 years, religion disputes, medicine, crime against people, gore,
suicide, conspiracy claims, anything the article itself calls a hoax or unproven unless that is the story.
Already used, do not repeat or come close: {'; '.join(used[-200:])}""",
        {"type": A, "items": {"type": O, "properties": {"article": {"type": S}, "surprise": {"type": S}},
                              "required": ["article", "surprise"]}}, 1.1, SMALL + MODELS)


SCRIPT = {"type": O, "required": ["title", "description", "tags", "scenes"], "properties": {
    "title": {"type": S}, "description": {"type": S}, "tags": {"type": A, "items": {"type": S}},
    "scenes": {"type": A, "items": {"type": O, "required": ["sentences", "evidence", "picture"], "properties": {
        "sentences": {"type": A, "items": {"type": S}},
        "evidence": {"type": A, "items": {"type": S}},
        "picture": {"type": S},
        "compare": {"type": O, "nullable": True, "required": ["heading", "bars"], "properties": {
            "heading": {"type": S}, "bars": {"type": A, "items": {"type": O, "required": ["label", "value"],
                "properties": {"label": {"type": S}, "value": {"type": "INTEGER"}}}}}}}}}}}


def write(title, surprise, text, photos, problems=(), draft=None):
    prompt = f"""Write the narration of a YouTube Short in English, using ONLY facts stated in the article below.
Topic: {title}. The surprise to build on, if the article supports it: {surprise}

How it should sound: a person telling a friend something they just found out. Short spoken sentences, plain words,
exact numbers and names. Your own wording, never a sentence from the article.
- 6 or 7 scenes, 1 or 2 sentences each, 80 to 105 words in total.
- Sentence 1 states the surprising thing itself, in under 12 words. No greeting, no "did you know", no "imagine".
- Then what happened or how it works, in order. Save one more unexpected detail for the second half.
- Last sentence: a short natural question to the viewer, or a line that leads back into sentence 1.
- No hype words such as incredible, mind-blowing, shocking. No dashes, brackets, symbols or abbreviations: the text is
  read aloud, so write "percent", "kilometers", "degrees". Numbers as digits.
- If historians or scientists are unsure, say so.
For each scene give "evidence": the exact phrases copied from the article that prove every fact in it (empty only for a
question), and "picture": what a photo for this scene should show. These photos exist, so plan scenes they can honestly
illustrate, and open with something the best one shows:
{chr(10).join("  - " + p["name"] + ": " + p["about"][:120] for p in photos)}
"compare": use for at most one scene, and only when two amounts in the same unit are the point; whole numbers, heading
naming the unit in at most 26 characters, labels of at most 14 characters. Otherwise null.
"title": at most 60 characters, true, says the surprising thing. "description": 2 plain sentences.
"tags": 6 short tags, the most specific first.
"""
    if problems:
        prompt += f"\nYour last draft had problems. Fix them:\n- " + "\n- ".join(problems) + f"\nDraft: {json.dumps(draft)}\n"
    return gemini(prompt + f"\nARTICLE\n{text}", SCRIPT, 0.8)


def norm(s):
    s = s.lower().replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015\u2212]", "-", s)).strip(" .,;:\"'")


def check(draft, text):
    """Machine checks first, then an independent fact check against the article."""
    bad, body = [], norm(text)
    lines = [s for sc in draft["scenes"] for s in sc["sentences"]]
    words = sum(len(s.split()) for s in lines)
    if not 65 <= words <= 125:
        bad.append(f"{words} words in total; stay between 80 and 105")
    if not 5 <= len(draft["scenes"]) <= 8:
        bad.append("use 6 or 7 scenes")
    if len(draft["title"]) > 70:
        bad.append("the title is too long")
    for sc in draft["scenes"]:
        for q in sc["evidence"]:
            if norm(q) not in body:
                bad.append(f"this evidence is not an exact copy from the article: {q[:120]}")
        c = sc.get("compare")
        if c and (len(c["bars"]) not in (2, 3) or len(c["heading"]) > 30 or any(len(b["label"]) > 16 for b in c["bars"])
                  or min(b["value"] for b in c["bars"]) <= 0):
            bad.append("the compare chart breaks the rules; fix it or use null")
    tokens = re.findall(r"[a-z0-9']+", body)
    grams = {tuple(tokens[i:i + 8]) for i in range(len(tokens) - 7)}
    for s in lines:
        t = re.findall(r"[a-z0-9']+", norm(s))
        if any(tuple(t[i:i + 8]) in grams for i in range(len(t) - 7)):
            bad.append(f"too close to the article's own wording: {s}")
    if bad:
        return bad
    claims = lines + [draft["title"]] + [draft["description"]]
    claims += [json.dumps(sc["compare"]) for sc in draft["scenes"] if sc.get("compare")]
    verdict = gemini(
        "You are a strict fact checker. For each numbered line decide whether the article fully supports it, including "
        "numbers, dates, who did it, places and limits (such as 'in western Europe'), cause and effect, superlatives and what "
        "is left out in a misleading way. A plain question to the "
        "viewer is fine. Judge only by the article.\n\n" + "\n".join(f"{i}. {c}" for i, c in enumerate(claims)) +
        f"\n\nARTICLE\n{text}",
        {"type": A, "items": {"type": O, "required": ["line", "supported", "reason"], "properties": {
            "line": {"type": "INTEGER"}, "supported": {"type": "BOOLEAN"}, "reason": {"type": S}}}}, 0)
    if {v["line"] for v in verdict} < set(range(len(claims))):
        return ["the fact check was incomplete"]
    return [f"not supported: {claims[v['line']]} ({v['reason']})" for v in verdict
            if not v["supported"] and 0 <= v["line"] < len(claims)]


def assign(draft, photos):
    """Let the model look at the pictures and match them to scenes. Returns one index per scene or None."""
    parts = [{"text": "Scenes of a short video:\n" + "\n".join(
        f"{i}. {' '.join(sc['sentences'])} (wanted: {sc['picture']})" for i, sc in enumerate(draft["scenes"])) +
        "\n\nPictures follow. For every scene choose the picture that honestly fits the words. Never pick a picture that "
        "would make the viewer believe something false (another place, person, animal, object, culture, century or event). Skip logos, documents, "
        "diagrams full of text, watermarks, collages and anything disturbing. Use each picture once if possible, never "
        "more than twice, never in neighbouring scenes. The first scene needs the most striking picture. "
        "Use -1 when nothing fits."}]
    for i, p in enumerate(photos):
        r = requests.get(p["url"], headers=UA, timeout=60)
        if r.status_code != 200:
            continue
        import cv2, numpy as np
        img = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            continue
        k = 640 / max(img.shape[:2])
        jpg = cv2.imencode(".jpg", cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA))[1].tobytes()
        parts += [{"text": f"Picture {i}: {p['name']}. {p['about']}"},
                  {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(jpg).decode()}}]
        time.sleep(0.5)
    picks = gemini(parts, {"type": A, "items": {"type": O, "required": ["scene", "picture"], "properties": {
        "scene": {"type": "INTEGER"}, "picture": {"type": "INTEGER"}}}}, 0.2)
    by_scene = {p["scene"]: p["picture"] for p in picks if 0 <= p["picture"] < len(photos)}
    need = [i for i, sc in enumerate(draft["scenes"]) if not sc.get("compare")]
    # a scene without its own picture stays on the one before it
    for i in need:
        if i not in by_scene:
            before = [by_scene[j] for j in need if j < i and j in by_scene]
            if before:
                by_scene[i] = before[-1]
    if any(i not in by_scene for i in need) or len({by_scene[i] for i in need}) < 4:
        log("  not enough fitting pictures:", by_scene)
        return None
    return by_scene


def main():
    used = used_topics()
    start = int(os.environ.get("CATEGORY_OFFSET", "0")) + len(used) + datetime.date.today().toordinal()
    for n in range(3):
        category = CATEGORIES[(start + n) % len(CATEGORIES)]
        log("category:", category)
        ready = []
        for idea in propose(category, used):
            found = article(idea["article"])
            photos = pictures(found[0]) if found and found[0] not in used else []
            log("topic:", idea["article"], "|", len(photos), "free pictures |", idea["surprise"])
            if len(photos) >= 4:
                ready.append((len(photos), idea, found, photos))
        for _, idea, (title, url, text), photos in sorted(ready, key=lambda x: -min(x[0], 10)):
            if time.time() > DEADLINE:
                raise SystemExit("PROBLEM: Gemini is too busy, no script was finished in 20 minutes")
            log("trying:", title)
            draft, problems = None, []
            for _ in range(3):
                draft = write(title, idea["surprise"], text, photos, problems, draft)
                problems = check(draft, text)
                log("  problems:", problems or "none")
                if not problems:
                    break
            if problems:
                continue
            picks = assign(draft, photos)
            if not picks:
                continue
            scenes, shown = [], set()
            for i, sc in enumerate(draft["scenes"]):
                if sc.get("compare"):
                    v = {"type": "compare", "heading": sc["compare"]["heading"].upper(),
                         "bars": [{"label": b["label"].upper(), "value": b["value"]} for b in sc["compare"]["bars"]]}
                else:
                    v = {"type": "commons", "url": photos[picks[i]]["url"], "credit": photos[picks[i]]["credit"]}
                    if picks[i] in shown:              # second time: a closer look
                        v["crop"] = [0.16, 0.16, 0.84, 0.84]
                    shown.add(picks[i])
                scenes.append({"say": sc["sentences"], "evidence": sc["evidence"], "visual": v})
            number = max([int(f.name[:3]) for f in SCRIPTS.glob("[0-9][0-9][0-9]-*.json")] or [0]) + 1
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-")
            path = SCRIPTS / f"{number:03}-{slug}.json"
            path.write_text(json.dumps({
                "topic": title, "category": category, "title": draft["title"],
                "description": draft["description"] + "\n\nNarration: AI voice.", "tags": draft["tags"][:8],
                "sources": [url], "channel": "SCARS TO SPARKS", "voice": "am_michael", "speed": 1.0, "scenes": scenes,
            }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(path.relative_to(ROOT).as_posix())
            return
    raise SystemExit("PROBLEM: no topic passed all checks this time")


if __name__ == "__main__":
    main()
