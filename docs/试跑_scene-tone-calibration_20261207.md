# 试跑报告 · scene-tone-calibration（2026-12-07）

> 目的：拿一个**从未纳入过**的技能，把 `skill_intake.py` 六步链真跑一遍（真调 AI），看它到哪里断。
> 结论先行：**机械段（survey / extract / lint）全通；两次 AI 调用都返回了 DeepSeek 的 tool-call 原文（`<｜｜DSML｜｜ calls>`），没有任何可解析的节分类与 yaml 条款** → 第 5 步 apply 以 exit 9 拒绝该文件。
> 本报告只记录判定结果，不声称任何产物「已合格」。

## 0. 环境与对象

| 项 | 值 |
|---|---|
| 工具根 | `D:\AI_agent_workspace\comfyUI\视频生成\tools\promptgate` |
| 被测技能 | `skills/scene-tone-calibration`（SKILL.md 83 行，单文件） |
| 模型通道 | `hermes chat --query-file --oneshot -Q --format stream-json --skills "" -t "" --ignore-rules`，`--reasoning medium`，`model=deepseek-flash`（judge.py:513 固定标签） |
| 日期 | 2026-12-07 01:38–01:40（CST） |
| 写入范围 | 仅 `out/requests/` 与本报；未改 `rulesets/**`、`skill_intake.py`、`check_sources.py`、`prompts/**`、`skills/**`；未 git 提交；无 TMPDIR 临时残留 |

## 1. 六步实录

### 汇总表

| 步 | 命令（简） | exit | 耗时 | tokens（in/out/total） | 产物 | 判定 |
|---|---|---|---|---|---|---|
| 1 | `survey skills/scene-tone-calibration` | 0 | <1 s | — | `_01_节清单.md` 5306 B | 通 |
| 2 | `ai _01_节清单.md → _01_分类结果.md` | 0 | 9.1 s | 2849 / 259 / 3108 | `_01_分类结果.md` 922 B | **失败**：内容为 tool-call 原文 |
| 3 | `extract skills/scene-tone-calibration`（无 `--sections`） | 0 | <1 s | — | `_02_抽取.md` 16105 B（6850 字符） | 通（全 H2 兜底） |
| 4 | `ai _02_抽取.md → _02_条款.yaml` | 0 | 40.0 s | 5718 / 8072 / 13790 | `_02_条款.yaml` 643 B | **失败**：内容为 tool-call 原文 |
| 5a | `lint --list docs/条款清单_h3-prompt-writing.md --skill-dir skills/h3-prompt-writing` | 0 | <1 s | — | — | 通（回归未坏） |
| 5b | `apply _02_条款.yaml --ruleset rulesets/v0.1_antidestroy --dry-run` | **9** | <1 s | — | 不写盘 | 拒绝（顶层非 yaml 列表） |

### 步 1 · survey

```
$ python skill_intake.py survey skills/scene-tone-calibration
技能：scene-tone-calibration
文件：skills/scene-tone-calibration/SKILL.md（83 行）
节数：6 （H2 5 ／ H3 1，表内共 6 行）
建议排除（供参考，非结论）：0 节
route_hint 命中节数：0/6
已写：out/requests/scene-tone-calibration_01_节清单.md（5306 字节）
EXIT=0
```

记：**节数 6；route_hint 命中 0/6**。六节为 When to Use / 落笔规则 / 反面：补笑点 / 五条自检 / 氛围描写必须能回答「谁在用这个空间」(H3，为 #4 子节) / 交付语气。机械计数 `ops_hits` 全为「—」、`rule_hits` 依次 0/3/6/4/4/1；按工具自身口径这只是线索，不作结论。

### 步 2 · ai 逐节分类（真调 AI）

```
$ python skill_intake.py ai out/requests/scene-tone-calibration_01_节清单.md \
    --out out/requests/scene-tone-calibration_01_分类结果.md --reasoning medium
需求单：out/requests/scene-tone-calibration_01_节清单.md
字符 2717（5306 B），上限 400000；档位 --reasoning medium
== 完成 ==
耗时：9.1 s
tokens：in 2849 / out 259 / total 3108
输出：out/requests/scene-tone-calibration_01_分类结果.md（922 B）
EXIT=0
```

tokens 与耗时：**in 2849 / out 259 / total 3108，9.1 s**（不记金额）。
但产物正文如下（原样，仅省略重复闭合标签）：

〔AI 拟·待核〕
```
<｜｜DSML｜｜ calls>
<｜｜DSML｜｜ invoke name="terminal">
<｜｜DSML｜｜ parameter name="command" string="true">cd "D:/AI_agent_workspace/comfyUI/视频生成/tools/promptgate" && ls && echo "---SKILL---" && cat -n skills/scene-tone-calibration/SKILL.md</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>
```

即：模型没有输出「| 序号 | 层级 | 标题 | 分类 | 理由 |」表，而是发起了一次读文件的工具调用；通道把这段调用语法**原样当作回答落盘**。**无可解析的节号，也没有「写法 N ／ 操作 N ／ 不确定 N」汇总行。**

### 步 3 · extract（按任务要求走默认行为）

因第 2 步无任何可解析节号，按任务约定改用不带 `--sections` 的默认行为：

```
$ python skill_intake.py extract skills/scene-tone-calibration
【警告】out/requests/scene-tone-calibration_01_节清单.md 里没有任何一节被标为「写法」，退回全部 H2 节。
技能：scene-tone-calibration
选取：全部 H2 节（5 节）
选中节：#1、#2、#3、#4、#6
摘录字节：10276（上限 409600）
已写：out/requests/scene-tone-calibration_02_抽取.md（16105 字节）
EXIT=0
```

记：兜底取全部 H2（5 节），H3 #5 作为 #4 子节被合并、不重复摘。摘录 10276 B，需求单 16105 B / 6850 字符。**注意**：这一步的兜底把「When to Use」「交付语气」这类非写法节也带进了 t02，属于粗筛失效后的连带误差。

### 步 4 · ai 抽条款（真调 AI）

```
$ python skill_intake.py ai out/requests/scene-tone-calibration_02_抽取.md \
    --out out/requests/scene-tone-calibration_02_条款.yaml --reasoning medium
需求单：out/requests/scene-tone-calibration_02_抽取.md
字符 6850（16105 B），上限 400000；档位 --reasoning medium
== 完成 ==
耗时：40.0 s
tokens：in 5718 / out 8072 / total 13790
输出：out/requests/scene-tone-calibration_02_条款.yaml（643 B）
EXIT=0
```

tokens 与耗时：**in 5718 / out 8072 / total 13790，40.0 s**。
产物正文（原样）：

〔AI 拟·待核〕
```
<｜｜DSML｜｜ calls>
<｜｜DSML｜｜ invoke name="terminal">
<｜｜DSML｜｜ parameter name="command" string="true">cd "D:/AI_agent_workspace/comfyUI/视频生成/tools/promptgate" && ls && echo --- && ls skills 2>/dev/null | head -50 && echo --- && ls out 2>/dev/null</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>
```

即：**没有任何一条 `id / scope / name / layer / source / ask / fail_hint` 条款**，也没有需求单要求的「## 未过门槛的候选」「## 与现有近似（待裁决）」「## 汇总」三节。
反差点：这次需求单**已经内嵌了正文摘录**（10276 B，含「受害者编码」等原句），模型仍选择先 `ls` 探目录——说明它不是「缺正文」才调工具。

### 步 5 · lint 回归 + apply 检查

lint 回归（确认未改坏既有清单）：

```
$ python skill_intake.py lint --list docs/条款清单_h3-prompt-writing.md \
    --skill-dir skills/h3-prompt-writing >/dev/null; echo $?
0
```

→ **LINT_EXIT=0**，既有 h3 条款清单仍通过格式检查，回归未坏。

对第 4 步产物做 apply 检查（apply 只吃 yaml，故用 `--dry-run`）：

```
$ python skill_intake.py apply out/requests/scene-tone-calibration_02_条款.yaml \
    --ruleset rulesets/v0.1_antidestroy --dry-run
【片段格式错】out/requests/scene-tone-calibration_02_条款.yaml 顶层必须是 yaml 列表（或含 items: 的映射），实际是 str
APPLY_EXIT=9
```

→ **APPLY_EXIT=9**。解析器把整份文件读成了一个字符串（HTML 注释头 + tool-call 文本），不是 yaml 列表；按设计拒绝、不写盘。这是 apply 的**正确行为**，不是 bug —— 但它同时说明「AI 产不出东西时，链路会在 apply 这一站才显形」，前一步 `ai` 的 exit 0 会误导操作者。

## 2. 卡在哪 / 暴露的问题

**卡点定性**：不是超时、不是 API 报错、不是 exit 11；是 **`ai` 步「成功退出但产出不可用」**。按任务硬要求未自动重试。

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| P1 | `ai` 通道无输出格式校验：`judge._call_judge_file` 取 stream-json 的 `result.text` 原样返回（judge.py:516–521），`cmd_ai` 只在空/超长时报错（skill_intake.py:1889 起） | 两次调用 922 B / 643 B 均为 `<｜｜DSML｜｜ calls>` | exit 0 的假成功；产物不可解析，下游只能到 apply 才发现 |
| P2 | 期望被禁用工具，模型仍发工具调用 | 命令带 `-t "" --skills "" --ignore-rules`，返回的却是 DeepSeek 原生 tool-call 标记 | 该批模型/通道组合下，AI 段整体不可用 |
| P3 | t01 需求单自相矛盾：只给节表（标题+行号），却要求「必须读到该节正文」「禁止用标题关键词下结论」，并**给出正文**给模型 | `prompt_..._01_节清单_...txt` 全文仅 5396 B，只有节表，无任何节正文 | 模型合理地尝试 `cat -n SKILL.md`；即便工具可用，t01 也没有可判的输入 |
| P4 | t02 已内嵌正文，模型仍先 `ls` | `prompt_..._02_抽取_...txt` 内 10276 B 原文摘录在案 | 说明主因在通道/模型侧（P2），不是 prompt 缺料 |
| P5 | 粗筛失效后兜底把非写法节带入 t02（When to Use、交付语气） | 步 3 警告「没有任何一节被标为写法，退回全部 H2」 | 兜底能让链路继续，但会让后续条款混入流程性内容 |

**未定性（待核，不在报告里当结论）**：`-t ""` 在本版 `hermes chat` 里是否真的等价于「零工具集」。参数说明仅写「Comma-separated toolsets to enable」，空串行为未见文档；若非零工具，P2 的修法就在调用侧。

## 3. 下一步建议（按优先级）

1. **给 `ai` 加产出形态闸（P1）**：落盘前检测 `## 分类结果（AI 填）` / yaml 顶层是否为 list，不合格 → 非零退出并写 `.err.txt`（与 exit 11 同路），别让 exit 0 冒充成功。
2. **查 `-t ""` 语义并显式禁工具（P2/P4）**：若空串=默认全集，改用明确的禁用参数；同时在 prompt 末尾加一句「本次无任何工具，直接输出表格/ yaml」。
3. **修 t01 需求单（P3）**：要么把选中节正文内联（与 t02 同法），要么删掉「必须读正文」的强制句，改判依据为行号区间——否则模型永远无据可判。
4. **apply 前加一道预检**：`apply --dry-run` 的 `exit 9` 很好，但建议在 `ai` 之后自动跑一次 `yaml.safe_load` 形态检查，把失败前移到第 4 步。
5. **修好后重跑一次本报告六步**；本报告不构成「scene-tone-calibration 已纳入」的结论——该技能**尚未产出任何条款**。

## 4. 复现命令（原样）

```bash
cd "D:/AI_agent_workspace/comfyUI/视频生成/tools/promptgate"
python skill_intake.py survey skills/scene-tone-calibration
python skill_intake.py ai out/requests/scene-tone-calibration_01_节清单.md --out out/requests/scene-tone-calibration_01_分类结果.md --reasoning medium
python skill_intake.py extract skills/scene-tone-calibration
python skill_intake.py ai out/requests/scene-tone-calibration_02_抽取.md --out out/requests/scene-tone-calibration_02_条款.yaml --reasoning medium
python skill_intake.py lint --list docs/条款清单_h3-prompt-writing.md --skill-dir skills/h3-prompt-writing >/dev/null; echo $?
python skill_intake.py apply out/requests/scene-tone-calibration_02_条款.yaml --ruleset rulesets/v0.1_antidestroy --dry-run
```

## 5. 产物清单

| 文件 | 大小 | 说明 |
|---|---|---|
| `out/requests/scene-tone-calibration_01_节清单.md` | 5306 B | survey 产物（含 t01 需求单） |
| `out/requests/scene-tone-calibration_01_分类结果.md` | 922 B | AI 回答（tool-call 原文，不可用） |
| `out/requests/scene-tone-calibration_02_抽取.md` | 16105 B | extract 产物（含 t02 需求单 + 10276 B 原文摘录） |
| `out/requests/scene-tone-calibration_02_条款.yaml` | 643 B | AI 回答（tool-call 原文，不可用） |
| `out/requests/prompt_scene-tone-calibration_01_节清单_20261207_013811.txt` | 5396 B | 喂给模型原文（留底） |
| `out/requests/prompt_scene-tone-calibration_02_抽取_20261207_013840.txt` | 16105 B | 喂给模型原文（留底） |

> 本节以上（§0–§5）是**首跑**的原样记录，未做任何修订。修复后的重跑见 §6。

---

# 6. 修复后重跑（2026-12-07 01:46–01:52 CST）

> 本节记录三处修复落地后的六步重跑。**所有 AI 产物均标〔AI 拟·待核〕，未经人工核对；本报告不声称任何产物「已合格」、不声称 scene-tone-calibration 已纳入。**

## 6.0 三处改动

| # | 文件 | 位置 | 改了什么 |
|---|---|---|---|
| 1 | `skill_intake.py` | `:94` 常量、`:243` `section_bodies()`、`:365–374` `cmd_survey` 落盘、`:390` 汇总行 | survey 在节表后内联**节正文**；单节 >3000 字截断并注「本节共 N 字」，总量 >300 KB 按节序截断并在节首注明；节表/列/汇总/route_hint 一概未动 |
| 2 | `skill_intake.py` | `:1834–1862` 常量与 `ai_shape_fail()`、`:1992–1999` `cmd_ai` 落盘前 | 形态闸四条；命中即不写结果文件、只写 `<out>.err.txt`（含原始返回）、exit 11，并打印 `【形态闸】…` |
| 3 | `prompts/intake/t01_节分类.md` `:20`、`:48`、`:50`；`t02_条款抽取.md` `:65` | 输入节 + 禁止事项 | 「必须读到该节正文」→「**以本文『## 节正文』为准，不要调用工具、不要去读文件**」；禁止事项首条加「禁止调用任何工具（terminal/read_file/ls 等）…」；t02 同步加同一句 |

关键代码（照抄自落盘版本）：

```python
BODY_SECTION_CHAR_LIMIT = 3000      # 单节正文超过此字符数 → 截断并标注本节总字数
BODY_TOTAL_BYTE_LIMIT = 300 * 1024  # 全部节正文累计上限；超了按节序截断并在文件头注明

def section_bodies(secs, lines):
    blocks, dropped = [], []
    total, hit_cap = 0, False
    for s in secs:
        head = "### S%d · %s（行 %d–%d）" % (s["no"], s["title"], s["start"], s["end"])
        if hit_cap: ...（留占位并记 dropped）...
        raw = section_text(lines, s).strip("\n")
        n_char = len(raw)
        if n_char > BODY_SECTION_CHAR_LIMIT:
            raw = raw[:BODY_SECTION_CHAR_LIMIT].rstrip() + "\n\n…（本节共 %d 字，已截断）" % n_char
        ...
```

```python
AI_SHAPE_TOOL_MARKS = ("<｜｜DSML｜｜", "invoke name=", "<function_calls", "antml:invoke")
AI_SHAPE_MIN_CHARS = 50
AI_SHAPE_GATE_LINE = "【形态闸】模型返回了工具调用而非答案；需求单必须自带正文，模型不应去读文件。"

def ai_shape_fail(answer, req_text):
    ans = answer or ""
    for mk in AI_SHAPE_TOOL_MARKS:            # ① 工具调用标记
        if mk in ans:
            return "含工具调用标记「%s」" % mk
    tight = len(re.sub(r"\s+", "", ans))
    if tight < AI_SHAPE_MIN_CHARS:            # ② 去空白 < 50 字
        return "去空白后仅 %d 字（下限 %d）" % (tight, AI_SHAPE_MIN_CHARS)
    if ("yaml 片段" in req_text or "- id:" in req_text):      # ③ 要 yaml 却无 id:/yaml
        if "id:" not in ans and "yaml" not in ans:
            return "需求单要求 yaml 片段，回答里既无 `id:` 也无 `yaml`"
    if ("写法" in req_text and "分类" in req_text):            # ④ 要节分类却无写法/操作
        if "写法" not in ans and "操作" not in ans:
            return "需求单要求逐节分类，回答里既无 `写法` 也无 `操作`"
    return None
```

函数级自测（纯函数，未调 AI）：

```
err.txt 对 req02 → 含工具调用标记「<｜｜DSML｜｜」
good01  对 req01 → None
空串     对 req01 → 去空白后仅 0 字（下限 50）
```

## 6.1 六步实录（含一次环境打断）

| 步 | 命令（简） | exit | 耗时 | tokens（in/out/total） | 产物 | 判定 |
|---|---|---|---|---|---|---|
| 1 | `survey skills/scene-tone-calibration` | 0 | <1 s | — | `_01_节清单.md` 17697 B（含节正文 11930 B） | 通 |
| 2 | `ai _01_节清单.md → _01_分类结果.md` | 0 | 28.1 s | 5876 / 4212 / 10088 | `_01_分类结果.md` 1250 B | 通（真表，形态闸放行） |
| 3 | `extract … --sections 1,2,3,4,5` | 0 | <1 s | — | `_02_抽取.md` 15938 B | 通（H3 #5 并进 #4，不重摘） |
| 4-① | `ai _02_抽取.md → _02_条款.yaml` | **11** | 37.1 s | 5676 / 6859 / 12535 | 只写 `.err.txt`，答案未写 | **形态闸拦下**：返回的是 tool-call（见 §6.4 根因） |
| 4-② | 同上（清掉环境注入后重跑一次） | 0 | 112.9 s | 5345 / 28067 / 33412 | `_02_条款.yaml` 16482 B | 通（28 条） |
| 5-① | `apply _02_条款.yaml --dry-run` | **9** | <1 s | — | 不写盘 | 拒绝：ai 产物是 markdown 包裹，不是纯 yaml |
| 5-② | `apply _02_条款_纯yaml.yaml --dry-run` | 0 | <1 s | — | 不写盘 | 通：28 条、`id 改名：无` |

旁证回归：`lint --list docs/条款清单_h3-prompt-writing.md` → **exit 0**；`apply out/requests/_apply_样例.yaml --dry-run` → **exit 0**（机械段未被改坏）。

## 6.2 步 1 · survey（节正文已内联）

```
$ python skill_intake.py survey skills/scene-tone-calibration
技能：scene-tone-calibration
文件：skills/scene-tone-calibration/SKILL.md（83 行）
节数：6 （H2 5 ／ H3 1，表内共 6 行）
建议排除（供参考，非结论）：0 节
route_hint 命中节数：0/6
节正文内联：6/6 节，11930 字节（单节上限 3000 字／总量上限 300 KB）
前 5 节：
   1  H2  When to Use      19-35  17 行  ops=—  rule=0  —
   2  H2  落笔规则          36-51  16 行  ops=—  rule=3  —
   ...
已写：out/requests/scene-tone-calibration_01_节清单.md（17697 字节）
EXIT=0
```

文件结构（`grep -n '^## \|^### S'`）：`## 节表`(16) → `## 节正文（供分类与抽取使用，不需再读文件）`(27) → `### S1 … S6`(29/48/66/79/99/117) → `## 需求单（t01 …）`(124)。节表 6 行与 route_hint 列未变（status 仍读到「节表 6 行」）。

## 6.3 步 2 · 节分类（〔AI 拟·待核〕）

```
== 完成 ==   耗时：28.1 s   tokens：in 5876 / out 4212 / total 10088
输出：out/requests/scene-tone-calibration_01_分类结果.md（1250 B）
EXIT=0
```

产物正文（原样）：

| 序号 | 层级 | 标题 | 分类 | 理由 |
|---|---|---|---|---|
| 1 | H2 | When to Use | 写法 | 命题对照表规定该有的调子与写歪症状（恶意台词、主角沉默） |
| 2 | H2 | 落笔规则 | 写法 | 逐条规定回应动作要在、删「心凉」符号、不解释内心、旁人台词要平 |
| 3 | H2 | 反面：补笑点（不是把它写成悲情，而是把笑加错地方） | 写法 | 限定喜剧语法二选一、封死 Q 版形变、名场面不加笑点 |
| 4 | H2 | 五条自检 | 不确定 | 自身只有标题、无正文，内容全在 H3 子节，独立读不出 |
| 5 | H3 | 氛围描写必须能回答「谁在用这个空间」 | 写法 | 规定写灯灰空静前先答「谁在用这个空间」，暗调不是深度 |
| 6 | H2 | 交付语气 | 操作 | 讲交付方式：观众视角讲方案、一决策一张卡，未约束正文 |

汇总行：`写法 4 ／ 操作 1 ／ 不确定 1 ／ 合计 6`。白名单（写法＋不确定）＝ #1–#5。

## 6.4 步 4 第一次：形态闸拦下一次 tool-call（exit 11）

```
【形态闸】模型返回了工具调用而非答案；需求单必须自带正文，模型不应去读文件。
  命中：含工具调用标记「<｜｜DSML｜｜」
耗时 37.1 s；tokens：in 5676 / out 6859 / total 12535
答案文件未写（不落半截/非答案）；证据：out/requests/scene-tone-calibration_02_条款.yaml.err.txt
EXIT=11
```

`.err.txt` 里模型原样的「答案」：

```
<｜｜DSML｜｜ calls>
<｜｜DSML｜｜ invoke name="terminal">
<｜｜DSML｜｜ parameter name="command" string="true">cd "…/promptgate" && python record.py queue-done q1207014627ec12 q1207014414bc18 q1207014231f5b2</｜｜DSML｜｜ parameter>
```

**这不是「模型想去读文件」，是环境把它自己的需求单当成了待办事项。**

## 6.5 根因：`judgment-nudge` 插件把需求单正文当「判断信号」入队，再注入下一次调用

证据链（全部可复核）：

1. `~/AppData/Local/hermes/plugins/judgment-nudge` 注册了 `pre_llm_call` 钩子：每条「用户消息」先用正则匹配判断信号（否定／改判），命中就写 **`~/AppData/Local/hermes/cache/judgment_queue.jsonl`**；同一次钩子里还会把**已积压的 pending 项**格式化成一则提醒注入模型上下文（`_format_delivery()`，含一句现成的 `python record.py queue-done <ids>`）。
2. `judge._call_judge_file()` 起的是**一整轮 hermes chat**，只带 `--skills "" -t "" --ignore-rules`。`--ignore-rules` 只关 AGENTS.md／记忆／技能注入，**不关插件**；`-t ""` 也没挡住 terminal 工具。于是 `ai` 每次调用都会进这个钩子。
3. 首跑与本次重跑在队列里留下的正是**需求单正文**：
   `q1207014627ec12 = "# 节清单 · scene-tone-calibration …"`、`q12070147011f8b = "# 抽取需求单 · scene-tone-calibration …"`——需求单里满是「不要／不是／不得」，被当成用户判断入队。
4. 于是步 2（01:46:19 起跑，队列当时为空）拿到干净上下文、正常出表；步 4（01:46:57 起跑，队列已有 3 条 pending）收到的注入里就带着 `python record.py queue-done q1207014627ec12 q1207014414bc18 q1207014231f5b2`——与模型吐出的命令**逐字一致**（含同一组 id）。
5. 清队列（`record.py queue-done` 标掉 4 条）后再跑一次，同一份需求单、同一档位 → 正常产出 28 条 yaml。

**结论**：P1（无形态校验）已由形态闸补上；首跑那个「模型莫名去 `ls`/`cat`」的真正来源是**通道被插件注入污染**，与需求单是否内联正文无关（这一点同时修正首跑报告 §2 的 P4 判断：t02 内嵌正文仍调工具，根因不在缺料，也不在「模型不听话」，而在注入）。

**可行修法（不在本次允许改动范围，未改）**：给 `judge._call_judge_file()` 的命令行加 `--safe-mode`（`hermes chat --help`：「disable ALL customizations — user config, AGENTS.md/memory injection, **plugins**, and MCP servers」），或在该调用里 `env` 去掉队列路径；任一都能让 `ai` 通道与用户所在会话的积压解耦。

## 6.6 步 4 第二次 · 条款抽取（〔AI 拟·待核〕）

```
== 完成 ==   耗时：112.9 s   tokens：in 5345 / out 28067 / total 33412
输出：out/requests/scene-tone-calibration_02_条款.yaml（16482 B）
EXIT=0
```

产物结构：一个 ```yaml 块（28 条，键齐 `id/scope/name/layer/source/ask/fail_hint`，层分布 L1 3／L2 8／L3 7／L4 3／L5 2／L6 5）＋ `## 未过门槛的候选`／`## 与现有近似（待裁决）`／`## 汇总` 三节。**未做人工核对，全部为〔AI 拟·待核〕。**

机械自检（只查形式，不判内容；未跑 `check_sources.py`）：`source` 28/28 条符合 `skills/scene-tone-calibration/SKILL.md:<行>「引文」`，且引文去掉 `*`/空白后**在所指行号区间内逐字命中 28/28**；`ask` 28/28 以问号收尾；`id` 28 个互不重复。**这只说明形式过关，不说明判据成立。**

## 6.7 步 5 · apply：ai 产物不能直接喂 apply（新发现）

```
$ python skill_intake.py apply out/requests/scene-tone-calibration_02_条款.yaml --ruleset rulesets/v0.1_antidestroy --dry-run
【片段格式错】out/requests/scene-tone-calibration_02_条款.yaml 不是合法 yaml：mapping values are not allowed here
  in "<unicode string>", line 6, column 5:  - id: act_respond_action
APPLY_EXIT=9
```

原因：`ai` 落盘的答案带 `<!-- 来源/时间/tokens -->` 头 + ```yaml 围栏 + 三节 markdown，而 `apply` 只吃**纯 yaml**。t02 输出格式（yaml 块＋三节）与 apply 的输入格式本来就不一致——首跑把它误判成「产物不可用」，其实产物是好的，是**交接格式缺一道抽取**。

手工按围栏抽出纯 yaml（`out/requests/scene-tone-calibration_02_条款_纯yaml.yaml`，14075 B，`yaml.safe_load` 得 list 28 条）后再 dry-run：

```
规则集：rulesets/v0.1_antidestroy
片段：out/requests/scene-tone-calibration_02_条款_纯yaml.yaml（28 条）  目标集现有活条目 86 条
id 改名：无
== apply 干跑（不落盘） ==
--- L1  …/L1_space/空间与调度.yaml · 在 output_format: 之前，第 82 行；插入后 items 7 条 ---
…
[干跑] 未修改任何文件；确认无误后去掉 --dry-run 落盘。
APPLY_EXIT=0
```

**建议（未实施，属代码改动，超出本次三处修复）**：给 `apply` 加「剥 HTML 头 + 取第一个 ```yaml 围栏」的容错，或给 `ai` 加 `--yaml-only`；否则每次都得多一步手工抽取，且 `apply` 的 exit 9 仍会把「格式没交接」误报成「产物不合格」。

## 6.8 结论（不夸大）

- 三处修复**实测生效**：survey 出正文（6/6 节、11930 B）、形态闸在真实 tool-call 上 exit 11 且不落结果文件、t01 禁工具句后同一模型给出真表。
- 六步走到 `apply --dry-run` **exit 0**，但第 4 步有一次环境注入导致的 exit 11（根因 §6.5，已清）；`apply` 需要先抽纯 yaml（§6.7）。
- **未验证**：`check_sources.py` 对 28 条 `source` 行号/引文的核对、四道机器门槛之外的人工复核、条与现有 86 条的重判——这些都还没跑，**不能据此说 scene-tone-calibration 已纳入**，也不能说这 28 条「已合格」。

## 6.9 新增产物清单

| 文件 | 大小 | 说明 |
|---|---|---|
| `out/requests/scene-tone-calibration_01_节清单.md` | 17697 B | 重跑产物（节表 + **节正文 11930 B** + t01 需求单） |
| `out/requests/scene-tone-calibration_01_分类结果.md` | 1250 B | 〔AI 拟·待核〕6 行分类表 |
| `out/requests/scene-tone-calibration_02_抽取.md` | 15938 B | 重跑产物（`--sections 1,2,3,4,5`，摘录 10009 B） |
| `out/requests/scene-tone-calibration_02_条款.yaml` | 16482 B | 〔AI 拟·待核〕28 条 + 三节（**不是纯 yaml，apply 直吃会 exit 9**） |
| `out/requests/scene-tone-calibration_02_条款.yaml.err.txt` | — | 步 4 第一次的形态闸证据（含原始返回） |
| `out/requests/scene-tone-calibration_02_条款_纯yaml.yaml` | 14075 B | 从围栏抽出的纯 yaml（喂 apply dry-run 用） |
| `out/requests/prompt_scene-tone-calibration_01_节清单_20261207_014619.txt` | — | 喂给模型原文（留底） |
| `out/requests/prompt_scene-tone-calibration_02_抽取_20261207_014657.txt` | — | 步 4 第一次（被注入污染的那次）留底 |
| `out/requests/prompt_scene-tone-calibration_02_抽取_20261207_014853.txt` | — | 步 4 第二次留底 |

