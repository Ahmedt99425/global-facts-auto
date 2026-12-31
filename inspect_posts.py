"""Reads what Buffer holds for the planned posts. Changes nothing."""
import json, sys
from buffer_post import ask, youtube_channel
for t in ("Asset", "VideoAsset", "YoutubePostMetadata", "Post"):
    d = ask('{ __type(name: "%s") { kind fields { name type { name kind ofType { name } } } possibleTypes { name } } }' % t)["__type"]
    print("TYPE", t, json.dumps(d and {"kind": d["kind"], "fields": [(f["name"], f["type"]["name"] or (f["type"]["ofType"] or {}).get("name")) for f in d["fields"] or []], "poss": [p["name"] for p in d["possibleTypes"] or []]}))
org, ch = youtube_channel(sys.argv[1])
data = ask("query($i: PostsInput!) { posts(first: 50, input: $i) { edges { node { id status dueAt text assets { __typename id } metadata "
           "{ __typename ... on YoutubePostMetadata { title privacy madeForKids } } } } } }",
           i={"organizationId": org, "filter": {"channelIds": [ch["id"]], "status": ["scheduled"]}})
for e in sorted((e["node"] for e in data["posts"]["edges"]), key=lambda n: n["dueAt"]):
    print("POST", json.dumps(e, ensure_ascii=False))
