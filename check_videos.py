"""Downloads the planned videos from Buffer and checks them. Changes nothing."""
import hashlib, json, os, re, subprocess, sys, requests
from pathlib import Path
from buffer_post import ask, youtube_channel
org, ch = youtube_channel(sys.argv[1])
data = ask("query($i: PostsInput!) { posts(first: 50, input: $i) { edges { node { id dueAt assets { __typename id status mimeType source } metadata "
           "{ __typename ... on YoutubePostMetadata { title privacy madeForKids type isAiGenerated } } } } } }",
           i={"organizationId": org, "filter": {"channelIds": [ch["id"]], "status": ["scheduled"]}})
out = Path("out"); out.mkdir(exist_ok=True)
run = lambda *a: subprocess.run(a, capture_output=True, text=True)
seen = {}
for n in sorted((e["node"] for e in data["posts"]["edges"]), key=lambda n: n["dueAt"]):
    a, m = n["assets"][0], n["metadata"]
    f = Path(n["id"] + ".mp4")
    r = requests.get(a["source"], timeout=300)
    if r.status_code != 200:
        print("VID", json.dumps({"id": n["id"], "title": m["title"], "problem": f"HTTP {r.status_code}"}, ensure_ascii=False)); continue
    f.write_bytes(r.content)
    p = json.loads(run("ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate", "-of", "json", str(f)).stdout)
    v = next(s for s in p["streams"] if s["codec_type"] == "video"); au = [s for s in p["streams"] if s["codec_type"] == "audio"]
    dur = float(p["format"]["duration"])
    e = run("ffmpeg", "-hide_banner", "-i", str(f), "-vf", "blackdetect=d=0.3:pic_th=0.98,freezedetect=n=-60dB:d=1.5", "-af", "loudnorm=print_format=json,silencedetect=n=-50dB:d=1.5", "-f", "null", "-").stderr
    sha = hashlib.sha256(r.content).hexdigest()
    print("VID", json.dumps({"id": n["id"], "due": n["dueAt"][:16], "title": m["title"], "asset": a["status"], "mb": round(len(r.content) / 1e6, 1), "sec": round(dur, 2),
          "wh": f"{v['width']}x{v['height']}", "fps": v["r_frame_rate"], "vc": v["codec_name"], "ac": au[0]["codec_name"] if au else None,
          "lufs": (re.findall(r'"input_i" : "([^"]+)"', e) or [None])[0], "tp": (re.findall(r'"input_tp" : "([^"]+)"', e) or [None])[0],
          "black": re.findall(r"black_start:\S+ black_end:\S+", e), "freeze": re.findall(r"freeze_start: \S+", e), "silence": re.findall(r"silence_start: \S+", e),
          "decode_err": len(re.findall(r"(?i)error while decoding|invalid data", e)), "same_as": seen.get(sha), "privacy": m["privacy"], "kids": m["madeForKids"], "type": m["type"], "ai": m["isAiGenerated"], "sha": sha[:12]}, ensure_ascii=False))
    seen[sha] = n["id"]
    run("ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", f"fps=10/{dur},scale=200:-2,tile=10x1", "-frames:v", "1", "-q:v", "4", str(out / (n["id"] + ".jpg")))
    run("ffmpeg", "-v", "error", "-y", "-t", "2.5", "-i", str(f), "-vf", "fps=2,scale=200:-2,tile=5x1", "-frames:v", "1", "-q:v", "4", str(out / (n["id"] + "-h.jpg")))
