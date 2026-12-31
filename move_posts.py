"""Moves the listed planned posts to new times. Edits only the time; creates and deletes nothing.
All posts must still be planned at the expected old time, otherwise nothing is changed."""
import sys
from buffer_post import ask, youtube_channel

DAY = "2027-01-%02dT16:30:00Z"
MOVES = [  # post id, planned now, new time
    ("6b33ec18929979eff758fae7", DAY % 25, "2026-12-31T20:00:00Z"),
    ("6b33ebbf2a68e87cc66e2017", DAY % 24, DAY % 2),
    ("6b33ecd18c7ad6599fdbef61", DAY % 27, DAY % 4),
    ("6b33ed25929979eff7597523", DAY % 28, DAY % 8),
    ("6b2e49ad1444d0e1aa404726", DAY % 2, DAY % 24),
    ("6b2f667e2b0a87107424f021", DAY % 4, DAY % 25),
    ("6b33e58c816c717eb73302a6", DAY % 8, DAY % 27),
]
org, ch = youtube_channel(sys.argv[1])


def planned():
    data = ask("query($i: PostsInput!) { posts(first: 50, input: $i) { edges { node { id status dueAt assets { id } metadata "
               "{ __typename ... on YoutubePostMetadata { title privacy } } } } } }",
               i={"organizationId": org, "filter": {"channelIds": [ch["id"]], "status": ["scheduled"]}})
    return {e["node"]["id"]: e["node"] for e in data["posts"]["edges"]}


now = planned()
for pid, old, new in MOVES:
    n = now.get(pid)
    if not n or n["dueAt"][:16] != old[:16]:
        raise SystemExit(f"PROBLEM: {pid} is not planned at {old} ({n and n['dueAt']}); nothing changed")
for pid, old, new in MOVES:
    r = ask("mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on PostActionSuccess { post { id dueAt } } "
            "... on MutationError { message } } }", i={"id": pid, "mode": "customScheduled", "dueAt": new})["editPost"]
    print("MOVED" if "post" in r else "PROBLEM", pid, old, "->", new, "" if "post" in r else r.get("message", r))
for n in sorted(planned().values(), key=lambda n: n["dueAt"]):
    m = n["metadata"] or {}
    print(f"AFTER {n['dueAt'][:16]} | {n['id']} | {m.get('title')} | {m.get('privacy')} | {len(n['assets'] or [])} video")
