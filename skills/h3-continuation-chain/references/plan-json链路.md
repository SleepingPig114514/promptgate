# MiniMax H3 Context-Loop 计划链（plan JSON）

社区包 `ethanfel/ComfyUI-MiniMaxH3-Context-Loop`（registry `comfyui-minimaxh3-contex-loop`，拼写少一个 t）提供的多镜编排路线，与二采/hybrid 两条线并存。

## 节点链

```
MiniMaxH3GenerationProfile.chain_policy ─┐
                                        ├─▶ MiniMaxH3ChainPlanModern ──plan──▶ Preflight ──▶ LoopStart ──▶ Current ──▶ 采样
PrimitiveStringMultiline ─plan_json_input┘
```

`chain_policy` 是 PlanModern 的**必填**输入，纯文本链路也必须接 GenerationProfile（它是纯参数节点，不加载模型）。`Preflight` 的必填输入只有 `plan`。

## plan 结构

```json
{
  "prompt_prefix": "string 或 string[]",
  "defaults": {"duration_seconds": 10, "steps": 10},
  "shots": [{"id": "sh_01", "prompt": "string 或 string[]", "length": 243, "steps": 10,
             "context_length": 0, "seed": 0}]
}
```

- `prompt_prefix` 自动拼在每镜 prompt 前，中间**一个空行**；`global_prompt` 是它的别名。
- `shots[].prompt` 用数组时按 `\n` join，元素写 `""` 产生空行 —— 六段式（subject_definitions / summary / retention_analysis / detailed_description / overall_soundscape / non_diegetic_music）就按这个写。
- `length` 必须 5–3592 且 **`length % 17 == 5`**（24fps 网格：5/22/39/56/73…）。`duration_seconds` 会被向上取整到网格；两者同时存在时 `length` 赢。
- 顶层未知字段（`version` / `title` / `logline` / `target_seconds`）**不报错、直接忽略**，外部脚本产的 JSON 可以原样喂进去，不必清洗。
- `shots` 数量 1–128。

## 交付帧数怎么算

首镜全额交付，后续每镜扣掉 `context_length` 帧接缝。实测 243+260+260 = 763 原始帧 → 719 交付帧 = 29.958s。写计划时先按这个公式算出交付时长，再和 `target_seconds` 对账；差了就是帧数没按网格取。

## 切镜处必须 `context_length: 0`

`context_length` 默认沿用节点值（常见 22）。它在切镜处是**负资产**：模型拿上一段尾帧当上下文锚，而新段已是另一个机位，锚和目标画面不同构，出来必然跳变或身份漂移。

判据：**机位/景别连续 → 保留 22；硬切换机位 → 设 0**，外观一致性改由 `<Picture N>` 参考图承担。段内用 `[Shot 1]`→`[Shot 2]` 切镜不受影响（那本来就在同一段里）。

## `start_clip > 1` 不是预览开关

它走的是中断恢复语义：加载并校验第 N−1 镜的**真实 checkpoint**。没生成过就直接报

```
H3 preflight error: ... resume_predecessor_invalid: Predecessor scene N metadata is missing.
```

`verify_resume_history=False` 也绕不过（它校验的是文件在不在）。`scene_range: 3` 同样触发这条。**纯文本链路只能预览第 1 镜的提示词。**

## 逐镜看提示词：用 ScenePromptEditor，不要用 LoopStart

`MiniMaxH3ChainScenePromptEditor` 是前端组件（包内 `web/h3_chain_scene_prompt_editor.js`），接上 `PlanModern.plan` 就能用：不需执行、不占显存、`Alt+←/→` 翻镜，改的是上游 Plan 的 `shots[n].prompt`（双向同步）。

它显示的是**镜自己那段**，不含 prefix。要看含 prefix 的完整文本，只能用 `LoopStart(start_clip=1) → Current.prompt`（slot 4，第 5 个输出）—— 那一镜必须是首镜。

## 纯文本校验台（不加载模型）

```
PrimitiveStringMultiline(plan JSON)
  └─▶ PlanModern.plan_json_input
GenerationProfile ─▶ PlanModern.chain_policy
PlanModern.summary / clip_count ─▶ PreviewAny
```

几秒出结果，形如 `3 clips; 719 delivered frames (29.958s) at 1152x640; context=22/guide; blend=0; ...`。改完 JSON 先在这里对账，再接到完整生成图。

## UI 工作流 JSON 落盘前的自检

程序化拼 UI 格式（`nodes` + `links`）比手写可靠，但必须自检三项：

1. 每个 `node.type` 都在 `/object_info` 里；
2. 每条 link 的 `[id, origin, origin_slot, target, target_slot, type]` 两端节点存在；
3. **双向一致**：源节点 `outputs[slot].links` 含该 id，目标节点 `inputs[slot].link` 等于该 id。

只查单向会漏——前端加载时不报错，提交时才说「Required input is missing」，排查方向全错。

验证跑得通：把同构图写成 API 格式 POST 到 `/prompt`，轮询 `/history/<id>` 看 `status.status_str` 与 `outputs`。比在 UI 里点运行快，也不需要人盯着。

## 环境依赖：Manager 装包失败是代理问题

ComfyUI 的 Python 进程不读 git 的全局代理配置，也不读系统代理环境变量（除非进程 env 里有）。表现：Manager 日志 `Cannot connect to comfyregistry.` + `Due to a network error, switching to local mode.`，在线装包必然失败，退到本地缓存后看不到新包。

修法：在托盘启动服务的 `subprocess.Popen(env=...)` 之前探测本机代理端口（如 7897）通不通，通就把 `HTTP_PROXY`/`HTTPS_PROXY` 注入 env，并设 `NO_PROXY=127.0.0.1,localhost,::1` 保住回环。不要设系统级环境变量（会影响浏览器等所有程序）。改完日志里应出现注入行，且重启后不再报 `Cannot connect`。
