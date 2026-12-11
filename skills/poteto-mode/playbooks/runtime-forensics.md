### Runtime forensics

**诊断由你负责。给活的进程加埋点,不要对着源码空想。** 用于「X 运行时为什么泄漏、空转、变慢」、heap snapshot、闲着却忙的进程、偶发闪烁。交付带引用的诊断,不交付修复。

1. 在**对应界面**上采集活的信号:空转的进程采 CPU profile,泄漏采 heap snapshot,视觉闪烁采 CDP trace。要真实产物,不要猜。
2. 把产物缩减到确凿证据:热路径上的函数、从泄漏对象到 GC root 的引用链、没有输入却一直在跑的循环。大产物按 SKILL.md「子 agent」交给 Herdr 里的只读探索角色解析(**guard-the-context-window** 原则),主线程只留缩减后的结论。
3. 先证明机制再相信它。在运行的进程里注入埋点(比如经 CDP eval),或不重载地热修代码,低成本地确认假设。
4. 把结论映射回源码:文件、符号、分配或调度的那一行。
5. 吞吐检查点只写一行:`throughput checkpoint: n/a, read-only forensics`。

**回复:** 采集到的信号、缩减后的结论、怎么证明的机制、源码位置、产物路径。不问就不修;原因清楚后交回 Bug fix 或 Perf。
