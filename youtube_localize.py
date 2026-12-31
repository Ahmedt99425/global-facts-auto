"""Adds translated titles and descriptions to a video that is already on YouTube.
The keys come from the YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN secrets and are never printed.

usage: python youtube_localize.py check CHANNEL                       # reads the channel and its latest uploads, writes nothing
       python youtube_localize.py test  CHANNEL TITLE LANGS.json      # finds the video and shows what would change, writes nothing
       python youtube_localize.py write CHANNEL TITLE LANGS.json      # writes the translations, then reads them back
       python youtube_localize.py status CHANNEL                      # one VIDEO line (JSON) per recent upload: id, link, category, privacy; writes nothing
       python youtube_localize.py category test|write CHANNEL TITLE CATEGORY_ID   # sets one video's YouTube category, then reads it back
CHANNEL is the channel's name; nothing is read or written unless the signed-in channel has it.
TITLE is the video's title on YouTube (the Turkish one); exactly one recent upload must have it.
LANGS.json: {"en": {"title": "...", "description": "..."}, "de": {...}}. The Turkish title, description and tags stay as they are.
"""
import hashlib, json, os, re, sys, unicodedata
from pathlib import Path

import requests

API = "https://www.googleapis.com/youtube/v3"


def clean(name):
    """Saved values never hold spaces or line breaks; a phone often adds them when copying, so they are dropped."""
    v = "".join(os.environ.get(name, "").split())
    return v.strip("\"'“”‘’")


def shapes():
    """Says which saved value looks wrong, without showing any of them."""
    cid, sec, ref = (clean(n) for n in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    notes = []
    if not cid.endswith(".apps.googleusercontent.com"):
        notes.append("YT_CLIENT_ID does not end with .apps.googleusercontent.com" +
                     (" (it looks like the secret: the two may be swapped)" if sec.endswith(".apps.googleusercontent.com") or cid.startswith("GOCSPX-") else ""))
    if not sec.startswith("GOCSPX-"):
        notes.append("YT_CLIENT_SECRET does not start with GOCSPX-")
    if not ref.startswith("1//"):
        notes.append("YT_REFRESH_TOKEN does not start with 1//")
    for n, v in (("YT_CLIENT_ID", cid), ("YT_CLIENT_SECRET", sec), ("YT_REFRESH_TOKEN", ref)):
        if any(c in v for c in "\"'“”‘’") or not v.isascii():
            notes.append(f"{n} has quote marks or non-English letters inside")
    mark = lambda v: hashlib.sha256(v.encode()).hexdigest()[:6]   # changes when the saved value changes; reveals nothing
    notes.append(f"lengths: client id {len(cid)}, secret {len(sec)} (a Google secret has 35), refresh token {len(ref)}; "
                 f"marks: {mark(cid)} {mark(sec)} {mark(ref)}")
    return "; ".join(notes)


def token():
    need = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    missing = [n for n in need if not clean(n)]
    if missing:
        raise SystemExit("PROBLEM: these secrets are missing or empty: " + ", ".join(missing))
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": clean("YT_CLIENT_ID"), "client_secret": clean("YT_CLIENT_SECRET"),
        "refresh_token": clean("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"})
    if r.status_code != 200:
        try:
            body = r.json()
        except ValueError:
            body = {}
        err, why = body.get("error", r.status_code), body.get("error_description", "")
        if err == "invalid_grant":
            raise SystemExit("PROBLEM: PERMISSION EXPIRED. Google no longer accepts the saved refresh token "
                             f"({why}). While the Google app is in 'Testing' this happens every 7 days. Renew it: "
                             "OAuth Playground steps 6-9, then replace the YT_REFRESH_TOKEN secret.")
        if err in ("invalid_client", "unauthorized_client"):
            raise SystemExit(f"PROBLEM: Google does not accept the client ID and secret pair ({err}: {why}). "
                             f"Check: {shapes()}. The refresh token must also come from the same client.")
        raise SystemExit(f"PROBLEM: Google refused the saved permission: {err} {why}")
    return r.json()["access_token"]


def call(method, path, tok, **kw):
    r = requests.request(method, f"{API}/{path}", headers={"Authorization": f"Bearer {tok}"}, timeout=60, **kw)
    if r.status_code >= 300:
        try:
            msg = r.json()["error"]["message"]
        except Exception:
            msg = r.text[:200]
        raise SystemExit(f"PROBLEM: YouTube said {r.status_code}: {msg}")
    return r.json()


def plain(name):
    text = unicodedata.normalize("NFC", name or "").strip().lstrip("@")
    for a, b in (("\u0130", "i"), ("I", "i"), ("\u0131", "i")):
        text = text.replace(a, b)
    return "".join(text.casefold().split())


def channel(tok, wanted):
    items = call("GET", "channels", tok, params={"part": "snippet,contentDetails", "mine": "true"}).get("items", [])
    if len(items) != 1:
        raise SystemExit(f"PROBLEM: the permission reaches {len(items)} channels, not one")
    ch = items[0]
    names = (ch["snippet"]["title"], ch["snippet"].get("customUrl", ""))
    if plain(wanted) not in (plain(n) for n in names):
        raise SystemExit(f"PROBLEM: the permission is for '{names[0]}', not '{wanted}'; nothing done")
    return ch


def uploads(tok, ch):
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    data = call("GET", "playlistItems", tok, params={"part": "snippet", "playlistId": pl, "maxResults": 50})
    return [(i["snippet"]["resourceId"]["videoId"], i["snippet"]["title"]) for i in data.get("items", [])]


def find(tok, ch, title):
    fits = [v for v, t in uploads(tok, ch) if unicodedata.normalize("NFC", t).strip() == unicodedata.normalize("NFC", title).strip()]
    if len(fits) != 1:
        raise SystemExit(f"PROBLEM: {len(fits)} of the latest 50 uploads are called '{title}'; nothing done")
    return fits[0]


def read_langs(path):
    langs = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(langs, dict) or not langs:
        raise SystemExit("PROBLEM: the translations are empty")
    for code, l in langs.items():
        if not re.fullmatch(r"[a-z]{2,3}(-[A-Za-z]{2,4})?", code) or code == "tr":
            raise SystemExit(f"PROBLEM: '{code}' is not a language code that can be added")
        if not isinstance(l, dict) or not str(l.get("title", "")).strip():
            raise SystemExit(f"PROBLEM: {code} has no title")
        t, d = str(l["title"]).strip(), str(l.get("description", "")).strip()
        if len(t) > 100 or len(d) > 5000 or "<" in t + d or ">" in t + d:
            raise SystemExit(f"PROBLEM: {code} title or description is too long or has < >")
        langs[code] = {"title": t, "description": d}
    return langs


def localize(tok, vid, langs, write):
    v = call("GET", "videos", tok, params={"part": "snippet,localizations", "id": vid})["items"][0]
    sn = v["snippet"]
    base = sn.get("defaultLanguage") or "tr"
    if base != "tr" and not base.startswith("tr"):
        raise SystemExit(f"PROBLEM: the video's own language is set to '{base}', not Turkish; nothing done")
    loc = dict(v.get("localizations") or {})
    for code, l in sorted(loc.items()):
        print(f"NOW {code}: {l.get('title', '')}")
    loc.update(langs)
    print(f"VIDEO {vid} | {sn['title']} | own language {base}")
    for code, l in langs.items():
        print(f"{'WRITE' if write else 'WOULD WRITE'} {code}: {l['title']}")
    if not write:
        print("TEST ok, nothing written")
        return
    body = {"id": vid, "localizations": loc, "snippet": {
        "title": sn["title"], "description": sn.get("description", ""), "categoryId": sn["categoryId"], "defaultLanguage": base}}
    if sn.get("tags"):
        body["snippet"]["tags"] = sn["tags"]
    if sn.get("defaultAudioLanguage"):
        body["snippet"]["defaultAudioLanguage"] = sn["defaultAudioLanguage"]
    call("PUT", "videos", tok, params={"part": "snippet,localizations"}, json=body)
    back = call("GET", "videos", tok, params={"part": "snippet,localizations", "id": vid})["items"][0]
    bad = [c for c, l in langs.items() if (back.get("localizations") or {}).get(c, {}).get("title") != l["title"]]
    if bad:
        import time
        time.sleep(20)   # YouTube can take a moment to show a change
        back = call("GET", "videos", tok, params={"part": "snippet,localizations", "id": vid})["items"][0]
        bad = [c for c, l in langs.items() if (back.get("localizations") or {}).get(c, {}).get("title") != l["title"]]
    if bad or back["snippet"]["title"] != sn["title"]:
        raise SystemExit("PROBLEM: read-back does not match for " + ", ".join(bad or ["the Turkish title"]))
    print("DONE: " + ", ".join(langs) + " added and read back")


CATEGORIES = {"1", "15", "24", "27", "28"}   # Film & Animation, Pets & Animals, Entertainment, Education, Science & Technology


def status(tok, ch):
    """Reads the recent uploads with the category YouTube really holds for each."""
    ids = [v for v, _ in uploads(tok, ch)]
    if not ids:
        return
    items = call("GET", "videos", tok, params={"part": "snippet,status", "id": ",".join(ids)}).get("items", [])
    for v in items:
        sn, st = v["snippet"], v.get("status", {})
        print("VIDEO " + json.dumps({"id": v["id"], "title": sn["title"], "categoryId": sn.get("categoryId"),
                                     "privacy": st.get("privacyStatus"), "uploadStatus": st.get("uploadStatus"),
                                     "failure": st.get("failureReason") or st.get("rejectionReason"),
                                     "publishedAt": sn.get("publishedAt"), "publishAt": st.get("publishAt"),
                                     "url": f"https://www.youtube.com/shorts/{v['id']}"}, ensure_ascii=False))


def set_category(tok, vid, category, write):
    """Changes only the category; title, description, tags, languages and translations stay as they are."""
    if category not in CATEGORIES:
        raise SystemExit(f"PROBLEM: category {category} is not one of " + ", ".join(sorted(CATEGORIES)))
    sn = call("GET", "videos", tok, params={"part": "snippet", "id": vid})["items"][0]["snippet"]
    print(f"VIDEO {vid} | {sn['title']} | category now {sn.get('categoryId')} | wanted {category}")
    if sn.get("categoryId") == category:
        print("SAME, nothing to change")
        return
    if not write:
        print("TEST ok, nothing written")
        return
    body = {"id": vid, "snippet": {"title": sn["title"], "description": sn.get("description", ""), "categoryId": category}}
    for k in ("tags", "defaultLanguage", "defaultAudioLanguage"):
        if sn.get(k):
            body["snippet"][k] = sn[k]
    call("PUT", "videos", tok, params={"part": "snippet"}, json=body)
    import time
    for wait in (0, 20):
        time.sleep(wait)
        back = call("GET", "videos", tok, params={"part": "snippet", "id": vid})["items"][0]["snippet"]
        if back.get("categoryId") == category and back["title"] == sn["title"]:
            print(f"DONE: category {category}, read back")
            return
    raise SystemExit(f"PROBLEM: read-back shows category {back.get('categoryId')}, not {category}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "check":
        tok = token(); ch = channel(tok, a[1])
        print("OK channel:", ch["snippet"]["title"])
        for vid, t in uploads(tok, ch)[:5]:
            print("UPLOAD", vid, "|", t)
    elif len(a) == 2 and a[0] == "status":
        tok = token(); ch = channel(tok, a[1])
        print("OK channel:", ch["snippet"]["title"])
        status(tok, ch)
    elif len(a) == 5 and a[0] == "category" and a[1] in ("test", "write"):
        tok = token(); ch = channel(tok, a[2])
        set_category(tok, find(tok, ch, a[3]), a[4], a[1] == "write")
    elif len(a) == 4 and a[0] in ("test", "write"):
        langs = read_langs(a[3])
        tok = token(); ch = channel(tok, a[1])
        localize(tok, find(tok, ch, a[2]), langs, a[0] == "write")
    else:
        raise SystemExit(__doc__)
