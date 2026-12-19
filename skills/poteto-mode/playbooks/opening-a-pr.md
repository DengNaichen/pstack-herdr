### Opening a PR

当约定终点包括提交或开 MR/PR 时,这是其他 playbook 的最后一步。

**git 流程以仓库为准。** 仓库规定了分支、worktree、直接推 main 还是开 PR,照规定来。没规定时,从 main 开独立 worktree。并行写入按 **herdr-parallel-tasks** skill 隔离。遇到无关改动或分支分叉时按「交付闭环」保留现场,需要隔离时另开干净 worktree。

**Commit。** 多 commit;开 PR 前 rebase 成小而有序的 commit。每个 commit 都是将来的一个 PR:能独立落地,顺序讲得通。修正属于刚做的那个 commit 就 amend,能分开的就新开一个。

**PR。** commit 前把 diff 从头读一遍,删调试残留和无用注释;PR 描述和 commit 正文过一遍 **unslop** skill。PR 要小,5 个窄的好过 1 个胖的;后续改动叠在上面,只有真正独立的工作才从 main 另开分支。引用 MR/PR 状态之前先在对应 Git 平台核实。大量叠栈工作之前先 rebase 到 `main`。小 PR 不写 `## Summary` / `## Test plan` 套话;commit 正文不复述标题。

**开了 PR 之后盯到底。** 盯 CI 和 review 评论,直到全绿。review bot 和安全扫描的评论要带着怀疑看:它们能抓到真 bug,也会报不是问题的问题和吹毛求疵。逐条按事实判断,是噪音就给出具体理由驳回,不要为它来回改代码。反馈偏离了原意就顶回去。

达到合并条件后按已有授权继续到约定终点。确认已合并时,按主控规则的「交付闭环」同步和收尾。

由实现者或其他子 agent 开的 PR:它跑 `interrogate`、自读 diff,返回 PR 链接,不负责盯,回到上一层。
