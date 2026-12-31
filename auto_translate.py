"""Adds the prepared translations (translations.json) to the channel's videos once they are live on YouTube.
Only languages a video does not have yet are added; the Turkish text and existing translations stay as they are.
usage: python auto_translate.py test|write
"""
import json, re, sys
from pathlib import Path

import youtube_localize as yl


def key(title):
    """Title for comparing: hashtags, punctuation, spaces and case do not matter."""
    return "".join(c for c in yl.plain(re.sub(r"#\S+", " ", title)) if c.isalnum())


def main(write):
    data = json.loads(Path(__file__).with_name("translations.json").read_text(encoding="utf-8"))
    texts = {key(v["title"]): v for v in data["videos"]}
    if len(texts) != len(data["videos"]):
        raise SystemExit("PROBLEM: two entries in translations.json have the same title")
    tok = yl.token()
    ch = yl.channel(tok, data["channel"])
    ids = [v for v, _ in yl.uploads(tok, ch)]
    items = yl.call("GET", "videos", tok, params={"part": "snippet,status,localizations", "id": ",".join(ids)}).get("items", [])
    added = complete = failed = 0
    for v in items:
        title = v["snippet"]["title"]
        entry = texts.get(key(title))
        if not entry:
            print(f"NO TEXT {v['id']} | {title}")
            continue
        missing = {c: l for c, l in entry["langs"].items() if c not in (v.get("localizations") or {})}
        if not missing:
            complete += 1
            continue
        try:
            yl.localize(tok, v["id"], missing, write)
            added += 1
        except SystemExit as e:      # one video must not stop the others
            failed += 1
            print(e)
    print(f"RESULT {'written' if write else 'would write'} {added} | already complete {complete} | failed {failed} | videos {len(items)}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    if sys.argv[1:] not in (["test"], ["write"]):
        raise SystemExit(__doc__)
    main(sys.argv[1] == "write")
