"""Reads view counts and the saved translations of the channel's recent uploads. Changes nothing."""
import json, sys
from youtube_localize import token, channel, uploads, call
tok = token(); ch = channel(tok, sys.argv[1])
ids = ",".join(v for v, _ in uploads(tok, ch))
for v in call("GET", "videos", tok, params={"part": "snippet,statistics,localizations", "id": ids})["items"]:
    s = v["snippet"]
    print("STAT", json.dumps({"title": s["title"], "views": v["statistics"].get("viewCount"), "default": s.get("defaultLanguage"), "audio": s.get("defaultAudioLanguage"),
          "langs": {k: x["title"] for k, x in v.get("localizations", {}).items()}}, ensure_ascii=False))
