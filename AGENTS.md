# 改这个仓库时的规矩

这是一个插件仓库,Claude Code、Codex、agy、Cursor 都从 GitHub 安装它。安装方式和各家读哪些文件见 [README](README.md)。

## 发布

- 改了 skill、hook 或 `bin/`,提交前先跑 `scripts/bump-version`。Claude Code 发现版本号没变就跳过更新,已安装的拿不到新内容。
- 四个 `plugin.json` 的版本号必须一致,只用这个脚本改,不要手改。
- 更新本机三家的命令见 README 的「发布更新」。

## 只写一处的东西

- **模型**只在根目录的 `models.json`:`daily` 是日常路由(哪类活派给哪个模型),`arena` 是参赛者和评审。SessionStart hook 每次开会话时把它渲染成表注入,skill 和规则里不写模型名。改之前用 `agy models`、`grok models` 和 `~/.codex/models_cache.json` 核对模型还在;改完跑一次 `HC_TERMINAL_ID=x sh hooks/herdr-subagent-routing.sh claude` 看渲染结果。
- **Herdr 启动规则**的正文只在 `hooks/herdr-subagent-routing.md`。
- **hook 的输出格式**只在 `hooks/herdr-subagent-routing.sh`,按参数 `claude|codex|agy|cursor` 区分。

## 和上游的关系

上游是 [poteto/pstack](https://github.com/poteto/plugins/tree/main/pstack)。

- 原样拷贝、不要改:`skills/tdd/`、`skills/unslop/`、各 skill 的 `references/` 和 `scripts/`。
- `principle-*` 只删了 `disable-model-invocation` 一行,正文不要改。
- 新增或改动 skill 后,更新 README「内容」表里对应的一行,写清相对上游改了什么。

## 写 skill

- 流程尽量短。能用三步说清的不要写成七步。
- 跨家族的活经 `hc-spawn` 起独立 Tab,产出写文件;没有 Herdr 就停下说明,不要用同一家的子 agent 代替。
