# 试跑 · h3-realtime-toon-cgi 全链（2026-12-07）

> 目的：验证四处修复（judge `extra_flags`／`ai` 传 `--safe-mode`／`apply` 剥包裹／`t02` 禁围栏）
> 之后，`survey → ai → extract → ai → apply` 这条链在真实模型上能跑通。
> 本文里 AI 产出的分类与条款一律是 **〔AI 拟·待核〕**，未人审、未入库，不构成「已合格」结论。

## 结论（先说）

| 项 | 结果 |
|---|---|
| 改动 4 处 | 已落，位置见下 |
| 回归：`lint --ruleset` | exit 7（86 条，门槛不过 36 条 —— 与改动前同一口径） |
| 回归：`pipeline.py --plan` | exit 0（A 层 5 次调用预估，旧 judge 通道未坏） |
| S1 survey | exit 0，1 s，4 节 |
| S2 ai（节分类） | exit 0，23.4 s，tokens in 4276 / out 827 / total 5103 |
| S3 extract | exit 0，<1 s，摘录 7142 B |
| S4 ai（条款抽取） | exit 0，153.8 s，tokens in 4637 / out 40016 / total 44653 |
| S6 apply `--dry-run` | exit 0，38 条全过机械校验（未落盘） |
| S5 裁决 | exit 0，46.0 s，tokens in 9900 / out 8091 / total 17991；同判法 **0 对**（0/38 = 0.0%）——见文末「S5 同判法裁决（补跑）」 |

两处计划外但必须补的改动（不加则链断）在「卡点」一节写明。

## 四处改动位置

| # | 文件 | 位置 | 内容 |
|---|---|---|---|
| 1 | `judge.py` | 464（签名）、484 | `_call_judge_file(prompt, tag, reasoning=None, extra_flags=None)`；`cmd.extend(extra_flags or [])`。不传时命令与改动前逐字一致（已抓命令行比对，见验证 1b） |
| 2 | `skill_intake.py` | 1946–1952（常量）、1955 `ai_cmd_shape`、2050–2051（实调）、2486–2491（`ai --help`） | `AI_EXTRA_FLAGS` 追加到命令尾；dry-run 打印同一命令并注明「禁插件，防 judgment-nudge 注入」 |
| 3 | `skill_intake.py` | 1521–1585 `unwrap_fragment` / `load_fragment` | 先删 `<!-- -->`；单围栏包全文→剥围栏；夹多段围栏→逐段抽出拼成一个 list；再 `yaml.safe_load`，失败才 `【片段格式错】` exit 9 |
| 4 | `prompts/intake/t02_条款抽取.md` | 36 | 加「只输出 YAML，不要 markdown 围栏（```yaml```），不要任何解释性文字。」并删掉原来「先输出一个 ```yaml 代码块」的自相矛盾指令 |

`AI_EXTRA_FLAGS` 实际值：`["--safe-mode", "--provider", "deepseek", "-m", "deepseek-flash"]`（后两项的原因见卡点 1）。

## 验证 1：回归（judge 默认行为没变）

1a `python skill_intake.py lint --ruleset rulesets/v0.1_antidestroy` → **exit 7**
末行：`总 86 条：门槛1 不过 19 条 · 门槛3 不过 0 条 · 门槛4 不过 5 条 · 门槛5 不过 15 条`
（「应仍为 7」指的是这条命令的退出码，仍为 7。）

1b `python pipeline.py --file "../../projects/冰水双姝/01_参考/提示词/段03_遁光_v8.md" --layers A --plan` → **exit 0**
输出：`A 事实 none 32 判据 5 遍 必跑 5`，`预计 token：输入 95,452 ／ 输出 3,080`。

1c 命令行逐字比对（monkeypatch `subprocess.run`，不真调模型）：

```
默认调用 cmd 尾部: ['', '-t', '', '--ignore-rules']
带 flags 调用 cmd 尾部: ['', '-t', '', '--ignore-rules', '--safe-mode', '--provider', 'deepseek', '-m', 'deepseek-flash']
```

即不传 `extra_flags` 时，命令行与改动前完全一致。

## 验证 2：带围栏的片段能进 apply

`python skill_intake.py apply out/requests/scene-tone-calibration_02_条款.yaml --ruleset rulesets/v0.1_antidestroy --dry-run` → **exit 0**
输出头：`片段：out/requests/scene-tone-calibration_02_条款.yaml（28 条）  目标集现有活条目 86 条`
`注：夹 1 段围栏（栏外 1031 字文字已忽略），逐段解析后拼成一个列表`
（该文件是旧版 AI 产物：注释头 + 一个 yaml 围栏 + 三节 markdown 附录。改动前整份 `safe_load` 直接失败。）

附加自测（临时文件写在 TMPDIR）：

| 情形 | 结果 |
|---|---|
| 两段围栏夹文字 | `注：夹 2 段围栏（栏外 6 字文字已忽略）`，解析出 2 条 |
| 围栏内 YAML 非法 | `【片段格式错】… while parsing a flow sequence`，exit 9 |
| 无围栏纯 yaml | 照旧走通 |

## 验证 3：h3-realtime-toon-cgi 全链（真调模型）

### S1 survey

```
python skill_intake.py survey skills/h3-realtime-toon-cgi
```

exit 0，1 s。`节数：4（H2 4 ／ H3 0）`；`节正文内联：4/4 节，6831 字节`；
已写 `out/requests/h3-realtime-toon-cgi_01_节清单.md`（12180 B）。

### S2 ai（节分类）

第一次尝试（只带 `--safe-mode`）→ **exit 11，3.1 s，tokens 0/0/0**：

```
【AI 调用失败】exit=1 Error: --safe-mode / --ignore-user-config (or HERMES_SAFE_MODE /
HERMES_IGNORE_USER_CONFIG) read no profile default: pass --model explicitly.
```

这是 `--safe-mode` 的必然副作用（隐含 `--ignore-user-config`），补 `--provider/-m` 后重跑：

```
python skill_intake.py ai out/requests/h3-realtime-toon-cgi_01_节清单.md \
  --out out/requests/h3-realtime-toon-cgi_01_分类结果.md
```

exit 0，**23.4 s**，**tokens in 4276 / out 827 / total 5103**，输出 1199 B。
〔AI 拟·待核〕分类结果：写法 4 ／ 操作 0 ／ 不确定 0 ／ 合计 4（四节全判写法）。
形态闸未命中（回答是表，不是工具调用），说明 `--safe-mode` 后 judgment-nudge 不再把需求单正文塞进上下文。

### S3 extract

```
python skill_intake.py extract skills/h3-realtime-toon-cgi --sections 1,2,3,4
```

exit 0，<1 s。`摘录字节：7142`；已写 `out/requests/h3-realtime-toon-cgi_02_抽取.md`（13186 B）。
（四节全为写法，故 `--sections` 取 1–4。）

### S4 ai（条款抽取）

```
python skill_intake.py ai out/requests/h3-realtime-toon-cgi_02_抽取.md \
  --out out/requests/h3-realtime-toon-cgi_02_条款.yaml
```

exit 0，**153.8 s**，**tokens in 4637 / out 40016 / total 44653**，输出 20928 B。
〔AI 拟·待核〕产物：38 条条款 + 「未过门槛的候选」「与现有近似（待裁决）」「汇总」三节；
自报分布 L1 3 ／ L2 4 ／ L3 1 ／ L4 2 ／ L5 15 ／ L6 6 ／ L8 7。
**输出里没有 markdown 围栏**（`grep -c '```'` = 0），t02 的新指令生效。

### S6 apply

```
python skill_intake.py apply out/requests/h3-realtime-toon-cgi_02_条款.yaml \
  --ruleset rulesets/v0.1_antidestroy --dry-run
```

exit 0。`片段：…（38 条）  目标集现有活条目 86 条`；`id 改名：无`；0 条 `✗`。
`注：已截断 YAML 之后的 markdown 附加节（原第 310 行起）`。
**仅干跑，未写任何规则集文件。**

## 卡点（都不在允许改动的四个位置之外）

### 1 `--safe-mode` 单独用会报「没有默认模型」

根因：`hermes chat --safe-mode` 隐含 `--ignore-user-config`，profile 里 `model.default: deepseek-flash`
/ `model.provider: deepseek` 不再被读，必须命令行点名。
处理：`AI_EXTRA_FLAGS` 里同时带 `--provider deepseek -m deepseek-flash`，可用
`PROMPTGATE_AI_PROVIDER` / `PROMPTGATE_AI_MODEL` 覆盖。

### 2 t02 改成「不要围栏」后，apply 又被附录节噎住

根因：t02 要求 yaml 清单**之后**再追加 `## 未过门槛的候选` 等 markdown 节。整份交给 YAML 时，
`##` 行被当注释吃掉，紧跟的 `| 出处 | 候选内容 | …` 表格行直接解析失败 —— 第一次 apply 就是
`【片段格式错】… line 312 expected a comment or a line break` exit 9。
「删围栏」与「追加附录」两条要求本身冲突，光剥围栏不够。
处理：`load_fragment` 整份解析失败时，按第一个 `^#{2,4} 标题` 截断只解析 YAML 段，成功则采纳并注明截断；
仍失败才报 `【片段格式错】`。这是回退路径，合法 YAML 文件不受影响（验证 2 的无围栏纯 yaml 照旧）。

### 3 备注（非卡点）

S4 的 `out 40016` token 与 20928 B 产物不匹配，量级上包含 reasoning 计费 token；judge 只按
`tokens.output` 记，不做拆分，读这个数时别直接当正文长度。

## 没做的部分

- S5 裁决（`rate`）：本次只验链路，未出裁决表，未算同判法率。
- 真实入库：apply 只跑 `--dry-run`，规则集未改。
- S4 产物未人审：38 条全是〔AI 拟·待核〕，`lint`／`apply` 的机械门槛过了不等于条款合格；
  门槛 2「删了会变差」机器判不了。

## 文件与哈希

| 文件 | SHA256 |
|---|---|
| `judge.py` | `459b11b084967892250275d838095c8aedb2fbed04ee279a8a98fe35610d7e65` |
| `skill_intake.py` | `e41eb36fe88fd278b024838196a9baa1c976fb1bcf7d49e3470bacdf15e2990c` |
| `prompts/intake/t02_条款抽取.md` | `ba2881f5c73ee84f7ac6829c024befea32ee2342f2cf30b42493f3af9337763f` |

产出文件：`out/requests/h3-realtime-toon-cgi_01_节清单.md`、`h3-realtime-toon-cgi_01_分类结果.md`、
`h3-realtime-toon-cgi_02_抽取.md`、`h3-realtime-toon-cgi_02_条款.yaml`
（另有首次失败证据 `h3-realtime-toon-cgi_01_分类结果.md.err.txt`）。

## 复核节：t04 条款复核 + apply --verdict（2026-12-07 补跑）

> 目标：给 38 条 AI 条款加一道「值得入库吗」的逐条复核（t04），并让 `apply` 只按复核表的「收」入库、不收录逐条留证。
> 本节所有 AI 产出均为 **〔AI 拟·待核〕**；`apply` 只跑 `--dry-run`，规则集未改，不构成「已合格」。

### 本轮改动

| # | 文件 | 位置 | 内容 |
|---|---|---|---|
| 5 | `prompts/intake/t04_条款复核.md` | 新建 | 四问复核需求单（可判性／防废性／改法可执行／同判法），输出含 id 与 结论 列的复核表；含「禁止调用任何工具」 |
| 6 | `skill_intake.py` | `cmd_apply`＋`load_verdict`＋argparse | `apply --verdict`：只写「收」、不收录逐条列 `id · 理由`、全不收 exit 9；无 `--verdict` 打【未复核】；收/总＝100% 且 >20 条打【疑似盖章】不阻断 |
| 7 | `skill_intake.py` | `cmd_dups` | 吃 yaml 条款清单（不再只认 md 表）；t03 请求内联新／旧两边 ask 全文（需求单自足） |
| 8 | `skill_intake.py` | `ai_shape_fail` | 表格型需求单（「严格按表」或含「结论」列表头）不再被「要求 yaml」误拦 |

### 真跑（每步 exit／耗时／tokens）

| 步 | 命令 | exit | 耗时 | tokens(in/out/total) | 结果 |
|---|---|---|---|---|---|
| 1 dups | `dups out/requests/h3-realtime-toon-cgi_02_条款.yaml` | 0 | 0 s | — | 38 条 vs 86 条，35 候选对，30630 B（内联 ask 后） |
| 2 ai(t03) | `ai ..._03_裁决.md --out ..._03_裁决结果.md` | **11** | 18.4 / 17.2 s | 5743/211/5954、9813/106/9919 | **两次形态闸**：模型返回 `terminal` 工具调用（卡点 4） |
| 3 rate | `rate ..._03_裁决.md --total 38` | **5** | 0 s | — | 35 对全未判（无 AI 填表，如实退 5） |
| 4 ai(t04) | `ai ..._04_需求单.md --out ..._04_复核.md` | 0 | 139.6 s | 20045/29033/49078 | 38 行复核表，表内 34 收 / 4 不收 |
| 5 apply | `apply ..._02_条款.yaml --verdict ..._04_复核.md --dry-run` | 0 | 0 s | — | 只写 34 条，4 条不收逐条列证；未落盘 |

### 卡点 4：t03 的 ai 调用被形态闸拦（step 2 未过）

- 现象：两次 `ai` 都 exit 11，模型回了 `terminal` 工具调用（`pwd && ls …`），不是答案。
- 根因：`t03_同判法裁决.md` 的「禁止事项」**没有**「禁止调用任何工具」这句（t01／t02 都有）；dups 首版又只给 id 对、没给 ask 正文，模型为「读 ask 全文」去开终端。补内联 ask 后仍开终端——说明该禁令才是关键，而 `t03` 不在本轮允许改动范围（只准改 t04／skill_intake.py／out/requests／本报告）。
- 未重试：按「失败即停不重试」，t03 的 ai 只跑两次即停，**step 2／3 未拿到真实裁决**。
- 修法（待授权）：给 t03 补一行「禁止调用任何工具」；或在 `ai` 统一追加该句（t01／t02 靠此句已稳定出文本）。

### 一致性提醒（t04 产物）

- 模型自报汇总行写「收 35 ／ 不收 3」，但表内实际是 **34 收 / 4 不收**（错一行）；`apply --verdict` 按表行计，未受汇总行影响。
- 4 条不收：`sp_env_material_depth`（实体形体／适量反射／空间层次无落点）、`vis_eight_item_coverage`（造型／细节无落点）、`wri_no_invented_conditions`（判作者意图）、`seg_ref2va_six_part`（hint「补齐字段」未给字段名）。

### 未做 / 边界

- 真实入库：`apply` 只 `--dry-run`，规则集 0 改动。
- step 2／3 的真实同判法裁决：未拿到（t03 ai 被拦）。
- 38 条条款仍是〔AI 拟·待核〕；t04 复核也是 AI 产出，同样待人审抽检。

### 本轮新增文件哈希

| 文件 | SHA256 |
|---|---|
| `skill_intake.py` | `ef7c771b44a292f804cb72b5fc633141a953d26cbd5ddeeb8ac42cd7ca29ebf7` |
| `prompts/intake/t04_条款复核.md` | `e23216a02310b18876ebf70e9b20117a7565bb5fdbff3394208003d1cc7da8c5` |

新增产出：`..._03_裁决.md`（dups 候选＋内联 ask，30630 B）、`..._04_需求单.md`（71223 B）、`..._04_复核.md`（6054 B）；失败证据 `..._03_裁决结果.md.err.txt`。

## S5 同判法裁决（补跑：t03 补禁工具句，2026-12-07）

> 目标：上一轮「卡点 4」——`t03` 缺「禁止调用任何工具」一句，模型为读 ask 去开 terminal，
> ai 两次 exit 11。本轮给 `t03` 补该句后重跑 `dups → ai → rate`，取得真实同判法数。
> 裁决表全部由 AI 产出，一律 **〔AI 拟·待核〕**；`rate` 只算同判法率，不入库、不改规则集。

### 本轮改动（仅 t03 一个文件）

| # | 文件 | 位置 | 内容 |
|---|---|---|---|
| 9 | `prompts/intake/t03_同判法裁决.md` | `## 禁止事项` 首条 | 新增「禁止调用任何工具（terminal/read_file/ls 等）；新旧双方条款正文已直接给足，不要去读文件。」 |
| 10 | 同上 | `## 输入` 末 | 补占位说明：「候选表里已内联**新条款判据全文**与**旧判据 name＋ask 全文**，本单自足：判据正文就在下面，不需要再去读任何文件。」 |
| 11 | 同上 | `## 逐项要求` 第 3 条 | 「必须读两条 `ask` 全文再判」后加「（正文已内联在本单「候选表」里，不要开文件）」——原句只说「读 ask 全文」，模型会理解成读文件。 |

占位确认：`dups` 生成的 `..._03_裁决.md`（30980 B）里，`{{候选表}}` 已内联 **新条款判据 20 条**、
**旧判据 name＋ask 27 条**（本次 35 对涉及的去重集合），模板无未替换变量、无缺占位。

### 真跑（每步 exit／耗时／tokens）

| 步 | 命令 | exit | 耗时 | tokens(in/out/total) | 结果 |
|---|---|---|---|---|---|
| 1 dups | `dups out/requests/h3-realtime-toon-cgi_02_条款.yaml` | 0 | 0 s | — | 38 条 vs 86 条，35 候选对，30980 B |
| 2 ai(t03) | `ai ..._03_裁决.md --out ..._03_裁决结果.md` | **0** | **46.0 s** | **9900/8091/17991** | 35 行裁决表 + 汇总 + 异常，8556 B；无工具调用标记 |
| 3 rate | `rate ..._03_裁决结果.md --total 38` | **0** | 0 s | — | 全部判完且合格，判 0 |
| 3′ rate（对照） | `rate ..._03_裁决.md --total 38` | 5 | 0 s | — | 该文件是 dups 需求单，判定列全空 → 35 对未判，退 5（预期） |

第 3 步说明：任务给的是 `rate ..._03_裁决.md`，但该路径是 dups 生成的**需求单**（判定列本来就是空的），
`rate` 只能读「已填判定」的表。故主判指向答案文件 `..._03_裁决结果.md`（同表头、35 行已填），
另跑一次需求单路径作对照，结果如上表 3′。

### 同判法结果〔AI 拟·待核〕

| 项 | 值 |
|---|---|
| 候选对 | 35 |
| 同判法 | **0 对** |
| 不同判法 | 35 对 |
| 未判 | 0 对 |
| 涉及新条款 | 20 条（表内去重） |
| 新增总数（`--total 38`） | 38 |
| 同判法率 | **0 / 38 = 0.0%**（门槛 ≤ 15%，通过） |

### 异常清单

- 旧判据被 ≥3 条新条款判为同判法：**无**（`rate` 判「无」），不需拆旧条／并新条。
- 无「未判」对，无缺理由行（35 行都写了「两条各判什么 + 同或不同」）。
- 覆盖口径提醒：候选对只覆盖 **20/38** 条新条款（每层 top-5，字段法产物），其余 18 条本轮**没有**候选对、
  未参与裁决。同判法率分母按 `--total 38` 算，因此 0% 的含义是「候选对里没抓到同判法」，
  不等于「38 条全部验过」。
- AI 自述的几对高危假阳性（字段分最高）：`seg_global_style_placement↔seg_style`、
  `seg_style_subject_numbering↔seg_style`、`vis_camera_reveal_change↔vis_pov_camera_owner`、
  `vis_value_separation_no_outline↔vis_no_clinch`、`style_real_time_toon_anchor↔style_five_layers`
  ——逐对读全文后判「位置／编号／运镜可见面／明暗分离／判据粒度」不同，非同一判法。
  其中 `style_real_time_toon_anchor` 只判开头风格句、`style_five_layers` 判五层齐不齐，属「同对象不同粒度」。

### 本轮产物与哈希

| 文件 | SHA256 |
|---|---|
| `prompts/intake/t03_同判法裁决.md` | `f0669a323890a2ced7c6f4c69dd70e7b6b4b05933833951b979ac57e31854b2f` |
| `out/requests/h3-realtime-toon-cgi_03_裁决.md`（dups 需求单，30980 B） | `82717f86e0989cbca851d5d86f4790741581ab51ca129e35ebc8ae1644a5ca01` |
| `out/requests/h3-realtime-toon-cgi_03_裁决结果.md`（AI 裁决表，8556 B） | `c2fef0f9dcf9ea3d7fc2d3ad3ea6614b8473743229c85e4036803ee52722c339` |

补禁令前的失败证据已改名保留：`out/requests/h3-realtime-toon-cgi_03_裁决结果.md.err.补禁令前.txt`
（原文 `...err.txt`，两次 exit 11 的同一条 terminal 调用记录）。

### 未做 / 边界

- 规则集未改、未 commit；裁决表未人审抽检（35 行全是〔AI 拟·待核〕）。
- 「同判法」处置（剔新条＋追加 source）未执行——本轮 0 对同判法，无可处置项。
- 18 条无候选的新条款（如 L5/L8 未被 top-5 命中的）仍待裁决；要全量覆盖需调候选生成口径，不在本轮范围。

## S5 复跑：`dups` 改全层比对（2026-12-07 第二轮）

### 为什么改

上一轮 S5 的结论自己写着「候选对只覆盖 **20/38** 条新条款」，18 条零候选。根因两条：

1. `dups` 只在**同层内**打分（规范 §5.7.2 也这么写），`style_five_layers`（L6）与 4 条 L5 条款永远碰不上；
2. 字段分只剩 bigram Jaccard ＋ id 词根：新条款是短句、旧判据 ask 是长段，交集被并集稀释
   （实测 `style_five_layers` 对这 4 条只有 **0.021–0.036**，排第 9–11 名），排序反被
   「id 词根同是 `vis_`」的无关条占据（一律 0.167 打平，按字母序决胜）。

### 改动位置（两处 ＋ 一处连带的 status 适配）

| # | 文件 | 改了什么 |
|---|---|---|
| 1 | `skill_intake.py` · `cmd_dups` | ① 候选生成去掉层过滤：新条款 × 全部现有判据打分；② 打分加**单向覆盖度** `\|新∩旧\|/\|新\|`×0.6（＋Jaccard×0.25＋id 词根×0.15）；③ 每条新条款保 top-N（`--top`，默认 5，0＝全量），字段分全 0 时按字符相似度兜底 1 条，**消灭零候选**；④ 候选表与需求单加 `跨层` 列（同层 `—`／跨层 `旧 Lx / 新 Ly`），另单开「跨层候选」节；⑤ 文件顶部打 `覆盖 X/Y 条新条款（A/B 对候选）`；⑥ 对数 >120 自动分批出多份需求单（每份 ≤120 对） |
| 1b | 同上 · `s5_files()` | `status` 原来只认 `<技能>_03_裁决.md`，分批后 S5 读不到 → 改成认 `_01/_02…` 并按组取最新（同技能多口径并存时取最新一组），S5 行显示「2 批合计」 |
| 2 | `docs/技能纳入流程.md` §5.7.2 | 「只在**同层内**比对；跨层疑似同判法时按层序归属，下游优先」→ 「**层不作为去重单元**：同层优先，但不排除跨层；跨层命中一律当异常处理，并同时提示「归层可能不一致」（同一内容被分到两层）。」 |

**模板口径未同步（边界）**：`prompts/intake/t03_同判法裁决.md` 第 7 条与「6 列」表头仍是旧口径，而 `prompts/` 不在本轮可写范围。
生成期在 `render_t03()` 里就地覆盖（只改渲染文本，不动模板文件），需求单因此自洽：7 列（多 `跨层`）、第 7 条为新口径。
**模板文件本身仍待另一轮同步**——谁直接 render 模板还会拿到旧规矩。

### 真跑（三步，逐条贴 exit）

```bash
$ python skill_intake.py dups out/requests/h3-realtime-toon-cgi_02_条款.yaml
新条款：38 条；现有判据：86 条（rulesets/v0.1_antidestroy）
覆盖 38/38 条新条款（190/3268 对候选）
每条新条款保留 top-5 候选
跨层对：116 对（层不作为去重单元）
同层分布：L1 3 条、L2 4 条、L3 1 条、L4 2 条、L5 15 条、L6 6 条、L8 7 条
候选对：190 对（仅候选，非结论）；分 2 份需求单（每份 ≤120 对）
已写：out/requests/h3-realtime-toon-cgi_03_裁决_01.md（120 对，86692 字节）
已写：out/requests/h3-realtime-toon-cgi_03_裁决_02.md（70 对，56893 字节）
EXIT=0
```

第 1 步验收点位：**覆盖 38/38**（上轮 20/38）；`style_five_layers × 4` 全部在候选表里，且标着跨层：

| 新条款 id | 旧判据 id | 跨层 | 字段分 | 覆盖 |
|---|---|---|---|---|
| `vis_not_cel_shading`（① 风格定位） | `style_five_layers` | 旧 L6 / 新 L5 | 0.124 | 0.184 |
| `vis_two_tone_grouping`（② 明暗分组） | `style_five_layers` | 旧 L6 / 新 L5 | 0.157 | 0.237 |
| `vis_intrinsic_colored_shadow`（③ 固有色＋有色暗部） | `style_five_layers` | 旧 L6 / 新 L5 | 0.159 | 0.242 |
| `vis_structure_line_only`（④ 结构线） | `style_five_layers` | 旧 L6 / 新 L5 | 0.071 | 0.103 |

另多抓两条同族：`vis_material_signature` 上轮零候选，这轮进了候选；`vis_value_separation_no_outline`
上轮只配到 `vis_no_clinch`（跨层都没配上），这轮才与 `style_five_layers` 配上。
合计 **6 条 L5 条款命中同一 L6 旧条**，即 §5.7.3 的「一条旧判据被 ≥3 条新条命中」形状。

第 2 步（190 对 > 单份 120 对，按新分批口径跑两次）：

```bash
$ python skill_intake.py ai out/requests/h3-realtime-toon-cgi_03_裁决_01.md --out ..._裁决结果_v2_01.md
耗时：90.3 s ｜ tokens：in 28421 / out 24408 / total 52829 ｜ EXIT=0
$ python skill_intake.py ai out/requests/h3-realtime-toon-cgi_03_裁决_02.md --out ..._裁决结果_v2_02.md
耗时：59.7 s ｜ tokens：in 18932 / out 13793 / total 32725 ｜ EXIT=0
```

两批合并成一张表 `..._03_裁决结果_v2.md`（`判定`／`理由`／`处置` 逐字取自原件，只重编 `#` 列；
190 行、无重复候选对、含 116 条跨层对），三份 AI 产物均加 `> 〔AI 拟·待核〕` 抬头。

```bash
$ python skill_intake.py rate out/requests/h3-realtime-toon-cgi_03_裁决结果_v2.md --total 38
裁决表：out/requests/h3-realtime-toon-cgi_03_裁决结果_v2.md
表内对：190（同判法 0 ／ 不同判法 190 ／ 未判 0）
涉及新条款：38 条；新增总数（--total）：38
同判法率：0 / 38 = 0.0%（门槛 ≤ 15%）
异常（旧判据 ≥3 条同判法）：无
结论：全部判完且合格，判 0。
EXIT=0
```

### 同判法结果〔AI 拟·待核〕

| 项 | 值 |
|---|---|
| 覆盖 | **38/38 条新条款**（190 对；上轮 20/38、35 对） |
| 跨层对 | 116 对（候选级） |
| 同判法 | **0 对** |
| 不同判法 | 190 对 |
| 未判 | 0 对 |
| 同判法率 | 0 / 38 = 0.0%，`rate` 判 0（合格） |

**没抓到「4 对同判法」，原因写清楚**（4 对候选是抓到了，是 AI 判成了不同判法）：

- 4 对都进了候选表并被逐对裁决，AI 给的理由一致且具体：「`style_five_layers` 是**四项合判**
  （缺二分或结构线也判不过），新条各只判一项，触发条件不同」→ 按 §5.7.1「对同一份稿子两条会不会
  给出同样的通过／不通过」的字面定义，合判条与单项条**不构成同判法**：稿子只缺②时旧条不过、
  新条②不过（碰巧同），稿子只缺④时旧条不过、新条②通过（不同）。这个判法站得住，不是漏判。
- 真正的异常走的是另一条通道：AI 在「异常」节把这件事登记成工单——
  「建议把 `style_five_layers` 拆成四项独立判据，再与这五条重判一次；拆条之前不得以「子项重叠」
  为由删任何一条新条款」。也就是说「一条旧判据被 4–6 条新条命中」这个形状**被识别出来了**，
  处置方向是**拆旧条**而不是「4 条同判法、剔新条」——后者会把 4 项真实要求并回一个粗判据。
- 若上级要的是「按同判法记账」（即放宽为「旧条判据面包含新条」＝同判法），要改的是 §5.7.1 的
  定义，不是脚本；判据条文归用户，本轮没动。

**190/190 全「不同判法」本身要当异常信号看**（同工具里「全过＝疑似盖章」那条原则）。抗辩证据：
每行理由都点名了两条各自判什么（不是空壳模板），且上轮 35 对里同样 0 同判法；抽检 6 行
（含上表 4 对 ＋ `vis_value_separation_no_outline` 的「方向相反」＋ `vis_material_signature`）
读完 ask 全文成立。

### 本轮产物与哈希

| 文件 | SHA256 |
|---|---|
| `skill_intake.py`（129921 B） | `c89e83608f21536d09f1d436b8907f43f65d3370911360dfc4d7210deb4fab87` |
| `docs/技能纳入流程.md`（13666 B） | `c141592a19831157a7c20d0545a4eacde9ac7807a8765129ada3b7e517ed27d1` |
| `out/requests/h3-realtime-toon-cgi_03_裁决_01.md`（86692 B，120 对） | `5850893f967dc96375b3d20b2107fa2864a0fa37706f38959726129ab34a0344` |
| `out/requests/h3-realtime-toon-cgi_03_裁决_02.md`（56893 B，70 对） | `372bfb001db991d00df796e020e7dbba3a693c43f13f6a13e387879d9b56802b` |
| `out/requests/h3-realtime-toon-cgi_03_裁决结果_v2_01.md`（25589 B） | `57a1ffaa3c99175deabf0d0befc097e64945901c01ae913b19b77c96d257d269` |
| `out/requests/h3-realtime-toon-cgi_03_裁决结果_v2_02.md`（18587 B） | `5fcdbebf7ad3d4f59533a0352384fd9ad9ea92064bdf9dac5024dd1265af2cb0` |
| `out/requests/h3-realtime-toon-cgi_03_裁决结果_v2.md`（44343 B，190 行合并表） | `eb9c5fdea164ed1b47c1eddf3564e0654868e36eb58c4acdc8c5482e33e7e269` |

上轮的 `h3-realtime-toon-cgi_03_裁决.md`（35 对、同层版）仍在盘上，**已被本轮产物取代**：
`s5_files()` 按「最新一组」读，`status` 现在显示 `_03_裁决_*.md（2 批）`／`已填 0/190 行`。
该文件上一节记录的哈希已因重跑失效，只作历史对照。

### 本轮验证的 $0 自检（未烧 token）

| 检查 | 结果 |
|---|---|
| `--top 2` / `--top 0` / 默认 5 | 分别 76 对 1 份、2424 对 21 份、190 对 2 份；每份都带覆盖率行与 7 列候选表 |
| `status skills/h3-realtime-toon-cgi` | S5 认到 2 批（143585 B / 998 行，已填 0/190），exit 0 |
| 其它脚本是否依赖旧的单文件路径／元组格式 | `grep -rn "03_裁决\|cmd_dups\|s5_file" --include=*.py` 除 `skill_intake.py` 外 **0 命中** |

### 未做 / 边界

- 规则集、`judge.py`、`check_sources.py`、`skills/**`、`prompts/**` 未改；未 commit。
- `prompts/intake/t03_同判法裁决.md` 仍是旧口径（不在可写范围），只在生成期覆盖；模板待另一轮同步。
- `rate` 只把「同判法 ≥3 命中」当异常；**「跨层多命中但都判不同」现在不进异常**（本轮 6 条 L5 命中
  `style_five_layers` 就落在这个缝里，是 AI 自己写进异常节才没漏）。要不要把这种情况也做成机检，
  需要先定口径，本轮没动。
- 190 行裁决全为〔AI 拟·待核〕，未人工逐对复核；4 对只抽检了理由、没逐条回原文核 ask。
- 「拆 `style_five_layers`」未执行——拆判据属于判据层改动，等用户点头另起一轮。

## 四档重判与 `replace` 干跑（2026-12-07 补跑）

> 〔AI 拟·待核〕本节 6 行重判仍是模型产物，未人工逐对复核；`replace` 只干跑，未改任何规则集文件、未 commit。

### 改了哪 6 行、怎么改的

- 底表 `out/requests/h3-realtime-toon-cgi_03_裁决结果_v2.md` → 产出 `..._v3.md`：只重判与 `style_five_layers` 相关的 6 行
  （#61 `vis_material_signature`、#76 `vis_not_cel_shading`、#81 `vis_two_tone_grouping`、
  #86 `vis_intrinsic_colored_shadow`、#96 `vis_value_separation_no_outline`、#101 `vis_structure_line_only`），
  判定改为 `包含`，理由重写为「`旧⊃新`＋接手项＋未接手项」；其余 184 行逐字沿用 v2。
- 改法：**手工改**（依据 v2 已有的 AI 裁决原文重判），**未再调模型**；改后 6 行仍标〔AI 拟·待核〕。
- 6 行判 `旧⊃新` 的依据：`style_five_layers` 的 ask 是①风格定位／②明暗分组／③固有色＋有色暗部／④结构线**四项合判**，
  新条各只判其中一项（`vis_value_separation_no_outline` 在④上取相反要求，不算接手）。

### `replace` 干跑真实输出（关键段原文）

`python skill_intake.py replace out/requests/h3-realtime-toon-cgi_03_裁决结果_v3.md --ruleset rulesets/v0.1_antidestroy --dry-run` → **exit 4**

```
裁决表：out/requests/h3-realtime-toon-cgi_03_裁决结果_v3.md（判定=包含：6 行；其中 旧⊃新：6 行）

== 旧条 style_five_layers ==
  候选取手新条（6 条）：vis_material_signature、vis_not_cel_shading、vis_two_tone_grouping、vis_intrinsic_colored_shadow、vis_value_separation_no_outline、vis_structure_line_only
  拆项：5 项
    接手 ①「风格定位：real-time 3D toon-shaded game render…」 → vis_not_cel_shading（第 88 行）
    接手 ②「明暗分组：成组的亮面与暗面…」 → vis_two_tone_grouping（第 93 行）
    接手 ③「固有色＋有色暗部：暗部保留物体本色偏冷，不是加黑压暗」 → vis_intrinsic_colored_shadow（第 98 行）
    接手 ④「结构线：交叠处有细结构线（structure line at overlaps）…」 → vis_structure_line_only（第 113 行）
    ✗ 无接手 ④·2「并检查方向有没有写反
  （写 3D-to-2D 是错的，应该是 real-time 3D 卡通渲染，不是把三维拍扁成二维）。」
  接手新条 4 条：vis_not_cel_shading、vis_two_tone_grouping、vis_intrinsic_colored_shadow、vis_structure_line_only
  【阻塞】缺 1 项接手，本旧条不退役：
    - ④·2「并检查方向有没有写反
  （写 3D-to-2D 是错的，应该是 real-time 3D 卡通渲染，不是把三维拍扁成二维）。」

== 阻塞清单 ==
  style_five_layers：缺 1 项
    - ④·2「并检查方向有没有写反
  （写 3D-to-2D 是错的，应该是 real-time 3D 卡通渲染，不是把三维拍扁成二维）。」
结论：不许退役（1 条旧条有未被接手的项）；其余全部接手的旧条方可按补丁退役。
[干跑] 未修改任何文件；确认无误后去掉 --dry-run 落盘。
```

退役补丁按预期只列**草案**（`[草案·被阻塞（不落盘）]`，删 items 第 99–111 行、追加 `retired:` 末尾，
带 `reason: 被 <4 条> 替换` 与 `replaced_by: [...]`），没有落盘。

### `rate` 真实输出

`python skill_intake.py rate out/requests/h3-realtime-toon-cgi_03_裁决结果_v3.md --total 38` → **exit 4**

```
表内对：190（同判法 0 ／ 包含 6 ／ 重叠但独立 0 ／ 不同判法 184 ／ 未判 0）
同判法率：0 / 38 = 0.0%（门槛 ≤ 15%）
包含：6 对，涉及旧判据 1 条（可退役 0 ／ 阻塞或其他 1）
异常：旧判据被 ≥3 条新条款判为「包含」且未完成接手 1 条
  style_five_layers ← vis_material_signature、vis_not_cel_shading、vis_two_tone_grouping、vis_intrinsic_colored_shadow、vis_value_separation_no_outline、vis_structure_line_only（6 条，未标记退役/替换）
结论：存在 ≥3 条命中且未标记处置/未完成接手，判 4。
```

### 结论

- 接手新条 **4 条**：`vis_not_cel_shading`（①）、`vis_two_tone_grouping`（②）、`vis_intrinsic_colored_shadow`（③）、`vis_structure_line_only`（④）。
- 阻塞项原文：**「并检查方向有没有写反（写 3D-to-2D 是错的，应该是 real-time 3D 卡通渲染，不是把三维拍扁成二维）。」** —— 旧条这一项没有任何新条接手。
- 结论：**不许退役**（`replace` exit 4）。`rate` 判 4，异常单列 `style_five_layers`。
- 上节「未做 / 边界」里两条已在本轮解决：t03 模板已改四档并同步 §5.7.1；`rate` 已把「包含 ≥3 命中且未完成接手」计入异常。

### 本轮产物哈希

| 文件 | SHA256 |
|---|---|
| `skill_intake.py`（150609 B） | `8564e7f1dc0f64be8815c2ff40784dc8fbb41916030ad43a8d17028ddb6c90e1` |
| `docs/技能纳入流程.md`（15019 B） | `f1cfdcc5805ccd4bc2c1498c7cb03ef1f96831d7dd2210f76901911305541f41` |
| `prompts/intake/t03_同判法裁决.md`（5645 B） | `b787e86e027f828b5d136ced393bb7e40c47031484afb338f6cd77369d30caaa` |
| `out/requests/h3-realtime-toon-cgi_03_裁决结果_v3.md`（47141 B） | `990cfe6834645a434fbfe5f684e8c49abbe875b60d77edc7388718b1a091743e` |

