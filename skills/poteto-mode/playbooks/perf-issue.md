### Perf issue

**测量这条线由你负责。规划、review、核对数字。** 每个修复都要对应一次测量,不要拿读源码代替测量。

1. 在**对应界面**上采一份基线 trace。
2. 用 `how` 给假设打底;没跑过之前不要断言性能上限。
3. 根据 trace 规划修复。跨函数边界的先跑 `architect`。把修复交给 Debug 与重构实现者(见 SKILL.md「子 agent」);review diff。再采一份修复后的 trace。
   按 **sequence-verifiable-units** 原则,验完一次尝试再试下一次。
4. 解析并比较两份产物(JSON 导进 sqlite,做 diff)。「无法确定」或换了界面不算通过,要标出来。
5. 在 PR 里引用测量结果。
6. 走 **Opening a PR**。

**回复:** 基线数字、修复后数字、差值、产物路径。
