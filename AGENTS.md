# 改这个仓库时的规矩

这是 Antigravity(`agy`)的插件仓库,只服务 `agy` 做主控的场景。别家的 CLI(Claude Code、Codex、Grok Build)只作为被派活的 worker 出现在 `models.json` 里,不为它们做主控适配。写文字时产品和模型分开列,不要混:产品是 Claude Code、Codex、Antigravity、Grok Build,模型是 Claude、GPT、Gemini、Grok。安装和更新见 [README](README.md)。

## 发布

- 改完提交并 push,再在本机重装插件,命令见 README 的「更新」。

## 只写一处的东西

- **模型**只在根目录的 `models.json`:`daily` 是日常路由(哪类活派给哪个模型),`arena` 是参赛者和评审。SessionStart hook 每次开会话时把它渲染成表注入,skill 和规则里不写模型名。改之前用 `agy models`、`grok models` 和 `~/.codex/models_cache.json` 核对模型还在;改完跑一次 `HC_TERMINAL_ID=x sh hooks/herdr-subagent-routing.sh` 看渲染结果。
- **Herdr 启动规则**的正文只在 `hooks/herdr-subagent-routing.md`。

## 和上游的关系

上游是 [poteto/pstack](https://github.com/poteto/plugins/tree/main/pstack)。

- 原样拷贝、不要改:`skills/tdd/`、`skills/unslop/`、各 skill 的 `references/` 和 `scripts/`。
- `principle-*` 只删了 `disable-model-invocation` 一行,正文不要改。
- 新增或改动 skill 后,更新 README「内容」表里对应的一行,写清相对上游改了什么。

## 写 skill

- 流程尽量短。能用三步说清的不要写成七步。
- skill 按 `agy` 做主控来写,不要为别的主控分情况。派出去的活经 `hc-spawn` 起独立 Tab,产出写文件;没有 Herdr 就停下说明,不要用原生子 agent 代替。
