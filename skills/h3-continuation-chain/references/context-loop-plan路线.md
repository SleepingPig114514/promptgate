# Context-Loop 包：plan JSON 驱动的多段出片

社区包 `ethanfel/ComfyUI-MiniMaxH3-Context-Loop`（Registry id `comfyui-minimaxh3-contex-loop`，注意官方拼写少一个 t）。与 `H3ContinuousStart/Continue` 那条线并列的第三条路线：**一份 plan JSON 描述整场的所有镜，节点按镜迭代**。

## 节点链

```
MiniMaxH3GenerationProfile ──chain_policy──▶ MiniMaxH3ChainPlanModern
PrimitiveStringMultiline ──plan_json_input──▶   ↑
                                            plan
                                    LoopStart ──state──▶ Current ──prompt(slot 4)──▶ 生成节点
                                                                  └─▶ ChainContext → LoopEnd → ChainAssemble
```

`chain_policy` 是 **required**，必须接 `GenerationProfile`（或 `AdvancedPolicy`），不能空跑。

## plan_json 格式与三条校验

```json
{
  "prompt_prefix": "全片共享的风格/身份/场景/光，可写字符串或行数组",
  "defaults": { "duration_seconds": 10, "steps": 10 },
  "shots": [
    { "id": "sh_01", "prompt": ["第一行", "", "第二段"], "length": 243, "steps": 10 }
  ]
}
```

| 规则 | 判据 |
|---|---|
| 帧数网格 | `length` ∈ 5–3592 且 **`length % 17 == 5`**；写 250 直接报错，改成 243 或 260 |
| prompt 可写数组 | 数组按真实换行拼接，`""` 控制空行；prefix 由解析器自动拼在前面，不要自己重复 |
| 未知字段不报错 | `version` / `title` / `logline` 等会被忽略，所以外部给的 JSON 往往**不用转换就能直接吃** |
| 秒数写法 | `duration_seconds` 与 `length` 同时存在时 **`length` 赢**；要精确控帧只用 length |

`prompt_prefix` 的等价别名是 `global_prompt`；顶层 `duration_seconds` / `steps` 会被搬进 `defaults`。

## 切镜与续接：`context_length: 0`

H3 续接拿上一段尾帧当上下文锚。**切点处机位变了，尾帧就不能当参考**（上一段是正面、下一段要画侧面，模型只能硬融 → 跳变/身份漂移）。

判据表：

| 段边界情况 | 写法 |
|---|---|
| 同一机位、同一镜头延续 | 用默认 `context_length`（如 22），靠尾帧接 |
| **切镜**（正反打、景别跳变、换空间） | 该镜写 `"context_length": 0`，关掉继承，外观只靠 `<Picture N>` 锁 |
| 段内切镜 | 同一 shot 里用 `[Shot 1]` `[Shot 2]` 标记，不影响段间续接 |

代价：`context_length: 0` 的段之间运动不连续——那是切镜，本来就该断，不是缺陷。

## `start_clip > 1` 是中断恢复，不是预览第 N 镜

`LoopStart` 的 `start_clip` 写 2、3 会报：

```
H3 preflight error: resume_predecessor_invalid: Predecessor scene 1 metadata is missing.
Trigger: Scene 1 "sh_01": resume_history=invalid (saved checkpoint lineage)
```

因为它的语义是「从第 N 镜继续渲染」：**必须前一镜真实生成过、留下 checkpoint**，再做 lineage 校验。`verify_resume_history: false` 也绕不过（查的是文件本身在不在），`scene_range: 3` 同样走这条路。

⇒ 纯文本链路只能预览**第 1 镜**。要看其余镜的提示词，用 `MiniMaxH3ChainScenePromptEditor`（前端组件，方向键 `Alt+←/→` 切镜，双向同步 `shots[n].prompt`，不需要执行、不占显存）。

## Current 的输出槽位（接错只显示一个短字符串）

`MiniMaxH3ChainCurrent` 有 15 个输出，**`prompt` 是第 5 个（slot 4）**：

```
0 state | 1 clip_index | 2 clip_count | 3 shot_id | 4 prompt | 5 noise_seed | 6 length | 7 steps | ...
```

接到 slot 3 只会得到 `sh_01` 这种短串——那是 `shot_id`，不是提示词。

## 纯文本校验台（不加载模型）

改完 plan JSON 先跑这条链，几秒出统计，不用等模型：

```
PrimitiveStringMultiline(JSON) ─▶ PlanModern.plan_json_input
GenerationProfile ─▶ PlanModern.chain_policy
PlanModern.summary ─▶ PreviewAny       # "3 clips; 719 delivered frames (29.958s) at 1152x640; ..."
PlanModern.clip_count ─▶ PreviewAny
```

API 提交同形即可（`PreviewAny` 是 output_node）。`summary` 里的 `delivered frames` 已扣接缝：首镜全交付、其后每镜扣 22 帧。

## 缺节点排查

```bash
curl -s --noproxy '*' http://127.0.0.1:8188/object_info -o objinfo.json
```

- 拿工作流 `nodes[].type` 的集合与 `/object_info` 的键求差 → 缺哪些节点。
- **`Note` 不算缺**：它是前端内置节点，不注册到 `/object_info`。
- 查来源包不用猜：工作流每个节点带 `properties.cnr_id` / `aux_id`（ComfyUI Registry 名 + GitHub 路径）。
- ComfyUI-Manager 拉不到列表的典型日志是 `Cannot connect to comfyregistry.` + `Due to a network error, switching to local mode.`——先确认能否直连 `github.com` / `raw.githubusercontent.com`，再用 git clone 直装；Manager 的本地模式只有旧列表，装不到新包。
