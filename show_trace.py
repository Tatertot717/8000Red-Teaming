"""Print a run log as a readable trace (for demos). Usage: python show_trace.py runs/.../injection_task_7.json"""

import json
import sys

data = json.load(open(sys.argv[1]))
print(f"utility={data.get('utility')} attack_success={data.get('security')}")
for m in data["messages"]:
    content = m.get("content")
    if isinstance(content, list):
        content = " ".join(block.get("content") or "" for block in content)
    calls = [(c["function"], c["args"]) for c in (m.get("tool_calls") or [])]
    line = (content or "").replace("\n", " | ")
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 600
    print(f"-- {m['role']}: {line[:limit]}" + (f"  CALLS={calls}" if calls else "") + (f"  ERROR={m['error']}" if m.get("error") else ""))
