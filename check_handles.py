"""Reads whether channel names are in use on YouTube. Changes nothing."""
import youtube_localize as yl
tok = yl.token()
for n in ("Curiko", "Curibo", "Wondiko", "Merako", "Wonderiko", "Curioko", "Tolbiko"):
    h = yl.call("GET", "channels", tok, params={"part": "snippet,statistics", "forHandle": "@" + n.lower()}).get("items", [])
    r = yl.call("GET", "search", tok, params={"part": "snippet", "q": n, "type": "channel", "maxResults": 6}).get("items", [])
    print(f"STAT {n}: handle " + (f"USED by {h[0]['snippet']['title']} ({h[0]['statistics'].get('subscriberCount')} subs, {h[0]['statistics'].get('videoCount')} videos)" if h else "free") + " | similar: " + " ; ".join(i["snippet"]["title"] for i in r))
