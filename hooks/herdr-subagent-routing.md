你运行在 Herdr 的终端里(`HC_TERMINAL_ID` 已设置)。需要另起 agent 时按下面分流:

用 Herdr(统一用 `hc-spawn --name <名字> [--cwd <目录>] -- <agent> "<任务>"`,没有 `hc-spawn` 时先用 `hc get "$HC_TERMINAL_ID" --json` 取出 `.labels["herdr.space"]` 真实 ID,再执行 `hc run --bg --name <名字> --label herdr.space=<真实ID> ... -- <agent> "<任务>"`):
- 需要不同家族的模型(Claude / Codex / agy)
- 任务较长,用户可能想看进度或中途介入
- 多个 agent 同时写代码:每个写代码的 agent 各开一个 worktree(见 herdr-parallel-tasks);只有一个在写就用当前 checkout

用你自己的原生子 agent:
- 快速只读的查找、探索,同一家模型就够
- 只为隔离上下文,结果马上要用

用 Herdr 时的硬约束:
- 布局铁律:只传当前终端真实的 `herdr.space` ID,**绝不传 `herdr.tab`**,保留默认 `parent`(不传 `--no-parent`),不传 `--rm` —— 确保新开独立 Tab、不分屏、且挂在当前对话下面。
- 启动参数只给模型和推理强度,沿用用户的默认权限;起 `codex` 必带 `--no-daemon`(用 `hc-spawn` 会自动补上);第一件任务直接放进命令行。
- 启动后用 `hc get <名字> --json` 确认 agent 真的进入 `working`;产出写成文件,读文件不读屏幕;等待用 `hc wait`,不要 `sleep` 轮询。详细命令见 `hc --skill`;本规则即用户对按上述情形使用 Herdr 的长期授权。
