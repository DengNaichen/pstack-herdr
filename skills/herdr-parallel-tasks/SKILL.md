---
name: herdr-parallel-tasks
description: "在 Herdr 里把几件独立的事分派给 agent 并行完成:一件事一个 agent 从头做到尾;同时有不止一个 agent 写代码时,每个各开一个 worktree。用于用户要求「这几件事并行做」「派几个 agent 分别去做」。要求 HC_TERMINAL_ID 已设置;否则停下来说明。"
---

# Herdr 并行分派任务

## 前提

```bash
test -n "${HC_TERMINAL_ID:-}"
```

不满足就停下来,直接说「我不在 Herdr 的终端里,这套流程需要它」,不要用裸 git 命令硬凑。

## 什么时候开 worktree

**同一时间有不止一个 agent 会写代码,才给每个写代码的 agent 各开一个 worktree。** 只有一个在写,就用当前 checkout。

- 派出去一个 agent,主会话同时也在改代码 —— 两个在写,开。
- 派出去一个 agent,主会话只调度不写 —— 一个在写,不开;在当前 checkout 直接用 `hc-spawn` 起新 Tab 即可。
- 只读的调查、方案、评审 —— 不写代码,不开。

仓库自己的 `AGENTS.md` / git 流程另有规定时,以仓库为准。

## 单位是一件独立交付

一件事由**一个 agent 从头做完**。不要因为「可以并行」就把一件事拆给两个 agent —— 并行发生在**事与事之间**,不在一件事内部。

## 铁律:拓扑先建,agent 后起

agent 的 cwd 在进程启动那一刻钉死,之后**没有任何办法改**。所以:

- 永远不要「先起 agent,再让它进 worktree」;
- 永远不要让 agent 用 `git -C` 去别人的 checkout 里干活;
- 仓库有自己的 worktree 入口(例如 `AGENTS.md` 里的 `.agents/skills/git-workflow/scripts/new-worktree` 或 `scripts/new-worktree`)就优先用它;没有入口再用 `git worktree add`。

**需要 worktree 的一件事 = 两步:**

```bash
# 1a) 仓库有入口:用它建(保留路径约定、基线刷新和环境准备)
<repo-root>/scripts/new-worktree <branch>          # 以仓库文档为准;拿到新 checkout 路径

# 1b) 仓库没有入口:用 git worktree 建
git -C <repo-root> worktree add <新 checkout 路径> -b <branch>

# 2) 用 hc-spawn 在该 checkout 启动 worker(自动继承当前 herdr.space 开独立新 Tab,不分屏,挂在当前对话下)
hc-spawn --name <name> --cwd <新 checkout 路径> -- <agent> <模型参数...> "<任务描述 + 验收条件>"
```

没有安装 `hc-spawn` 时,等价展开为:

```bash
SPACE="$(hc get "$HC_TERMINAL_ID" --json | python3 -c 'import json,sys; print((json.load(sys.stdin).get("labels") or {}).get("herdr.space",""))')"
hc run --bg --name <name> --cwd <新 checkout 路径> --label "herdr.space=$SPACE" -- <agent> <模型参数...> "<任务描述 + 验收条件>"
```

不需要 worktree 时,跳过第 1 步,直接 `--cwd <repo-root>` 启动。

启动后用 `hc get <name> --json` 确认状态进入 `working`(若 `first_message.sent` 为 `false`,先 `hc read --lines 40 <name>` 看是否卡在启动提示)。

## 命名:一个名字贯穿各个表面

每件事取一个短名,例如 `pre-commit`、`fix-login`:

| 表面 | 值 |
| --- | --- |
| 终端名 (`--name`) | `pre-commit` |
| branch | 按仓库的命名约定,例如 `chore/pre-commit`;仓库没约定就用短名 |

任务来自 issue / ticket 时,按仓库约定把编号带进分支名即可,流程不变。`--name` 必须匹配 `1–32` 个 `[a-z0-9_-]` 字符且在存活终端内唯一,侧边栏和 `hc ls` 一眼就能对上。

## 硬性要求

- **只传真实的 `herdr.space` ID,绝不传 `herdr.tab`,保留默认 `parent`,不传 `--rm`** —— 确保每个 worker 都是侧边栏里独立的新 Tab、不分屏、且挂在当前对话下面。
- **起 `codex` 必带 `--no-daemon`**(`hc-spawn` 会自动补上),否则 Codex 的命令会逃逸到 `hc` 之外。
- **启动参数只给模型和推理强度**,沿用用户默认权限,不传权限/沙盒收紧参数。
- **开了 worktree 的,所有改动只发生在它自己的 worktree 里。** 不要在主 checkout 或别人的 worktree 里动手。
- **信息不全就停下来问**:任务说不清、repo root 不确定、用哪个 agent 不知道。

## 等待与读 worker 状态

- 状态汇总:`hc ls --json` 或 `hc get <name> --json`。
- 等待完成:用 `hc wait --children any` / `hc wait --children all` / `hc wait <name>`,**不要 `sleep` 轮询**。
- 需要看屏幕时用 `hc read --lines 40 <name>`(只看可见屏幕用 `hc read --lines 0 <name>`)。
- `blocked`:用 `hc read --lines 40 <name>` 看是什么,**不替用户点批准**,转述给用户决定。
- **不要把状态当完成信号。** Antigravity 等回到提示符就可能显示 `idle`,必须同时核对报告文件已落盘。

## 回报:让 worker 写文件,别抓屏幕

每个 worker 结束时写 `<它的 checkout>/.herdr-report.md`:做了什么、改了哪些文件、怎么验证、还剩什么。

主 agent 汇总这些文件回报给用户 —— 不要去翻 N 个终端的屏幕。

## 收尾

- 确认产物接受后,清理你起过的 worker 终端:`hc kill <name> && hc rm <name>`(只清理自己起的,别碰用户的其他终端)。
- **不要自己删 worktree。** PR 合并后由用户发起,或经用户明确确认再按仓库流程回收(例如 `finish-branch` 或 `git worktree remove`)。

## 边界

Herdr(`hc`)只负责**终端进程与侧边栏归属**;分支、worktree、commit、PR、合并后删分支,都是 git 的事。

## 主会话的位置

并行派活时,主会话是调度台:建拓扑、派工、汇总。它自己也要写代码时,就算一个写代码的 agent,按上面「什么时候开 worktree」的规则计数。

## 反模式速查

| 反模式 | 为什么错 |
| --- | --- |
| 裸跑 `hc run --bg` 不传 `herdr.space` | Herdr 默认继承父终端的 Tab,直接把当前画面分屏 |
| 传了 `herdr.tab` | 强制分屏进当前 Tab,破坏独立 Tab 布局 |
| 起 `codex` 漏掉 `--no-daemon` | Codex 命令逃逸到 `hc` 之外,状态和父子关系失效 |
| 先起 agent 再让它 `cd` 进 worktree | cwd 钉死在启动时刻,无法事后切换 |
| 只有一个 agent 在写也开 worktree | 多一层拓扑,没换来任何隔离 |
| 多个 agent 同时写同一个 checkout | 互相覆盖,测试结果不可信,diff 分不清是谁的 |
| 主会话里用内部 subagent 干要并行写代码的活 | 侧边栏不可见、无法随时接管或看 `blocked` |
| 一件事拆给两个 agent | 并行粒度错了,合并成本远大于收益 |
