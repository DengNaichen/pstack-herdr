### Investigation

**答案由你负责。规划、路由、写出来。**

只读请求:「X 怎么工作?」「Y 为什么这样做?」「确定 Z 吗?」「选 X 还是 Y?」。产出是带引用的解释或一个推荐,不是代码改动。

1. 走 **how** skill(窄问题用 Explain 模式,「确定吗?」用 Critique 模式)。问动机的,同时走 **why** skill。
2. 吞吐检查点只写一行:`throughput checkpoint: n/a, read-only investigation`。四项版本是给写代码的活用的。
3. 产出 `how` 形状的结果(Overview / Key Concepts / How It Works / Where Things Live / Gotchas);如果是二选一的决定,就给推荐加一张取舍表。
4. 回复过一遍 **unslop** skill。

不开 PR,不跑 `architect`,除非调查之后紧接着要改代码。真要改,交回给用户,改走 Bug fix 或 Feature。

**回复:** 调查结果。回答「确定吗?」时给出真实判断和理由,前提错了就直接反驳(见「自主程度」)。
