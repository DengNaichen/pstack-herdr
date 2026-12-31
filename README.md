# pstack-herdr

[poteto/pstack](https://github.com/poteto/plugins/tree/main/pstack) 的个人改编版,以 Antigravity(`agy`)为主控,在 Herdr 里把活派给多家模型。只服务 `agy` 做主控的场景。

原作 MIT 许可,见 [LICENSE](LICENSE)。

## 内容

| skill | 调用方式 | 相对上游的改动 |
| --- | --- | --- |
| `arena` | 自动可见,也可 `/pstack-herdr:arena` | 重写:只做方案;`agy` 主持,多家模型经 `hc-spawn` 各自开独立 Tab 跑;参赛者按角色查表,匿名评审可与主持人同模型,使用独立新会话且与参赛者模型不同;skill 里不再写模型名,参赛者和评审的模型来自 `models.json`,由 SessionStart hook 注入 |
| `architect` | `/pstack-herdr:architect` 手动 | 模型用 arena 的表,派发时保留设计检查项并去掉独立原则引用 |
| `how` | 自动可见 | 简单问题主会话直答;复杂探索经 Herdr 起只读探索 Tab(不用原生子 agent),主会话综合;批评模式经 Herdr 起多家模型 |
| `why` | 自动可见 | 调查经 Herdr 起只读探索 Tab(同是 `agy`,保住 MCP;不用原生子 agent),主会话综合;列出本会话的 MCP |
| `poteto-mode` | `/pstack-herdr:poteto-mode` 手动 | 译成中文;按需读取 16 个 playbook,将适用的工程要求直接写入步骤和派发任务,不安装独立原则 skill;手动开启当前会话的主动编排,保留小任务自理开关;界面验证复用浏览器操作专职角色;交卷与开 PR 关口内嵌高风险自动对抗审修与独立用户视角去噪验收(`ui-denoise-blacklist.md`,探索期跳过);盲评从 arena 表预留评审家族,候选者只用表内其他家族;经 Herdr 优先跨角色续派,协作任务附 `hc-board` 约定且独立评审不接板,调整方向时更新原实现者的检查点,新开和续派前按日常路由核对模型与推理档位,接手、PR 默认盯到底自动合并收尾、部署验收和界面预览遵循主控交付规则;去掉 `interrogate`、`poteto-agent`、`setup-pstack` 和 Cursor 专用 skill(deslop、babysit、control-ui/cli、create-skill);`references/plan.md` 并进 `playbooks/multi-phase-plan.md` |
| `figure-it-out` | `/pstack-herdr:figure-it-out` 手动 | 直接按阶段规划和验证,移除对独立原则 skill 的依赖,设计评审沿用 arena 的独立评审角色 |
| `show-me-your-work` | `/pstack-herdr:show-me-your-work` 手动 | 直接要求提供可复跑的验证证据,移除独立原则引用;交叉审查经 Herdr 优先起 arena 评审,与实现者同家族时改选其他家族的参赛者;不读 Cursor 的 transcript 目录 |
| `tdd` | `/pstack-herdr:tdd` 手动 | 原样 |
| `unslop` | 自动可见 | 原样 |
| `herdr-parallel-tasks` | 自动可见 | 自己写的(非 pstack,原 herdr-ticket-flow);不绑 ticket/issue;续派沿用已有 worker 和 checkout,多人同时写时各自独占 worktree,同组 worker 可用 `hc-board` 互通发现,报告放在 checkout 外,回收按主控交付规则 |

## 安装

```bash
agy plugin install https://github.com/DengNaichen/pstack-herdr
```

本地开发时把地址换成克隆的路径。插件包含全部 skill、`hc-board` 协作工具、`hc-spawn` 和 `hc-cleanup` 辅助脚本、SessionStart hook 和 `models.json`,skill 名字带插件前缀(如 `pstack-herdr:arena`)。

`agy` 读这些文件:`.antigravity-plugin/plugin.json`、根目录的 `hooks.json`、`skills/`、`hooks/`、`bin/`、`models.json`。

## 共享消息板

`bin/hc-board` 用本机 Herdr Core 的共享文档传递消息。需要 Python 3 和支持 `hc connect`、`doc.get`、`doc.set` 的 Herdr Core。SessionStart 会把工具绝对路径交给主控。板号按任务分配,成员通过 `hc-spawn --label pstack.board=<板号>` 加入,原有 worker 可在续派时换板。

下面用 `hc-board` 代指该路径,`$board` 代表主控传给每个成员的实际板号。各 Tab 无需共享环境变量。

```bash
# 主控在派发前建板
board=$(hc-board new api web)

# api 广播,再向 web 提一个紧急问题
hc-board post "$board" "已确认末页的游标为 null"
hc-board post "$board" --to web "列表页是否还依赖旧字段？" --notify

# web 查看消息,回复第 2 帖
hc-board read "$board"
hc-board reply "$board" 2 "已改用新字段,正在补回归测试"

# api 读取第 2 帖之后的新消息
hc-board read "$board" --after 2

# 主控逐份验收报告后读板,确认无需续派再关板
hc-board read "$board"
hc-board close "$board"
```

每帖限 400 字。点名帖和回复在工具中仅对收发双方和主控可见。标签用于防止串组,同一 Core 的文档不提供保密隔离。`--notify` 只给仍在工作的同组收件人提交一条短提醒,可能延迟,不代表已读。提醒失败时帖子仍在。关板删除本板消息并清理成员标签,保留每人的交付文件。独立评审沿用原有流程。

## 更新

改完提交并 push,然后重装,重启 `agy` 会话生效:

```bash
agy plugin install https://github.com/DengNaichen/pstack-herdr
```

## Hooks

`hooks/herdr-subagent-routing.sh` 是 SessionStart hook。在 Herdr 里(`HC_TERMINAL_ID` 已设置)且当前 `agy` 是主控时,它注入两样东西:

- [`herdr-subagent-routing.md`](hooks/herdr-subagent-routing.md) 的主控规则:终端回复风格、哪些留主会话直接做,派活时如何优先复用已有上下文、何时新开独立 Tab、一手事实核对与可达环境直接执行、接手核对、开 PR 默认盯 CI 直到自动合并与收尾、部署验收和界面预览。
- 根目录 [`models.json`](models.json) 渲染成的两张表:日常模型路由(前端实现、后端与其他常规实现、疑难排查与重构,浏览器操作与 UI 实机验证,文字与批量处理,只读探索)和 arena 的参赛者与评审。

默认由主控实现和验证。短查询自己做,两种模式下都可以主动派多个只读 worker 并行查证或整理长日志。默认模式下探索结束后由主控接手实现。

输入 `/pstack-herdr:poteto-mode` 或「开启 poteto mode」后,主控在当前会话主动安排 worker。说「退出 poteto mode」或新开会话即可恢复默认。

「这次你自己做」连只读探索也不派,「这次你自己安排人做」临时开启主动编排。两者只影响当前任务。指定派发某项工作或手动调用多 agent skill 也只对该请求生效。

`models.json` 的 `daily.selfHandleSmallTasks` 只影响主动编排。默认为 `true`,主控直接完成可快速验证的局部小改。设为 `false` 时这些小改也按角色派发。换模型只改 `models.json`。修改后按「更新」重装并重启会话。

不注入的情况:不在 Herdr 里;或者这个 `agy` 是别的终端经 `hc-spawn` 起的 worker(Herdr 里它有 parent),worker 不该再把自己当主控去派活。`hc-spawn` 不在 PATH 上时,hook 会把它的绝对路径一并告诉 `agy`。
