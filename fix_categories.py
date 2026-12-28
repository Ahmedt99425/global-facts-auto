"""Sets the YouTube category of the Buffer posts listed in category_fixes.json once they are live.
Posts not yet sent are left for a later run; a video already in the wanted category is left as it is.
usage: python fix_categories.py test|write
"""
import json, re, sys
from pathlib import Path

import buffer_post as bp
import youtube_localize as yl


def main(write):
    fixes = json.loads(Path(__file__).with_name("category_fixes.json").read_text(encoding="utf-8"))
    wanted = fixes["posts"]
    org, ch = bp.youtube_channel(fixes["channel"])
    data = bp.ask("query($i: PostsInput!) { posts(first: 50, input: $i) { edges { node "
                  "{ id status dueAt externalLink error { message } } } } }",
                  i={"organizationId": org, "filter": {"channelIds": [ch["id"]]}})
    posts = {e["node"]["id"]: e["node"] for e in data["posts"]["edges"]}
    tok = None
    for pid, cat in wanted.items():
        n = posts.get(pid)
        if not n:
            print(f"MISSING {pid}: not among the channel's latest 50 Buffer posts")
            continue
        m = re.search(r"(?:shorts/|v=)([\w-]{6,20})", n.get("externalLink") or "")
        if n["status"] != "sent" or not m:
            err = (n.get("error") or {}).get("message")
            print(f"WAITING {pid} | {n['status']} | due {n['dueAt']}" + (f" | error: {err}" if err else ""))
            continue
        tok = tok or yl.token()
        print(f"POST {pid} | due {n['dueAt']} | video {m.group(1)}")
        yl.set_category(tok, m.group(1), cat, write)


if __name__ == "__main__":
    if sys.argv[1:] not in (["test"], ["write"]):
        raise SystemExit(__doc__)
    main(sys.argv[1] == "write")
