#!/bin/sh
# SessionStart hook for Antigravity (agy): inside Herdr, inject the subagent
# routing rule, followed by the model routing tables rendered from models.json
# at the plugin root. It injects nothing outside Herdr, and nothing into an agy
# that another terminal launched: that one is a worker, not the host.
set -u

cat >/dev/null 2>&1 || true   # drain the hook payload on stdin

empty() { printf '{}\n'; exit 0; }

[ -n "${HC_TERMINAL_ID:-}" ] || empty
command -v python3 >/dev/null 2>&1 || empty

root=$(cd "$(dirname "$0")/.." && pwd -P)
[ -f "$root/hooks/herdr-subagent-routing.md" ] || empty

exec python3 - "$root" <<'PY'
import json, os, shlex, shutil, subprocess, sys
root = sys.argv[1]

try:
    me = subprocess.run(["hc", "get", os.environ["HC_TERMINAL_ID"], "--json"],
                        capture_output=True, text=True, timeout=5)
    is_worker = bool(json.loads(me.stdout).get("parent"))
except (OSError, ValueError, subprocess.SubprocessError):
    is_worker = False   # can't tell: treat as the host
if is_worker:
    print("{}")
    sys.exit(0)

text = open(f"{root}/hooks/herdr-subagent-routing.md", encoding="utf-8").read().strip()

# A worker in another checkout may have a different PATH.
text = text.replace("{{hc_board}}", shlex.quote(f"{root}/bin/hc-board"))

if not shutil.which("hc-spawn"):
    text += f"\n\n`hc-spawn` 不在 PATH 上,用绝对路径 `{root}/bin/hc-spawn`。"
if not shutil.which("hc-cleanup"):
    text += f"\n\n`hc-cleanup` 不在 PATH 上,用绝对路径 `{root}/bin/hc-cleanup`。"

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

models_path = f"{root}/models.json"
try:
    models = json.load(open(models_path, encoding="utf-8"))
    text = text.replace("{{small_tasks}}", "开启" if models["daily"].get("selfHandleSmallTasks") is True else "关闭")
    text += "\n\n## 模型路由\n\n" + table(models["daily"])
    text += "\n\n## arena 的参赛者与评审\n\n" + table(models["arena"])
except (OSError, ValueError, KeyError) as err:
    text = text.replace("{{small_tasks}}", "关闭")
    text += f"\n\n模型路由没读到({models_path}: {err})。派活前告诉用户,不要自己猜模型。"

print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]}, ensure_ascii=False))
PY
