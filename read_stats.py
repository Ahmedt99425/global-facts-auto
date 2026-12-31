"""Reads the titles and descriptions of the channel's recent uploads. Changes nothing."""
import json, sys
from youtube_localize import token, channel, uploads, call
tok = token(); ch = channel(tok, sys.argv[1])
ids = ",".join(v for v, _ in uploads(tok, ch))
for v in call("GET", "videos", tok, params={"part": "snippet,localizations", "id": ids})["items"]:
    print("TEXT", json.dumps({"id": v["id"], "title": v["snippet"]["title"], "desc": v["snippet"]["description"], "tags": v["snippet"].get("tags"), "de": v.get("localizations", {}).get("de"), "en": v.get("localizations", {}).get("en")}, ensure_ascii=False))
