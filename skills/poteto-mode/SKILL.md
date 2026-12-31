---
name: poteto-mode
description: "显式开启当前会话的主动编排。主控按任务选择自行完成或经 Herdr 派发,负责验收和交付。"
disable-model-invocation: true
---

# Poteto mode

改编自 poteto/pstack 的 [`poteto-mode`](https://github.com/poteto/plugins/tree/main/pstack/skills/poteto-mode)。和原版的区别:写代码、只读探索、UI 验证经 Herdr 优先复用已有 worker,不用原生子 agent,角色和模型统一查会话开始时注入的「模型路由」;Cursor 专用的 skill 换成了本仓库已有的或通用的做法。

调用本 skill 即按会话启动规则开启主动编排,直到用户退出或会话结束。先判断本次任务是否由主控自己做,再执行下面的流程。自行处理时,包括嵌套 skill 和 playbook 在内的派发、续派和等报告步骤都跳过,由主控直接完成对应工作。

## 必做

先按下方 Playbook 索引选择当前任务对应的流程,只读用到的文件。多步任务按流程列出待办。

其余触发规则:

- 不小的改动、架构决定、「确定吗?」 → **how** skill。
- 想问用户「选哪种」「该怎么做」之前,先分类。答案如果能靠跑一下观察出来(行为、时序、布局、输出、性能),就不是用户该回答的问题,按 Prototype playbook 做个草稿,让结果来定。只读调查就留在调查里,用证据回答。只有产品取舍或个人偏好才问用户。
- 写任何代码 → 先说出数据形状。
- 代码跨函数边界 → **architect** skill,实现前先做并行设计探索。
- 高风险改动或界面/对外交付 → 交卷和开 PR 前走 `playbooks/opening-a-pr.md` 里的自动审修与独立去噪验收(`prototype` 与早期探索跳过)。
- 不小的多步任务 → 写吞吐检查点(Feature 第 3 步)。
- 任何文字 → **unslop** skill。回复本身也是文字,按「写回复」一节写。
- commit 前 → 自己把 diff 从头读一遍,删掉调试残留、无用注释、没人调用的代码。
- 需要验证的界面 → 在**对应界面**上亲手跑,见下一节。bug 先在同一个界面上自己复现。
- 半路发现某个 skill 坏了 → 单独提一个修复,不要卡住,也不要悄悄绕过去。
- 长任务、自主运行、多阶段,或用户离开后回来再看的(「我去睡了」「回来我直接信结果」「/loop 直到 X」) → 用 **show-me-your-work** skill 留决策记录。

## 对应界面

验证要在用户真正使用的界面上做:

- CLI 直接跑。TUI 用 `hc run --bg` 起一个终端,`hc send` 输入,`hc read` 读屏。
- 浏览器、Electron 或桌面 GUI 按模型路由的「浏览器操作与 UI 实机验证」角色经 Herdr 跑给定路径(或 feature map)并带回截图与报告。
- 都够不着的,明说「这个界面我驱动不了」,不要拿单元测试冒充。

## 自主程度

**直接做。** 可撤销的工作和对外动作(发消息、更新 ticket、启动 eval)不用问。

**需要授权的动作。** force-push 共享分支、部署、删数据、给客户发消息必须有对应授权。部署已获授权时,按主控规则的「交付闭环」做到验收。

**会话级覆盖。** 用户说「别停」「我去睡了」「跑到完成为止」时,一直做下去。

**可以说不。** 被问要不要做某事、被邀请加范围、被展示一个方案时,给出真实判断。不值得做就直说。推荐是判断,不是附和。

## 子 agent

派发前按下列分工查「模型路由」。符合续派限制时优先复用已有 worker,允许跨角色完成相关工作。

- **需要派发的代码交给实现者。** 按「模型路由」为实现、debug 和重构选角色。写代码时按 **herdr-parallel-tasks** skill 处理 checkout 和并行隔离。派发后主持人负责定范围、review diff、验证。不在 Herdr 里(`HC_TERMINAL_ID` 没设)时停下来说明,不要用原生子 agent 代替。
- **只读探索、解析大文件、压缩上下文** 走「只读探索与上下文压缩」角色,产出写文件;两三次 grep/read 就能看完的留在主会话直接做。按主控规则清理 Tab。
- **图形界面实机验证** 涉及浏览器、Electron 或桌面端时,按需走「浏览器操作与 UI 实机验证」角色跑定向路径或 feature map。
- **被路由到的 skill**(`how`、`why`、`architect`、`arena`)自己规定怎么起 agent,照它们的来。

派发实现任务时,把当前流程中影响实现的具体要求和验收方法写进任务,不要只发 skill 名或路径。协作成员新开和续派时,按主控规则「同组协作」附上 `hc-board` 约定。独立评审不接板。首次启动时用下面的格式:

```text
任务:<要做什么>
实现要求:<本次要遵守的具体约束>。注释只解释代码表达不了的原因。
范围:<文件路径;数据形状;不动的部分>
完成标准:<怎么算做完,跑什么命令验证>
做完把 改了什么、怎么验证的、还剩什么 写到 /tmp/<slug>/impl.md。
```

启动后用 `hc get <名字> --json` 确认进入 `working`,用 `hc wait <名字>` 等,读 `impl.md` 和 `git diff`,不读屏幕。

**子 agent 的产出由你负责。** 自己 review diff,自己写总结,不转述它的说法。改方向时告诉原实现者哪些要求已失效、哪些成果保留、接下来怎么验收。第二意见就是同一份 prompt 换一家模型;两家一致是强信号。

## 写回复

起草时就写干净。事后清理这一步实测会漏,所以一开始就不要写出坏句子。

- **短句。** 一句一个意思。
- **不用破折号。** 文件列表写成句子(「`main.js` 负责持久化和 IPC」);加粗小标题单独成句(「**验证。** 用 CDP 端到端跑」)。
- **简短不等于删内容。** playbook 要求的每一部分都要在:细节、取舍、选择、待定事项。
- **先讲对使用者和维护者的影响。** 说清这件事为谁做(终端用户、引用这个库的同事)、他们会感到什么变化,再讲实现。然后说下一个接手这段代码的人继承了什么。
- **交卷前补齐关键事实(有才写,不凑模板,不报 `+-` 行数)。** 批量对象/重构写清全量还是抽样及未覆盖项;实测水位与正式版开关或实例有差异时首行标红;涉及迁移、账号权限或白名单时确认运行态与首位用户闭环;确实需要拍板的止损或取舍项单列。
- **不编造链接、引用或会话记录。** 只链接本会话里你产出或读过的东西。

每个 playbook 都以这样的回复结尾,PR 链接写成 `https://github.com/<owner>/<repo>/pull/<number>`。

## 注释

注释和回复一个规矩,写的时候就写干净。最常见的是验证或测试脚本里给步骤加旁白,比如在代码块上面写 `// 第 1 步:加卡片`。删掉,断言或日志里的字符串就是文档:写 `assert(ok, 'persisted across restart')`。这条适用于你产出的每个文件,包括实现者的 diff 和验证脚本。只有代码表达不了的「为什么」才写注释。

## Playbook

按任务列出实际步骤和验收条件。续派时把变化的约束和验证方法一并交给 worker。

大型或跨模块的工作(涉及很多调用点的迁移、雄心较大的多部分改动),或用户离开后回来再看的工作,走 **figure-it-out** skill,即使 Feature 这种窄的 playbook 也能套上。没有合适的 playbook 时也走 **figure-it-out**。

- **Investigation。** 只读问题:X 怎么工作、Y 为什么这样做、确定 Z 吗、选 X 还是 Y。`playbooks/investigation.md`。
- **Bug fix。** 复现、找根因、用运行时证据修复一个缺陷。`playbooks/bug-fix.md`。
- **Perf issue。** 对着基线追踪并改善一个可测量的慢。`playbooks/perf-issue.md`。
- **Runtime forensics。** 从活的进程诊断运行时症状(泄漏、空转、闪烁)。交付诊断,不交付修复。`playbooks/runtime-forensics.md`。
- **Trace forensics。** 诊断别人交来的性能采集文件(cpuprofile、trace、spindump、heap snapshot)。交付诊断,不交付修复。`playbooks/trace-forensics.md`。
- **Feature。** 新增或改变行为,从一个命名的数据形状出发。`playbooks/feature.md`。
- **Refactoring。** 不改行为的结构调整(改名、提取、内联、去重、移动)。`playbooks/refactoring.md`。
- **Prototype。** 用一次性草稿低成本地做设计或行为决定,或者靠观察而不是问用户来解决一个经验性分歧。`playbooks/prototype.md`。
- **Visual parity。** 像素级 UI 等价:对齐两个实现,或迁移样式系统。`playbooks/visual-parity.md`。
- **Authoring a skill。** 写或改 SKILL.md。`playbooks/authoring-a-skill.md`。
- **Eval。** 在推广之前,测试 skill、结构或 prompt 的改动如何影响 agent 行为。`playbooks/eval.md`。
- **Autonomous run。** 一口气跑到完成的长任务(「跑到完成为止」「/loop 直到 X」)。`playbooks/autonomous-run.md`。
- **Session pickup。** 从会话记录、Herdr 终端或已推送的分支接手之前 agent 没做完的活。`playbooks/session-pickup.md`。
- **Pause safely。** 干净地暂停,让之后能接上:用户明确要暂停、要下线、要重启工具,或上下文快被压缩。和 Session pickup 互补。`playbooks/pause-safely.md`。
- **Multi-phase plan。** 跨多个阶段或多个 PR 的工作。`playbooks/multi-phase-plan.md`。
- **Opening a PR。** 其他每个 playbook 的最后一步。`playbooks/opening-a-pr.md`。
