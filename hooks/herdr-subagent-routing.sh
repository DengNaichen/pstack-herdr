#!/bin/sh
# SessionStart hook: inside Herdr, inject the subagent routing rule, followed by
# the model routing tables rendered from models.json at the plugin root.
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

exec python3 - "$format" "$rule" "$script_dir/../models.json" <<'PY'
import json, sys
fmt, path, models_path = sys.argv[1:4]
text = open(path, encoding="utf-8").read().strip()

# Tell the host which CLI it is, so it recognises its own launch commands in
# the table. Claude and Codex share one hooks file, so they get no line.
host = {"agy": "agy", "cursor": "grok"}.get(fmt)
if host:
    text += (f"\n\n当前会话的 CLI 是 `{host}`。表里以 `{host}` 开头的启动命令,"
             f"是让你经 `hc-spawn` 另起一个新的 `{host}` 进程,不是你自己接着做。")

def table(group):
    lines = [group["intro"], "", "| 角色 | 启动命令 | 干什么 |", "| --- | --- | --- |"]
    for r in group["roles"]:
        launch = r["launch"]
        if launch.split(" ", 1)[0].isascii():   # a command, not a description
            launch = f"`{launch}`"
        lines.append(f"| {r['role']} | {launch} | {r['use']} |")
    if group["rules"]:
        lines += ["", "补充规则:", ""] + [f"- {rule}" for rule in group["rules"]]
    return "\n".join(lines)

try:
    models = json.load(open(models_path, encoding="utf-8"))
    text += "\n\n## 模型路由\n\n" + table(models["daily"])
    text += "\n\n## arena 的参赛者与评审\n\n" + table(models["arena"])
except (OSError, ValueError, KeyError) as err:
    text += f"\n\n模型路由没读到({models_path}: {err})。派活前告诉用户,不要自己猜模型。"
if fmt == "agy":
    out = {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
elif fmt == "cursor":
    out = {"additional_context": text}
else:  # claude, codex
    out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}
print(json.dumps(out, ensure_ascii=False))
PY
