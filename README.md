# pstack-herdr

[poteto/pstack](https://github.com/poteto/plugins/tree/main/pstack) 的个人改编版,以 Antigravity(`agy`)为主控,在 Herdr 里把活派给多家模型。只服务 `agy` 做主控的场景。

原作 MIT 许可,见 [LICENSE](LICENSE)。

## 内容

| skill | 调用方式 | 相对上游的改动 |
| --- | --- | --- |
| `arena` | 自动可见,也可 `/pstack-herdr:arena` | 重写:只做方案;`agy` 主持,多家模型经 `hc-spawn` 各自开独立 Tab 跑;参赛者按角色查表,匿名评审与主持人不同家族;skill 里不再写模型名,参赛者和评审的模型来自 `models.json`,由 SessionStart hook 注入 |
| `architect` | `/pstack-herdr:architect` 手动 | 模型用 arena 的表 |
| `interrogate` | `/pstack-herdr:interrogate` 手动 | 重写:不再是几家模型拿同一份 prompt;改成 按参赛角色分工找问题、筛掉过度防御的建议、评审架构,经 Herdr 各开独立 Tab |
| `how` | 自动可见 | 简单问题主会话直答;复杂探索经 Herdr 起只读探索 Tab(不用原生子 agent),主会话综合;批评模式经 Herdr 起多家模型 |
| `why` | 自动可见 | 调查经 Herdr 起只读探索 Tab(同是 `agy`,保住 MCP;不用原生子 agent),主会话综合;列出本会话的 MCP |
| `poteto-mode` | `/pstack-herdr:poteto-mode` 手动 | 译成中文;主控按小任务开关直接修改和验证;界面验证复用浏览器操作专职角色;盲评从 arena 表预留评审家族,候选者只用表内其他家族;经 Herdr 优先跨角色续派,调整方向时更新原实现者的检查点,只在新开 worker 时查模型路由;去掉 `poteto-agent`、`setup-pstack` 和 Cursor 专用 skill(deslop、babysit、control-ui/cli、create-skill);`references/plan.md` 并进 `playbooks/multi-phase-plan.md` |
| `figure-it-out` | `/pstack-herdr:figure-it-out` 手动 | 原样 |
| `show-me-your-work` | `/pstack-herdr:show-me-your-work` 手动 | 交叉审查经 Herdr 优先起 arena 评审,与实现者同家族时改选其他家族的参赛者;不读 Cursor 的 transcript 目录 |
| `tdd` | `/pstack-herdr:tdd` 手动 | 原样 |
| `unslop` | 自动可见 | 原样 |
| `herdr-parallel-tasks` | 自动可见 | 自己写的(非 pstack,原 herdr-ticket-flow);不绑 ticket/issue;续派沿用已有 worker 和 checkout,多人同时写时各自独占 worktree,逐轮核对报告 |
| `principle-*`(20 条) | 自动可见 | 去掉 `disable-model-invocation`,description 常驻作为原则索引 |

## 安装

```bash
agy plugin install https://github.com/DengNaichen/pstack-herdr
```

本地开发时把地址换成克隆的路径。插件包含全部 skill、`hc-spawn` 启动器、SessionStart hook 和 `models.json`,skill 名字带插件前缀(如 `pstack-herdr:arena`)。

`agy` 读这些文件:`.antigravity-plugin/plugin.json`、根目录的 `hooks.json`、`skills/`、`hooks/`、`bin/`、`models.json`。

## 更新

改完提交并 push,然后重装,重启 `agy` 会话生效:

```bash
agy plugin install https://github.com/DengNaichen/pstack-herdr
```

## Hooks

`hooks/herdr-subagent-routing.sh` 是 SessionStart hook。在 Herdr 里(`HC_TERMINAL_ID` 已设置)且当前 `agy` 是主控时,它注入两样东西:

- [`herdr-subagent-routing.md`](hooks/herdr-subagent-routing.md) 的主控规则:终端回复风格、哪些留主会话直接做,派活时如何优先复用已有上下文、何时新开独立 Tab、如何交接与清理。
- 根目录 [`models.json`](models.json) 渲染成的两张表:日常模型路由(常规实现默认 Grok、周额度余量低于 40% 时改派 GPT,debug/重构,浏览器操作与 UI 实机验证,文字与批量处理,只读探索)和 arena 的参赛者与评审。

`models.json` 的 `daily.selfHandleSmallTasks` 默认为 `true`,主控在决定是否续派前直接完成可快速验证的局部小改。设为 `false` 恢复按角色派发。修改后按「更新」重装并重启会话。

所以不调用任何 skill,`agy` 也按任务类型自己选模型;换模型只改 `models.json`。

不注入的情况:不在 Herdr 里;或者这个 `agy` 是别的终端经 `hc-spawn` 起的 worker(Herdr 里它有 parent),worker 不该再把自己当主控去派活。`hc-spawn` 不在 PATH 上时,hook 会把它的绝对路径一并告诉 `agy`。
