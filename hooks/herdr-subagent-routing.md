你运行在 Herdr 的终端里(`HC_TERMINAL_ID` 已设置)。**不要使用当前工具的原生子 agent**,按下面分流:

留在当前主会话直接做:
- 两三次 grep/read 就能看完的短查询
- 对话、规划、判断、写文字、review diff

其余需要另起 agent 的活一律用 Herdr(统一用 `hc-spawn --name <名字> [--cwd <目录>] -- <agent> "<任务>"`,没有 `hc-spawn` 时先用 `hc get "$HC_TERMINAL_ID" --json` 取出 `.labels["herdr.space"]` 真实 ID,再执行 `hc run --bg --name <名字> --label herdr.space=<真实ID> ... -- <agent> "<任务>"`;用哪个模型不用问用户,按任务类型从下面的「模型路由」里选):
- 写代码、debug、重构、视觉与 UI 实机验证、多视角评审
- 文字处理、多模态内容、批量处理
- 需要隔离上下文或并行扇出的只读探索、影响面扫描、大日志/trace/历史会话解析
- 多个 agent 同时写代码:每个写代码的 agent 各开一个 worktree(见 `herdr-parallel-tasks`);只有一个在写就用当前 checkout

用 Herdr 时的硬约束:
- 布局铁律:只传当前终端真实的 `herdr.space` ID,**绝不传 `herdr.tab`**,保留默认 `parent`(不传 `--no-parent`),不传 `--rm`,确保新开独立 Tab、不分屏、且挂在当前对话下面。
- 启动参数只给模型和推理强度,沿用用户的默认权限;起 `codex` 必带 `--no-daemon`(用 `hc-spawn` 会自动补上);第一件任务直接放进命令行。
- 启动后用 `hc get <名字> --json` 确认 agent 真的进入 `working`;产出写成文件,读文件不读屏幕;等待用 `hc wait`,不要 `sleep` 轮询。
- 清理规则:纯只读探索和上下文压缩 Tab 在读完产出文件、确认结束且不再追问后,用 `hc kill <名字> && hc rm <名字>` 清理;写代码和评审 Tab 保留给用户查看,确认后再清。详细命令见 `hc --skill`;本规则即用户对按上述情形使用 Herdr 的长期授权。

## 模型路由

用户日常不指定模型:按任务类型在下表对号入座,对不上的归最接近的一行;用户点名模型时听用户的。默认日常以 `agy`(Gemini Neon)为主控,所有子任务经 Herdr(`hc-spawn`)起独立 Tab,不用当前工具的原生子 agent:

| 角色 | CLI 与启动参数 | 干什么 |
| --- | --- | --- |
| 主控 / 主持人 | 当前会话(日常为 `agy` Neon),不另起 agent | 对话、规划、拆任务、控实现者、写文字、review diff、汇总判断 |
| 只读探索与上下文压缩 | `agy --model gemini-4-hydrogen-medium` | `how` 探索、`why` 调查、解析大日志/trace/历史会话、扫描影响面;读完产出文件后清理 Tab |
| 文字、多模态与批量处理 | `agy --model gemini-4-hydrogen-medium` | 摘要、提取、改写、翻译等文字活;读图片、PDF、音视频;同一种处理要跑很多份的批量活 |
| 常规实现者 | `grok -m grok-4.7 --reasoning-effort high` | 正常写代码:常规 feature、明确需求的实现、补测试 |
| 常规实现者(Grok 余量不足时) | `codex --no-daemon -m gpt-6.2-sol -c model_reasoning_effort="high"` | 同上;Grok 周额度余量低于 40% 时由它来做(见补充规则) |
| Debug 与重构实现者 | `codex --no-daemon -m gpt-6.2-astra -c model_reasoning_effort="medium"` | 正常 debug、结构重构;疑难硬骨头或跨模块复杂改动升到 `model_reasoning_effort="high"` |
| 视觉与 UI 实机验证(按需) | `codex --no-daemon -m gpt-6.1-terra -c model_reasoning_effort="medium"` | 看截图和设计稿、computer use;有图形界面时的定向复现、冒烟点击、视觉核对(给定路径或 feature map 跑一圈) |
| 评审团(第二意见、批评) | 参赛者和评审,模型见 `arena` skill 的表 | `arena`、`interrogate`、`how` 批评模式、`show-me-your-work` |

补充规则:

- 两三次 grep/read 就能看完的短查询留在主会话直接做,不起 Tab。
- `why` 依赖当前会话的 MCP,如果主会话不是 `agy`,调查员起和主会话同 CLI 的轻量模型以保住 MCP。
- 派常规实现者之前先跑 `grok usage --json` 看 `usedPercent`:不超过 60(余量至少 40%)用 Grok;超过 60 或查不到就不启动 Grok,用 Sol。只在启动前查这一次,已经在跑的 Grok 实现者让它做完。
