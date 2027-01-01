"""Searches YouTube for channels with a similar name. Changes nothing."""
import youtube_localize as yl
tok = yl.token()
for n in ("Kivilo", "Tolbiko", "Lumbik", "Tealiko", "Pebbiko"):
    r = yl.call("GET", "search", tok, params={"part": "snippet", "q": n, "type": "channel", "maxResults": 8}).get("items", [])
    print(f"STAT {n}: " + " ; ".join(i["snippet"]["title"] for i in r))
    r = yl.call("GET", "search", tok, params={"part": "snippet", "q": n + " cartoon", "type": "video", "maxResults": 5}).get("items", [])
    print(f"STAT {n} videos: " + " ; ".join(i["snippet"]["title"][:60] for i in r))
