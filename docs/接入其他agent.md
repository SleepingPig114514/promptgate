# 接入其他 agent（codex / claude / dsh / workbuddy）

> **一句话**：本工具的 AI 层只经过 `judge.py` 的 `_call_judge()` 一个函数。"收一个完整 prompt，回一段纯文本"——谁满足这个，谁就能替掉 hermes，判据/档位/票数/闸门全部不动。
>
> 本文自足，不依赖其它文档。第 5 节的四家命令都是照官方 CLI 文档抄的，**本机一个都没装，全部未实测**；照着接的人必须自己跑一条空白 prompt 验一遍再信。

---

## 1. 接口契约

| 方向 | 内容 |
|---|---|
| **入** | 一个完整 prompt 字符串。判据、稿子片段、输出格式在调用前已经拼好，对方不需要知道文件名、目录、上下游——**它就是一次性的「一问一答」** |
| **出** | `(text, usage, elapsed_s, error)` 四元组 |

返回形状（照 `judge.py` 现有实现，别改）：

| 元素 | 类型 | 含义 |
|---|---|---|
| `text` | `str` | 纯文本正文，已 `strip()`。这就是 AI 的回答，上层拿正则抽「判定/证据/理由/缺失」四段 |
| `usage` | `dict` 或 `None` | 键：`input_tokens` / `cache_read_tokens` / `output_tokens` / `reasoning_tokens` / `total_tokens`。缺项由 `_fix_usage()` 补（total 用加法、`api_calls` 补 1）；**拿不到就传 `None`** |
| `elapsed_s` | `float` | 本次墙钟秒数，只用于报告里统计 |
| `error` | `str` 或 `None` | 非 `None` ＝本次调用作废。上层把这一遍记成「无效遍」，不计通过也不计不通过 |

两条不许破的规则：

1. **失败必须显式**：启动不了、超时、退出码非 0，都要落进 `error`。不许返回空 `text` 当「没意见＝通过」——那是把最坏的情况伪装成最好的。
2. **`text` 里不许混工具输出**：文件内容、命令回显、思考过程都不是回答（见 §4②）。

---

## 2. 现有 hermes 两条通道（逐字，可直接照抄）

短 prompt 走命令行，长 prompt（> 30000 字符）自动转文件通道。

**通道一（短，`judge.py:385–420`）**

```bash
hermes -z "<prompt>" --reasoning <none|high> --skills "" -t "" --ignore-rules --usage-file <json>
```

- 正文：`stdout` 原样，`strip()` 即是。
- token：`--usage-file` 写出的那个 JSON，读进来直接当 `usage` 用（读完删掉临时文件）。
- 长度上限：命令行约 32k 字符（Windows CreateProcess 限制），代码留余量取 30000。

**通道二（长，`judge.py:318–374`）**

```bash
hermes chat --query-file <f> --oneshot -Q --format stream-json --reasoning <none|high> \
            --skills "" -t "" --ignore-rules
```

- 正文：按行解析 JSONL，累加 `{"type":"text"}` 事件的 `text`；若有 `{"type":"result"}` 事件且带 `text`，以它为准。
- token：`{"type":"result"}` 事件的 `tokens.input` / `tokens.output`。
- 长度上限：`MAX_FILE_CHARS = 200000`，再长直接报错（不静默截断）。

> 两条通道都带 `--skills "" -t "" --ignore-rules`：**不让对方加载任何技能、工具与项目规则**。这三项是判据干净的前提，换厂商时对应的是「关掉自动读仓库规则」的开关（见 §4①）。

---

## 3. 改哪一处

**只有一个地方要改：`judge.py` 里发起子进程并解析输出的那两个函数。**

| 函数 | 行号（改前 2026-12-06 版） | 干什么 |
|---|---|---|
| `_call_judge(prompt, tag, reasoning=None)` | **385–420** | 主入口：短 prompt 拼 `hermes -z` 那行命令，读 stdout + usage 文件，返回四元组 |
| `_call_judge_file(prompt, tag, reasoning=None)` | **318–375** | 长 prompt 走 `--query-file`，解析 stream-json |
| `call_judge()` / `call_judge_file()` | 423–428 / 378–382 | 只做一层包装（把原始回复落盘到 `out/raw_<tag>.txt`），**不用改** |
| `_fix_usage(u, calls=1)` | 224–237 | 补 usage 缺项；拿不到 token 时按 0 记。**不用改** |

改法（三行话）：

1. `cmd = [...]` 换成目标厂商的命令（参数里塞 `prompt`，或先写临时文件再传路径）。
2. 解析 `r.stdout`：取出**纯文本正文**赋给 `text`，取 token 填进 `usage` 字典（取不到就 `usage = None`）。
3. 保持返回 `(text, usage, elapsed, error)` 不变。

**不许动的**：判据内容（`rules_v2/`）、推理档位（`PACK_REASONING`）、遍数/票数（`PACK_PASSES`）、四道闸（`check_zero.py` / `pipeline.py`）、`step_run.py` 的层序与状态机。这些都是「判什么、怎么算结论」，与「谁来判」无关。

**改完的环境闸**：`step_run.py` 的 `_agent_env_ok()` 只认 `hermes`（`shutil.which` + `hermes --version`）。换厂商后把它改成查你自己的 CLI，否则要跑 AI 层会直接 `exit 9` 并打印横幅（正则层 L0/L7 不受影响）。

---

## 4. 三条硬要求

### ① 进程必须在**临时空目录**里起

对方的 CLI 会按 cwd 自动加载项目规则文件：`AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`.codex/`、`.claude/`……

- 你的稿子目录里本来就有 `AGENTS.md`（整个工作区都有），在里面起进程，对方会把这些规则当系统提示注进模型。
- 后果：判据被污染 —— 判官开始按**它自己的**规则说「这稿子不符合写作规范」，而不是按 `rules_v2/` 里的条文判「这一条过不过」。票数看着正常，结论整体偏。
- 做法：`tempfile.mkdtemp()` 起一个空目录，`subprocess.run(..., cwd=空目录)`；prompt 用参数传或文件传，不要靠 cwd 相对路径找稿子。

### ② 只取纯文本正文

四家 CLI 的 JSON 输出里都有多个"像回答"的字段：思考过程、工具调用、事件流。拿错一个，上层抽「判定：通过」抽不到，就会落成空判定或误判。

- 判据：正文是**模型的最终回答**（含「判定/证据/理由/缺失」四段），不是 reasoning、不是 delta 增量、不是工具回显。
- 自查：接完先发一条 prompt 让它回 `判定：通过 / 证据：xxx / 理由：xxx / 缺失：无`，看 `text` 里是不是正好这四行。

### ③ 拿不到 usage 就记 0

- 有的 CLI 不回 token（尤其非 JSON 模式、或事件流里没有 usage 字段）。这时 `usage = None`，`_fix_usage()` 会把 total 补成 0。
- 不许按字数估、不许拿对方 agent 自己报的「我花了多少 token」当账 —— 那个数字不可核，而且是它自己算的。
- token 在本工具里只用于报告对照与预估（`last_layer_tokens()`），不是验收判据；宁可显示 0，不要显示假数。

---

## 5. 四家官方命令表（**未实测：本机未安装**）

命令逐字来自官方 CLI 文档（源见末列）。本机 `which codex / claude / dsh / codebuddy` 全部为空，**四行都没跑过**；照接的人必须自己验。

| 家 | 命令（逐字；`<p>` = 整条 prompt） | 取正文（输出解析） | token 位置 | 源 |
|---|---|---|---|---|
| **codex**（OpenAI） | `codex exec --json --skip-git-repo-check "<p>"` | JSONL 事件流：取**最后一条** `item.completed` 且 `item.type == "agent_message"` 的 `item.text` 拼接 | `turn.completed.usage` 事件（`input_tokens` / `output_tokens`） | developers.openai.com/codex/noninteractive ｜ **未实测：本机未安装** |
| **claude**（Anthropic） | `claude --print --output-format json "<p>"` | 单个 JSON 对象：取 `.result` | `.usage`（`input_tokens` / `output_tokens`；有 cache 时另见 `cache_read_input_tokens`） | platform.claude.com/docs（CLI 段） ｜ **未实测：本机未安装** |
| **dsh**（DeepSeek Harness） | `dsh --profile headless "<p>"`（加 `--json` 出事件流） | 纯文本模式：stdout 即正文；`--json` 模式：按事件流取最终回复正文 | 文档未列 usage 字段 → **记 0**（`usage = None`） | deepseek-ai/deepseek-harness `docs/cli-help.md` ｜ **未实测：本机未安装** |
| **workbuddy**（CodeBuddy CLI） | `codebuddy -p --output-format json -y "<p>"`（`-y` **必需**，否则会停下来等确认） | 单个 JSON 对象：取 `.result` | `.usage` | workbuddy.ai/docs/cli/headless ｜ **未实测：本机未安装** |

### 5.1 输出解析要点（照这张表接，别猜字段）

- **codex**：不要取第一条 `agent_message`（可能是热身/计划），要取**最后一条**；`--json` 的输出是**逐行** JSONL，空行与非 JSON 行要跳过；`--skip-git-repo-check` 是必须的，否则空目录里它会因为「不是 git 仓库」拒跑。
- **claude**：`--output-format json` 回的是**一个** JSON 对象（不是 JSONL）；`.is_error == true` 时必须返回 `error`，不能把 `.result` 当正文。
- **dsh**：`--profile headless` 是免交互档；纯文本模式下没有结构化 usage，别去凑数字。
- **workbuddy**：`-y` 是「跳过所有确认」，漏了会卡在交互提示上直到超时；超时必须落进 `error`（`subprocess.run(..., timeout=JUDGE_TIMEOUT)`）。

### 5.2 接完的验收动作（$0，不发 AI）

1. `python step_run.py --agent-env-check` → 环境报告（换成你自己的探测后这里应显示「能跑 AI 层」）。
2. 伪造一条 prompt（「请只回答四个字：接口正常」），单独调一次你改的函数，确认 `text` 不是空、`usage` 是 `None` 或真数。
3. 跑一次最便宜的真实层（`--layers C --passes 1` 之类），核对报告里的「判据 N / token 入」不是 0 判据、不是编出来的 0 token 冒充实测。

---

## 6. 为什么必须隔离 cwd

**因为"规则"会被对方的 agent 自动注入，而判据只能来自 `rules_v2/`。**

本工具的原理是：**判据全在 prompt 里**（每条单元几十到几百字，含通过/不通过边界），对方只负责「照判据说这稿子过不过」。这个模型成立的前提是**对方只看见你给的那一条 prompt**。

一旦 cwd 里有 `AGENTS.md` / `CLAUDE.md` / `.cursor/rules` / `.github/copilot-instructions.md` 这类文件，对方的 CLI 会把它们拼进系统提示。而本工作区的 `AGENTS.md` 恰恰是**另一套规则**（目录规范、归档要求、模板备份、tray 启动……）。结果：

- 判官开始关心「有没有归档」「有没有落模板」，而判据里根本没问这些；
- 同一份稿，在空目录和有 `AGENTS.md` 的目录里判出不同结论 —— 你的票数就不再是同一个分布，A/C 包的多遍投票直接失效；
- 更坏的是不报错：它照样回四段，照样写「判定：通过」，你看不出污染。

所以：**空目录起进程、prompt 只走参数或临时文件**。这不是洁癖，是让「同一份判据判同一份稿」这条前提成立。

---

## 7. 为什么不能把票数交给对方 agent 算

票数（`PACK_PASSES`：A=5、B=1、C=5）在本工具里不是一个数字，是**一套判定机制**：

1. **每遍必须是独立进程、独立上下文**。多遍投票压的是**单遍随机噪声**——同一 prompt 跑 5 次，噪声按二项分布收敛。如果交给对方 agent 自己"跑 5 遍"（在同一个会话里连问 5 次），上下文共享，第 2 遍会看见第 1 遍的答案，5 遍退化成 1 遍加 4 次自我确认，票数看着还是 5，方差一点没降。
2. **票数只用于同层内排序，不用于裁决**。跨包/跨层冲突一律取下游；「票数不作数」这条是写死的（README §1）。把投票外包出去，对方会顺手把「多数派」当结论，等于把已经定好的裁决顺序改掉。
3. **"有效遍"是脚本算的，不是对方报的**。`_invalid_round()` 判「有效遍 < ceil(N/2)」→ 本轮作废、不写待改清单、不改稿子、rc=7。这个判定依赖每一遍**真的是一次独立调用**（有 usage、有错误码、有耗时）。对方一句"我跑完了，5 票里有 3 票通过"不可核，也没有错误码可查。
4. **成本与质量要能分别归因**。A 包靠多遍、B 包靠 high 档——这是实测出来的分工（README §5.1）。若票数由对方产生，token 与质量的关系就断了，下次没人知道该加遍数还是该换档位。

一句话：**票数要的是"同样的问题独立问 N 次"，不是"N 个自称的答案"。** 对方 agent 可以作为那一次调用的执行者，但"问几次、怎么算有效"必须留在本工具的脚本里。

---

## 8. 常见错法（接的时候对照一遍）

| 症状 | 原因 | 改法 |
|---|---|---|
| 每层都判「通过」，但报告里一条证据都没有 | 取错字段（拿到思考过程/空 delta） | §4②，只取最终正文；先跑一条四段格式的探针 |
| 结论整体偏「不符合写作规范」 | cwd 不是空目录，吃了 `AGENTS.md` | §4①，`cwd=tempfile.mkdtemp()` |
| 卡住不动直到超时 | 没加免确认开关（如 workbuddy 的 `-y`） | 加免交互参数；超时必须落进 `error` |
| token 全是 0 | 对方不回 usage | 正常，`usage=None` 即可；别估 |
| 一开跑就 `exit 9` 打横幅 | `_agent_env_ok()` 还只认 hermes | §3 末段，改成探测你的 CLI |
| 5 遍结果一模一样，票数没有意义 | 对方在同一个会话里连问 | §7，每遍独立进程 |
