---
name: interrogate
description: "在 Herdr 里让三家模型评审一份代码改动:Codex 找问题,Gemini 筛掉 Codex 过度防御的部分,Claude 看架构;当前会话汇总给用户。用于 /interrogate、'interrogate'、'对抗评审'、'多模型评审'、'挑挑毛病'。不自动改代码。要求 HC_TERMINAL_ID 已设置。"
disable-model-invocation: true
---

# Interrogate(Herdr 版)

改编自 poteto/pstack 的 [`interrogate`](https://github.com/poteto/plugins/blob/main/pstack/skills/interrogate/SKILL.md)。原版是几家模型拿同一份 prompt 各自评审;这里按各家特长分工:

| 谁 | 做什么 | 产出 |
| --- | --- | --- |
| Codex | 找问题:正确性、边界情况、错误处理 | `codex.md` |
| Gemini(agy) | 读 Codex 的发现,筛掉过度防御的 | `gemini.md` |
| Claude | 架构评审 | `claude.md` |

模型和推理强度用 **arena** skill 模型表里的:Codex、Claude 用参赛者那一行,Gemini 用评审那一行。启动规则按 Herdr 分流规则(`hc-spawn`,独立 Tab,沿用默认权限)。

不在 Herdr 里(`HC_TERMINAL_ID` 未设置)就停下来说明,不要用同一家的子 agent 代替。

## 1. 定范围和意图

- 范围:用户指的文件或 diff;否则 `git diff <base>...HEAD`。
- 意图:一段话写清这次改动要达到什么。评审只质疑做得好不好,不质疑目标。拿不准就先问用户。

写入 `/tmp/interrogate-<slug>/`:`diff.patch`、`intent.md`。

## 2. Codex 和 Claude 同时开始

```bash
hc-spawn --name i-<slug>-codex  --cwd <repo-root> -- codex <模型参数> "<Codex prompt>"
hc-spawn --name i-<slug>-claude --cwd <repo-root> -- claude <模型参数> "<Claude prompt>"
```

Codex prompt:

```text
请评审这份代码改动,把发现写到 /tmp/interrogate-<slug>/codex.md。

意图:/tmp/interrogate-<slug>/intent.md
改动:/tmp/interrogate-<slug>/diff.patch
评审标准:<本 skill 目录>/references/rubric.md

每条发现写:严重程度(critical / warning / nit)、位置(path:line)、问题是什么、为什么是问题。
没有发现就写「没有发现」。
```

Claude prompt:

```text
请对这份代码改动做架构评审,把发现写到 /tmp/interrogate-<slug>/claude.md。

意图:/tmp/interrogate-<slug>/intent.md
改动:/tmp/interrogate-<slug>/diff.patch
评审标准:<本 skill 目录>/references/code-quality-review.md

只看结构:分层、边界、抽象、有没有更简单的做法。每条发现写位置(path:line)、问题、建议的结构。
没有发现就写「没有发现」。
```

## 3. Codex 交稿后起 Gemini

`hc wait i-<slug>-codex`,确认 `codex.md` 非空,再起:

```bash
hc-spawn --name i-<slug>-gemini --cwd <repo-root> -- agy <模型参数> "<Gemini prompt>"
```

Gemini prompt:

```text
/tmp/interrogate-<slug>/codex.md 是另一位评审对一份代码改动的发现,其中一部分可能过度防御:
担心实际不会发生的情况,或者要求加不必要的检查。

请对照改动(/tmp/interrogate-<slug>/diff.patch)、意图(/tmp/interrogate-<slug>/intent.md)和仓库代码,
逐条判断,把结果写到 /tmp/interrogate-<slug>/gemini.md:

- 保留:问题真实存在,一句理由
- 筛掉:过度防御或不成立,一句理由
```

## 4. 汇总

三份文件都非空且三个 agent 都不在 working 后,读三份文件,向用户汇报:

- **要改**:Gemini 保留的 Codex 发现,加上 Claude 的架构发现里你认为成立的
- **可以考虑**:成立但不急的
- **筛掉的**:Gemini 筛掉的,以及你不同意的,各附一句理由,方便用户推翻

你有对话上下文,评审没有。和已知约束冲突的发现直接归到「筛掉的」并说明。

不自动改代码。用户确认后再改。评审的终端留着,用户确认后用 `hc kill <name> && hc rm <name>` 清理。
