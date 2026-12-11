# pstack-herdr

[poteto/pstack](https://github.com/poteto/plugins/tree/main/pstack) 的个人改编版,适配在 Herdr 里跑多家模型(Claude / Codex / Antigravity)的环境。

原作 MIT 许可,见 [LICENSE](LICENSE)。

## 内容

| skill | 调用方式 | 相对上游的改动 |
| --- | --- | --- |
| `arena` | 自动可见,也可 `/pstack-herdr:arena` | 重写:只做方案;任一 agent 主持,多家模型经 `hc-spawn` / `hc run` 各自开独立 Tab 跑;匿名评审(`agy` 主持时明确落到 `codex` 评审);skill 里不再写模型名,参赛者和评审的模型来自 `models.json`,由 SessionStart hook 注入 |
| `architect` | `/pstack-herdr:architect` 手动 | 模型用 arena 的表 |
| `interrogate` | `/pstack-herdr:interrogate` 手动 | 重写:不再是几家模型拿同一份 prompt;改成 Codex 找问题、Gemini 筛掉过度防御的、Claude 看架构,经 Herdr 各开独立 Tab |
| `how` | 自动可见 | 简单问题主会话直答;复杂探索经 Herdr 起只读探索 Tab(不用原生子 agent),主会话综合;批评模式经 Herdr 起多家模型 |
| `why` | 自动可见 | 调查经 Herdr 起同 CLI 的只读探索 Tab(保住 MCP,不用原生子 agent),主会话综合;列出本会话的 MCP |
| `poteto-mode` | `/pstack-herdr:poteto-mode` 手动 | 译成中文;写代码、只读探索和 UI 验证按角色经 Herdr 派给对应模型(不用原生子 agent),主持人只做判断和 review,角色和模型查 SessionStart hook 注入的模型路由;去掉 `poteto-agent`、`setup-pstack` 和 Cursor 专用 skill(deslop、babysit、control-ui/cli、create-skill);`references/plan.md` 并进 `playbooks/multi-phase-plan.md` |
| `figure-it-out` | `/pstack-herdr:figure-it-out` 手动 | 原样 |
| `show-me-your-work` | `/pstack-herdr:show-me-your-work` 手动 | 交叉审查改用 Herdr 起别家模型;不读 Cursor 的 transcript 目录 |
| `tdd` | `/pstack-herdr:tdd` 手动 | 原样 |
| `unslop` | 自动可见 | 原样 |
| `herdr-parallel-tasks` | 自动可见 | 自己写的(非 pstack,原 herdr-ticket-flow);不绑 ticket/issue;多个 agent 同时写代码才开 worktree,经 `hc-spawn` 在独立新 Tab 启动 worker |
| `principle-*`(20 条) | 自动可见 | 去掉 `disable-model-invocation`,description 常驻作为原则索引 |

## 安装

本仓库是一个插件,Claude Code、Codex、Antigravity(agy)、Cursor 都能直接安装。插件包含全部 skill、`hc-spawn` 启动器和 SessionStart hook,skill 名字带插件前缀(如 `pstack-herdr:arena`),和上游 pstack 一样。

| 工具 | 安装 |
| --- | --- |
| Claude Code | `/plugin marketplace add DengNaichen/pstack-herdr`,再 `/plugin install pstack-herdr@pstack-herdr` |
| Codex | `codex plugin marketplace add DengNaichen/pstack-herdr`,再 `codex plugin add pstack-herdr@pstack-herdr`;首次启动需在 Codex 交互界面信任插件的 hook |
| agy | `agy plugin install https://github.com/DengNaichen/pstack-herdr` |
| Cursor | 本地:`git clone https://github.com/DengNaichen/pstack-herdr ~/.cursor/plugins/local/pstack-herdr`,然后重启或 **Developer: Reload Window**;团队:Dashboard → Plugins & MCPs → New marketplace → Import from a repository |

本地开发时把上面的 `DengNaichen/pstack-herdr` 换成克隆的路径;Claude Code 也可以 `claude --plugin-dir <clone>` 临时加载。

### 仓库里各家读哪些文件

| 文件 | Claude Code | Codex | agy | Cursor |
| --- | --- | --- | --- | --- |
| `.claude-plugin/plugin.json`、`.claude-plugin/marketplace.json` | ✔ | | | |
| `.codex-plugin/plugin.json`、`.agents/plugins/marketplace.json` | | ✔ | | |
| `.antigravity-plugin/plugin.json` | | | ✔ | |
| `.cursor-plugin/plugin.json`、`marketplace.json` | | | | ✔ |
| `skills/` | ✔ | ✔ | ✔ | ✔ |
| `models.json`(模型路由,hook 脚本读它) | ✔ | ✔ | ✔ | ✔ |
| `hooks/hooks.json`(`${CLAUDE_PLUGIN_ROOT}`,输出 Claude 格式) | ✔ | ✔ | | |
| `hooks.json`(仓库根,agy 格式,在插件目录里执行) | | | ✔ | |
| `hooks/cursor-hooks.json`(Cursor 格式,`sessionStart`,在插件目录里执行;由 `.cursor-plugin/plugin.json` 的 `hooks` 指定) | | | | ✔ |
| `bin/hc-spawn` 进 PATH | ✔ | 未发现支持 | 应该支持,未实测 | 文档未提,未实测 |

Codex、Cursor 里 `hc-spawn` 可能不在 PATH 上,skill 和分流规则会退回直接用 `hc run`;想在这两家里也用 `hc-spawn`,可以手动 `ln -s <clone>/bin/hc-spawn ~/.local/bin/hc-spawn`。

### 从软链接安装迁移

以前的安装方式是 `~/.agents/` 中心加软链接,并在各家全局配置里手动加 hook。装插件后要删掉这些,否则 skill 会出现两份,hook 也会注入两次:

- 删除 `~/.agents/skills/`、`~/.claude/skills/`、`~/.gemini/config/skills/` 里指向本仓库的链接,以及 `~/.agents/hooks`
- 删除三家全局配置里调用 `~/.agents/hooks/herdr-subagent-routing.sh` 的那条 hook:`~/.claude/settings.json`、`~/.codex/hooks.json`、`~/.gemini/config/hooks.json`

## 发布更新

改完 skill、hook 或 `bin/` 之后,要让已安装的各家拿到新内容,必须先改版本号:Claude Code 发现 manifest 里的 `version` 没变就跳过更新。

1. `scripts/bump-version`(不带参数升次版本号,也可以写 `scripts/bump-version 1.0.0`)。它把四个 `plugin.json` 改成同一个版本,版本不一致时报错。
2. 提交并 push。
3. 在本机更新:

| 工具 | 更新 |
| --- | --- |
| Claude Code | `claude plugin marketplace update pstack-herdr`,再 `claude plugin update pstack-herdr@pstack-herdr` |
| Codex | `codex plugin marketplace upgrade`,再 `codex plugin add pstack-herdr@pstack-herdr` |
| agy | `agy plugin install https://github.com/DengNaichen/pstack-herdr` |

更新后重启各家的会话才生效。hook 脚本有改动时,Codex 可能会再问一次是否信任。

## Hooks

`hooks/herdr-subagent-routing.sh` 是 SessionStart hook:在 Herdr 里(`HC_TERMINAL_ID` 已设置)把 [`herdr-subagent-routing.md`](hooks/herdr-subagent-routing.md) 的分流规则注入上下文,告诉 agent 哪些留主会话直接做、其余一律经 Herdr 起独立 Tab(不用原生子 agent)及只读 Tab 清理规则;不在 Herdr 里不注入。规则正文只改这一个 md。脚本接着把根目录 [`models.json`](models.json) 渲染成两张表接在规则后面:日常模型路由(常规实现默认 Grok、周额度余量低于 40% 时改派 Codex,debug/重构,视觉与 UI 验证,文字与批量处理,只读探索)和 arena 的参赛者与评审。所以不调用任何 skill、主控是哪一家,agent 都按它派活;换模型只改 `models.json`。脚本的参数 `claude|codex|agy|cursor` 只决定输出格式(Claude 和 Codex 相同;Cursor 是 `additional_context`)。
