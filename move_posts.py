"""Moves the planned posts to the times in plan.json. Edits only the time; creates and deletes nothing.
Every post must still be planned at its expected old (or already new) time, otherwise nothing is changed."""
import json, sys
from buffer_post import ask, youtube_channel
PLAN = json.load(open("plan.json"))
org, ch = youtube_channel(sys.argv[1])
FIELDS = ("id status dueAt text error { message } assets { id status } metadata { __typename ... on YoutubePostMetadata "
          "{ title privacy madeForKids type notifySubscribers category { __typename } } }")


def planned():
    data = ask("query($i: PostsInput!) { posts(first: 60, input: $i) { edges { node { " + FIELDS + " } } } }",
               i={"organizationId": org, "filter": {"channelIds": [ch["id"]], "status": ["scheduled"]}})
    return {e["node"]["id"]: e["node"] for e in data["posts"]["edges"]}


same = lambda n: json.dumps({k: v for k, v in n.items() if k != "dueAt"}, sort_keys=True)
before = planned()
ids, slots = {p[0] for p in PLAN}, [p[2] for p in PLAN]
if set(before) != ids or len(ids) != len(PLAN) or len(set(slots)) != len(PLAN):
    raise SystemExit(f"PROBLEM: plan and Buffer differ; not in plan {set(before) - ids}, not in Buffer {ids - set(before)}; nothing changed")
for pid, old, new in PLAN:
    if before[pid]["dueAt"][:16] not in (old, new):
        raise SystemExit(f"PROBLEM: {pid} is at {before[pid]['dueAt']}, expected {old}; nothing changed")
moved = 0
for pid, old, new in PLAN:
    if before[pid]["dueAt"][:16] == new:
        continue
    r = ask("mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on PostActionSuccess { post { id dueAt } } "
            "... on MutationError { message } } }", i={"id": pid, "mode": "customScheduled", "dueAt": new + ":00Z"})["editPost"]
    if "post" in r:
        moved += 1
    else:
        print("PROBLEM", pid, r.get("message", r))
after = planned()
bad = 0
for pid, old, new in PLAN:
    n = after.get(pid)
    ok = bool(n) and n["dueAt"][:16] == new and same(n) == same(before[pid])
    bad += not ok
    print("AFTER", "OK " if ok else "BAD", new, "|", n and n["dueAt"], "|", n and n["metadata"]["title"])
print(f"RESULT moved {moved}, planned {len(after)}, wrong {bad}, extra {len(set(after) - ids)}")
