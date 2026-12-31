"""Prints small frame sheets of the planned videos as text. Changes nothing."""
import base64, subprocess, sys, requests
from buffer_post import ask, youtube_channel
org, ch = youtube_channel(sys.argv[1])
data = ask("query($i: PostsInput!) { posts(first: 50, input: $i) { edges { node { id assets { source } } } } }",
           i={"organizationId": org, "filter": {"channelIds": [ch["id"]], "status": ["scheduled"]}})
for e in data["posts"]["edges"]:
    n = e["node"]; open("v.mp4", "wb").write(requests.get(n["assets"][0]["source"], timeout=300).content)
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "v.mp4"], capture_output=True, text=True).stdout)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "v.mp4", "-vf", f"fps=10/{d},scale=160:-2,tile=10x1", "-frames:v", "1", "-q:v", "6", "s.jpg"])
    b = base64.b64encode(open("s.jpg", "rb").read()).decode()
    for k in range(0, len(b), 4000):
        print("IMG", n["id"], b[k:k + 4000])
