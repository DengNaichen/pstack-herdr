---
name: arena
description: "让不同家族的模型(Claude / OpenAI / Google)在 Herdr 里各自独立出一份方案,由当前会话主持:交叉评审、挑底稿、嫁接其他方案的长处,交给用户拍板。只用于方案类问题:架构、设计、技术选型。用于 /arena、'arena this'、'丢进 arena',以及其他 skill(如 architect)要求运行 arena 时。不写代码。要求 HC_TERMINAL_ID 已设置。"
---

# Arena(Herdr 跨家族方案版)

改编自 poteto/pstack 的 [`arena`](https://github.com/poteto/plugins/blob/main/pstack/skills/arena/SKILL.md)。

沿用原版的思想:同一个问题让多个模型**独立**作答,只给评审看的 rubric,换一家模型交叉评审,主持人逐份读完、按 rubric 挑底稿、亲手嫁接,记下放弃了什么。

和原版的不同:

- **只做方案,不写代码。** 适用于架构、设计、选型这类「定了就难改」的决定。方案定下来之后直接实现,不再横向比较实现。
- **不开 worktree。** 参赛者都在当前 checkout 里只读代码,只往 `/tmp/arena-<slug>/` 写自己的方案文件。
- **多家模型靠 Herdr。** 每个模型家族是一个独立的 CLI agent,不是当前工具的内部 subagent。
- **最后由用户拍板。** 主持人给出综合方案和推荐,不替用户做最终决定。

## 什么时候不该用

- 问题是机械性的,或者方案形状已经明确 —— 直接做。
- 已经定下来的设计 —— 再跑一轮是过度设计。
- 需要比较可运行的实现 —— 不在本 skill 范围内。

## 前提

```bash
test -n "${HC_TERMINAL_ID:-}"
```

不满足就停下,说「我不在 Herdr 的终端里,arena 需要它」。不要退化成当前工具的内部 subagent —— 那样只剩一家模型,arena 失去意义。

## 角色与模型

主持人就是**调用 arena 的当前会话**(Claude Code、Codex、agy 都可以),不参赛。三家参赛者照常全部派出,包括和主持人同家族的那一个。

| 角色 | CLI | 启动参数(`--` 之后,任务 prompt 放最后) |
| --- | --- | --- |
| 参赛者 `claude` | `claude` | `--effort high`(模型用 settings 默认,目前是 Fable 5.2) |
| 参赛者 `gpt` | `codex` | `--no-daemon -m gpt-6.2-astra -c model_reasoning_effort="high"` |
| 参赛者 `gemini` | `agy` | `--model gemini-4-carbon-medium` |
| 交叉评审 `judge` | `agy` | `--model gemini-4-neon-high` |

**启动参数只指定模型和推理强度(Codex 必带 `--no-daemon`),不传任何权限、沙盒、审批相关参数**(`--permission-mode`、`-s`、`-a`、`--mode` 等)。用户的各 CLI 默认已是最高权限;额外传参只会把它们收紧,导致参赛者卡在审批上找用户要权限。「只读」靠 prompt 约束,再由 Phase F 的 `git status` 基线对比兜底。

改模型只改这张表。规则:

- **评审必须和主持人不同家族。** 非 `agy` 主持时评审用 `agy` (`--model gemini-4-neon-high`);主持人是 `agy` 时评审改用 `codex` (`--no-daemon -m gpt-6.2-sol -c model_reasoning_effort="high"`),既和主持人不同家族,也不和参赛者 `gpt-6.2-astra` 重合。
- **评审不能和任何参赛者是同一个模型**,否则它在给自己打分。
- 评审是纯判断活,模型和推理强度往高开;参赛者可以按需降档。

### 日常与其他 skill 用的角色

poteto-mode 的 playbook 和其他 skill 按角色起 agent,模型也在这里定。SessionStart hook 把 `routing:start` 到 `routing:end` 之间的内容原样注入每个会话,所以改这里就是改日常路由。

<!-- routing:start -->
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
| 评审团(第二意见、批评) | 上面三位参赛者,外加评审 | `arena`、`interrogate`、`how` 批评模式、`show-me-your-work` |

补充规则:

- 两三次 grep/read 就能看完的短查询留在主会话直接做,不起 Tab。
- `why` 依赖当前会话的 MCP,如果主会话不是 `agy`,调查员起和主会话同 CLI 的轻量模型以保住 MCP。
- 派常规实现者之前先跑 `grok usage --json` 看 `usedPercent`:不超过 60(余量至少 40%)用 Grok;超过 60 或查不到就不启动 Grok,用 Sol。只在启动前查这一次,已经在跑的 Grok 实现者让它做完。
<!-- routing:end -->

## 开局

先开一个 todolist,一个阶段一项:

1. Frame
2. Fan out
3. Cross-judge
4. Pick
5. Graft
6. Check
7. Hand off

## Phase A:定题(Frame)

所有参赛者拿到同一份题目,题目就是契约。

1. **把问题写成一个决定。** 「X 该怎么设计」「A 和 B 选哪个」,附上已知约束(性能、平台、兼容性、团队习惯)和明确不考虑的范围。
2. **列出共享背景。** 参赛者应该读的文件、文档、spec 路径。
3. **定 rubric。** 先说清「好的方案长什么样」,再拆成 3–6 条可逐条打分的具体标准。具体:`冷启动时不阻塞主线程`;含糊:`性能好`。rubric 只给主持人和评审,**不给参赛者**。
4. **定 slug。** 短、小写,如 `asrcache`。agent 名为 `a-<slug>-<runner>`,须匹配 `[a-z][a-z0-9_-]{0,31}`。
5. **记录基线。** `git status --porcelain > /tmp/arena-<slug>/baseline.txt`,用于事后确认没人改过仓库。

写入:

```text
/tmp/arena-<slug>/
  brief.md        # 题目 + 约束 + 共享背景(参赛者看)
  rubric.md       # 只给评审和主持人
  baseline.txt
  proposals/      # 参赛者各写一份,带模型名
  mapping.txt     # 匿名标签 ↔ 参赛者,只有主持人看
  synthesis.md    # Phase G 的综合记录
/tmp/arena-<slug>-judge/   # 评审的工作目录,只放评审该看的东西
  brief.md  rubric.md  A.md  B.md  C.md  judge.md
```

题目含糊时先问用户,不要带着含糊开跑 —— 三份方案会各自往不同方向猜。

## Phase B:并行出题(Fan out)

三位参赛者各自在当前 Space 下新开独立 Tab(不分屏,挂在当前对话下):

```bash
# 用 hc-spawn 自动继承当前终端的 herdr.space(不传 herdr.tab,保留默认 parent,codex 自动补 --no-daemon)
hc-spawn --name a-<slug>-claude --cwd <repo-root> -- claude --effort high "<参赛者 prompt>"
hc-spawn --name a-<slug>-gpt    --cwd <repo-root> -- codex --no-daemon -m gpt-6.2-astra -c model_reasoning_effort="high" "<参赛者 prompt>"
hc-spawn --name a-<slug>-gemini --cwd <repo-root> -- agy --model gemini-4-carbon-medium "<参赛者 prompt>"

# 几秒后确认状态进入 working
hc get a-<slug>-claude --json
hc get a-<slug>-gpt --json
hc get a-<slug>-gemini --json
```

没有安装 `hc-spawn` 时,先查一次 `SPACE="$(hc get "$HC_TERMINAL_ID" --json | python3 -c 'import json,sys; print((json.load(sys.stdin).get("labels") or {}).get("herdr.space",""))')"`,再对每家运行 `hc run --bg --name a-<slug>-<runner> --cwd <repo-root> --label "herdr.space=$SPACE" -- <cli> <args...> "<参赛者 prompt>"`。

- **第一件任务直接放进命令行**,不要先空启动再 `hc send`(启动期可能丢消息)。
- **确认 prompt 真的被接住。** 启动后看 `hc get <name> --json` 里的 `status.state` 是否进入 `working`(如仍 `idle` 或 `first_message.sent` 为 `false`,用 `hc read --lines 0 <name>` 看屏幕;有启动弹窗就 `hc keys <name> esc` 关掉后再 `hc send <name> "<prompt>"`)。
- cwd 是仓库根目录,这样参赛者能读代码;写入只发生在 `/tmp/arena-<slug>/`。

参赛者 prompt(三人相同,只有文件名不同)。被其他 skill 调用、且调用方给了自己的参赛者 prompt 或方案模板(如 architect 的 `references/runner-prompt.md`)时,用调用方的,只保留下面的输出路径:

```text
请为这个设计问题给出一份方案:/tmp/arena-<slug>/brief.md

把方案写到 /tmp/arena-<slug>/proposals/<runner>.md,包含:
1. 你对问题的理解和你做的假设
2. 推荐方案:形状、关键接口/数据结构、为什么
3. 考虑过的替代方案,以及为什么没选
4. 依据:代码引用用 path:line 标出;对外部库/平台能力的断言注明来源,没核实的标「未核实」
5. 风险,以及什么新信息会让你改变推荐
6. 你最不确定的一点
```

### 写 prompt 的原则

- **只说做什么。** 交付物定得足够具体(一个确定路径的文件),agent 自然只做这件事。不列「不要改仓库」「不要 commit」之类的禁令 —— 它们是噪音,还会把被禁止的事放进注意力里。万一越界,由 Phase F 的基线对比兜底。
- **任务的「为什么」写进 brief。** 约束背后的原因(例如「首字延迟优先,因为冷加载会明显拖慢听写」)帮参赛者在 brief 没写到的地方做对取舍。
- **arena 机制的「为什么」不说。** 不提有别的模型在做同一题、不提评审和打分。这些元信息会改变参赛者的行为。
- **匿名由主持人负责。** 不要求参赛者隐藏身份;主持人在 Phase C 做匿名副本时去掉能暴露模型的内容。

### 等待完成

```bash
hc wait --children all
test -s /tmp/arena-<slug>/proposals/<runner>.md
hc get a-<slug>-<runner> --json      # status.state 不是 working
```

- **完成 = 方案文件存在且非空,并且 agent 已不在 working。** 两个条件缺一不可:agent 状态单独不可靠(agy 回到提示符就算 `idle`);文件单独也不够(参赛者可能先写文件,再继续自检或补写)。
- 用 `hc wait --children any` / `hc wait --children all` 等待,不要 `sleep` 轮询(超时 180s 返回 `reason: timeout` 只是 check-in,继续等即可)。
- `blocked`:用 `hc read --lines 40 <name>` 看是什么。**不替用户点批准**,转述给用户决定。
- 某个参赛者交不出:按 N-1 继续,在综合记录里写明掉队者和原因。

## Phase C:交叉评审(Cross-judge)

**所有参赛者交稿后**才起评审。

1. **建评审专用目录** `/tmp/arena-<slug>-judge/`,只放 `brief.md`、`rubric.md` 和匿名副本。不要让评审在 `/tmp/arena-<slug>/` 里工作 —— 那里的 `proposals/<runner>.md` 带着模型名,评审一 `ls` 匿名就失效。
2. 把方案复制成匿名副本:`proposals/<runner>.md` → `A.md`、`B.md`、`C.md`,顺序打乱,并去掉能暴露模型或公司的字样(自称、署名、工具名)。对应关系写进 `/tmp/arena-<slug>/mapping.txt`。
3. 在当前 Space 下再开一个独立新 Tab 起评审,同样用 `hc get` 确认它真的进入 working(下面是非 `agy` 主持的示例;主持人是 `agy` 时按上面模型表换用 `codex` 评审):

```bash
hc-spawn --name a-<slug>-judge --cwd /tmp/arena-<slug>-judge -- agy --model gemini-4-neon-high "<评审 prompt>"
```

评审 prompt:

```text
请评审同一个设计问题的几份方案,把评审写到 /tmp/arena-<slug>-judge/judge.md。

题目:/tmp/arena-<slug>-judge/brief.md
评分标准:/tmp/arena-<slug>-judge/rubric.md
方案:/tmp/arena-<slug>-judge/ 下的 A.md、B.md、C.md
仓库(用于核实方案中的代码引用):<repo-root>

judge.md 包含:
1. 每份方案逐条评分(1–5),每条一句依据
2. 抽查每份方案里支撑结论的关键代码引用和事实断言,标出不成立的
3. 推荐哪一份做底稿及理由,以及其他方案里值得移植的点
```

评审跑的同时,主持人开始 Phase D。

## Phase D:挑底稿(Pick)

**挑之前把每份方案从头读到尾。** 只扫一眼的话,最后胜出的往往只是表面最眼熟的那份 —— 主持人对自己同家族模型的写法天然顺眼,这一点要主动提防。

- 按 rubric **逐条**打分,不凭整体感觉。
- 与 `judge.md` 对照。底稿一致 = 确认;不一致 = 一方有偏见或 rubric 含糊,读双方理由再定,并把分歧写进记录。
- 挑「未来维护者最容易在不破坏不变量的前提下扩展」的那份。打平时选边界更干净、表面积更小的。

## Phase E:嫁接(Graft)

把每份落选方案再过一遍,找出值得移植进底稿的东西。通常每份一两点。

- **主持人亲手重写**,让综合方案在一个统一的思路下自洽。不要拼贴段落。
- 三份殊途同归 = 强共识信号,直接采用共识形状,不用嫁接。
- 三份差别特别大 = Phase A 没定清楚。回去补约束或拆问题,重新跑,不要把几份拼在一起凑个平均。

## Phase F:核实(Check)

方案没法跑测试,但方案里的事实可以核实。arena 不给免检。

1. 综合方案里每一条**承重的**断言 —— 代码里现有的接口和行为、库或平台的能力、版本限制 —— 由主持人亲自核实,读代码或查文档。核实不了的明确标「未核实」。
2. `git status --porcelain` 与 `baseline.txt` 对比,确认没有参赛者或评审改过仓库。若有改动,报告给用户,**不要自行还原**。

核实推翻了某个前提:要么 Phase A 错了(重新定题),要么某份方案注意到了而你漏了嫁接(回 Phase E)。不要糊过去。

## Phase G:交给用户(Hand off)

被其他 skill 调用时(如 architect),是否停下来等用户拍板由调用方决定;综合记录照写。

写 `/tmp/arena-<slug>/synthesis.md`:

- **推荐方案**:综合后的完整方案
- **底稿**:来自哪个参赛者(此时可以揭晓模型),为什么
- **嫁接**:移植了什么,来自谁
- **放弃**:考虑过但没采用的点及理由 —— 这部分信息量最大
- **评审**:`judge.md` 的结论,与主持人的分歧
- **核实**:哪些断言已核实,哪些未核实
- **掉队者**(如有)
- **需要用户拍板的点**:方案之间真正的取舍,主持人不替用户做

向用户汇报时给出推荐方案的要点、需要拍板的点,以及 `synthesis.md` 和各方案文件的路径。

## 收尾

- 参赛者和评审交完稿后可以保留终端方便用户查看,或在用户确认后用 `hc kill <name> && hc rm <name>` 清理。
- `/tmp/arena-<slug>/` 不删。用户要把方案存进仓库(例如 `docs/` 或 spec),等用户明确要求再做。
- 不写实现代码。用户拍板后要实现,那是 arena 之外的下一步。
