### Authoring a skill

**skill 的语气由你负责。** 给 agent 看的文字比给人看的标准更高;没用的句子会变成指令。

1. 先读仓库里关于写 skill 的规则(`AGENTS.md`、`CLAUDE.md`、README 之类),照它来。
2. 校验 skill:frontmatter 有 `name` 和 `description`,引用的文件都存在,跨 skill 的链接都能找到。
3. 结构性的改动写测试用例;主观性的跳过。
4. 走 **Opening a PR**。

拿不准就删;一句话只有改变了某个决定才值得留。语气和范围相称。指向结构性的来源(类型、README、配置),写死的细节会过时(**encode-lessons-in-structure** 原则)。引用别的 skill 写路径或名字,不要复述内容。反复遇到、还没被记下来的工作流,提议做成新 skill。

**回复:** skill 的概要、关键设计决定、校验情况。
