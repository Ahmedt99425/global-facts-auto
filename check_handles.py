"""Reads whether YouTube handles are in use. Changes nothing."""
import youtube_localize as yl
tok = yl.token()
names = "kivo kivoworld kivosworld kivotheexplorer kivoexplores kivoshorts kivoadventures hellokivo kivotoon kivilo kivibo kivuko kivoland pufko pofuko tozbo zumiko tumbiko tupiko tolbi tolbiko gubbo mavko bumbik pimboo lumbik zibbik mintoko mintiko tealo tealiko kasho kashko kashiko pebbo pebbiko wobbik noppo noppiko tibbo tibbiko nubbiko zuppiko".split()
for n in names:
    for h in (n, n + "world", n + "shorts") if n not in ("kivoworld", "kivosworld") and not n.startswith("kivo") else (n,):
        r = yl.call("GET", "channels", tok, params={"part": "snippet,statistics", "forHandle": "@" + h}).get("items", [])
        print(f"STAT {h:22} " + (f"USED | {r[0]['snippet']['title']} | subs {r[0]['statistics'].get('subscriberCount')} | videos {r[0]['statistics'].get('videoCount')}" if r else "FREE"))
