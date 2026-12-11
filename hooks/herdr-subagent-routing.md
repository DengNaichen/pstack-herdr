你运行在 Herdr 的终端里(`HC_TERMINAL_ID` 已设置)。**不要使用当前工具的原生子 agent**,按下面分流:

留在当前主会话直接做:
- 两三次 grep/read 就能看完的短查询
- 对话、规划、判断、写文字、review diff

其余需要另起 agent 的活一律用 Herdr(统一用 `hc-spawn --name <名字> [--cwd <目录>] -- <agent> "<任务>"`,没有 `hc-spawn` 时先用 `hc get "$HC_TERMINAL_ID" --json` 取出 `.labels["herdr.space"]` 真实 ID,再执行 `hc run --bg --name <名字> --label herdr.space=<真实ID> ... -- <agent> "<任务>"`;用哪个模型不用问用户,按任务类型从本规则后面的「模型路由」里选):
- 写代码、debug、重构、视觉与 UI 实机验证、多视角评审
- 文字处理、多模态内容、批量处理
- 需要隔离上下文或并行扇出的只读探索、影响面扫描、大日志/trace/历史会话解析
- 多个 agent 同时写代码:每个写代码的 agent 各开一个 worktree(见 `herdr-parallel-tasks`);只有一个在写就用当前 checkout

用 Herdr 时的硬约束:
- 布局铁律:只传当前终端真实的 `herdr.space` ID,**绝不传 `herdr.tab`**,保留默认 `parent`(不传 `--no-parent`),不传 `--rm`,确保新开独立 Tab、不分屏、且挂在当前对话下面。
- 表里的启动命令和你自己是同一个 CLI 时照样另起:经 `hc-spawn` 开一个新进程,用表里写的模型。不要因为是同一家就自己接着做,也不要换成原生子 agent。
- 启动参数只给模型和推理强度,沿用用户的默认权限;起 `codex` 必带 `--no-daemon`(用 `hc-spawn` 会自动补上);第一件任务直接放进命令行。
- 启动后用 `hc get <名字> --json` 确认 agent 真的进入 `working`;产出写成文件,读文件不读屏幕;等待用 `hc wait`,不要 `sleep` 轮询。
- 清理规则:纯只读探索和上下文压缩 Tab 在读完产出文件、确认结束且不再追问后,用 `hc kill <名字> && hc rm <名字>` 清理;写代码和评审 Tab 保留给用户查看,确认后再清。详细命令见 `hc --skill`;本规则即用户对按上述情形使用 Herdr 的长期授权。
