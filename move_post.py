"""Moves ONE planned post to another time. Edits only the time; creates and deletes nothing.
usage: python move_post.py CHANNEL OLD_TIME NEW_TIME   # times like 2026-12-25T16:00:00Z
"""
import sys
from buffer_post import ask, youtube_channel

FIELDS = "id status dueAt text assets { id } metadata { __typename ... on YoutubePostMetadata { title privacy madeForKids } }"


def planned(org, ch):
    data = ask("query($i: PostsInput!) { posts(first: 20, input: $i) { edges { node { " + FIELDS + " } } } }",
               i={"organizationId": org, "filter": {"channelIds": [ch["id"]], "status": ["scheduled"]}})
    return [e["node"] for e in data["posts"]["edges"]]


def show(word, n):
    m = n["metadata"] or {}
    print(f"{word}: {n['dueAt']} | {n['status']} | {m.get('title')} | {m.get('privacy')} | kids {m.get('madeForKids')} | "
          f"{len(n['text'] or '')} characters | {len(n['assets'] or [])} video")


channel, old, new = sys.argv[1:4]
org, ch = youtube_channel(channel)
posts = planned(org, ch)
for n in posts:
    show("BEFORE", n)
fits = [n for n in posts if n["dueAt"][:16] == old[:16]]
if len(fits) != 1:
    raise SystemExit(f"PROBLEM: {len(fits)} planned posts at {old}; nothing changed")
r = ask("mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on PostActionSuccess { post { id dueAt } } "
        "... on MutationError { message } } }", i={"id": fits[0]["id"], "mode": "customScheduled", "dueAt": new})["editPost"]
if "post" not in r:
    raise SystemExit(f"PROBLEM: Buffer did not move the post: {r.get('message', r)}")
for n in planned(org, ch):
    show("AFTER", n)
print("MOVED", ch["displayName"] or ch["name"], new)
