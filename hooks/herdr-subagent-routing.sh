#!/bin/sh
# SessionStart hook: inside Herdr, inject the subagent routing rule, followed by
# the daily model routing table cut from skills/arena/SKILL.md (routing markers).
# Usage: herdr-subagent-routing.sh claude|codex|agy|cursor
# Outside Herdr it injects nothing.
set -u

format="${1:-claude}"
cat >/dev/null 2>&1 || true   # drain the hook payload on stdin

empty() { [ "$format" = agy ] && printf '{}\n'; exit 0; }

[ -n "${HC_TERMINAL_ID:-}" ] || empty
command -v python3 >/dev/null 2>&1 || empty

script_dir=$(cd "$(dirname "$0")" && pwd -P)
rule="$script_dir/herdr-subagent-routing.md"
[ -f "$rule" ] || empty

exec python3 - "$format" "$rule" "$script_dir/../skills/arena/SKILL.md" <<'PY'
import json, re, sys
fmt, path, arena = sys.argv[1:4]
text = open(path, encoding="utf-8").read().strip()
try:
    table = re.search(r"<!-- routing:start -->(.*?)<!-- routing:end -->",
                      open(arena, encoding="utf-8").read(), re.S)
except OSError:
    table = None
if table:
    text += "\n\n模型路由(摘自 `arena` skill 的模型表):\n\n" + table.group(1).strip()
if fmt == "agy":
    out = {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
elif fmt == "cursor":
    out = {"additional_context": text}
else:  # claude, codex
    out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}
print(json.dumps(out, ensure_ascii=False))
PY
