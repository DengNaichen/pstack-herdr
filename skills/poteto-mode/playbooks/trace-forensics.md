### Trace forensics

**从产物出诊断由你负责。加载、整形、收窄到原因、归到源码。** 用于别人丢过来的 `.cpuprofile`、`Trace-*.json.gz`、`Spindump.txt`、`.heapsnapshot`,配上一句「为什么慢、卡、泄漏、崩」。

和 **Runtime forensics** 的区别:那边给活的进程加埋点;这里采集已经存在,产物是固定的数据集,读它,不重跑。工具保持通用:cpuprofile 和 `.json.gz` 用 DevTools 或 trace 解析器,spindump 用文本编辑器,heapsnapshot 用你的堆分析工具。

1. 认出格式,用对的工具加载。大产物按 SKILL.md「子 agent」交给 Herdr 里的只读探索角色解析(**principle-guard-the-context-window**),主线程只留缩减后的结论。
2. 把原始产物转成能查询的形式。trace 或 heap snapshot 导进 sqlite,每个采样、帧或节点一行。先变成可查询的形状,再读。
3. 收窄到原因。查占用时间最多的帧,沿调用树走到热路径。泄漏就顺着引用链从泄漏对象走到 GC root。spindump 就找卡在 CPU 上或被阻塞的线程和它的等待原因。
4. 归到源码。用产物自带的符号把热帧映射到文件、符号、行。没有源码映射的帧还不算诊断;要么解析出符号,要么直说产物里没有。
5. 有配对的采集就对照确认。对比修改前后的两份产物,确保归因的是真回归而不是背景噪音。没有配对时,把结论标成「这份产物最支持的假设」,不是确认的原因。
6. 交回带引用的诊断,不问就不修。原因清楚后转 Bug fix 或 Perf issue。吞吐检查点只写一行:`throughput checkpoint: n/a, read-only forensics`。

**回复:** 产物和格式、缩减后的结论、源码位置、产物路径,以及有没有配对采集确认。
