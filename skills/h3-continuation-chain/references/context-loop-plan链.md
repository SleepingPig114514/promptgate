# Context-Loop plan 链（ethanfel/ComfyUI-MiniMaxH3-Context-Loop）

plan JSON 驱动多场景递归出片：一个采样体复用，逐场景生成、可审核、可断点续跑、最后拼接。与「首段 + 续段」两条线并列，是第三条线。

节点顺序：`PlanModern` → `Preflight` → `LoopStart` → `Current` → `Context` → … → `SegmentSave` → `Review` → `LoopEnd` → `Assemble`。

## plan_json 格式（PlanModern 吃这个）

- 顶层：`prompt_prefix`（自动拼到每镜开头，空一行）、`defaults.{duration_seconds,steps}`、`shots[]`
- shot：`id` / `prompt`（string 或 string[]，数组按行拼接，`""` 表示空行）/ `length` 或 `frames` / `steps` / `seed`
- **`length` 必须 `% 17 == 5` 且在 5–3592**。写 250 直接报错，改 243 或 260
- 未知顶层字段（version/title/logline/target_seconds 之类）被静默忽略，不报错 —— 不要为了"清理"去删它们
- `plan_json_input` 连线非空时覆盖节点上的 `plan_json` widget

## 交付帧数算法

首镜全交，之后每镜扣 22 帧接缝：`交付 = Σlength − 22×(n−1)`。

例：243+260+260 = 763 帧 raw → 763−44 = **719 帧 = 29.958 s**。PlanModern 的 `summary` 输出这串数字，核对用户给的 `estimated_delivered_seconds` 最快 —— 对得上说明 length 已经是按 H3 规则算过的。

## start_clip 陷阱（最容易踩）

`start_clip > 1` 是**中断恢复**语义，不是「预览第 N 镜」：它会加载并校验第 N−1 镜的 checkpoint。纯文本链路（从没真生成过任何一镜）改 2/3 必报：

```
resume_predecessor_invalid: Predecessor scene 1 metadata is missing.
Trigger: Scene 1 "sh_01": resume_history=invalid (saved checkpoint lineage)
```

`verify_resume_history=False` 无效（它查的是 checkpoint 文件本身在不在），`scene_range: 3` 同样走这条路径。**不要拿 LoopStart 当逐镜预览工具。**

## 逐镜看 / 改提示词

用 `MiniMaxH3ChainScenePromptEditor`（或 `...RichScenePromptEditor`）：接 `PlanModern.plan` 即可。它是纯前端组件（包内含 `web/h3_chain_scene_prompt_editor.js`），接上直接渲染，**不用点运行、不占显存**，`Alt+←/→` 切场景，textarea 双向同步 `shots[n].prompt`，改完即写回 Plan。

它显示的是镜自己那段，**不含 `prompt_prefix`**（prefix 是 Plan 在生成时才拼的）。要确认"最终喂给模型的完整文本"，看 `Current.prompt`（含 prefix）。

## Current 输出槽位

`0 state / 1 clip_index / 2 clip_count / 3 shot_id / 4 prompt / 5 noise_seed / 6 length / 7 steps / 8 width / 9 height / 10 audio_start / 11 audio_duration / 12 source_audio_slice / 13 status / 14 video_blend_frames`

接 `prompt` 时数一下 —— 接到 `shot_id` 只会显示 `sh_01` 这种短串，症状是大文本框"没有内容"。

## 切点与机位一致（续接的硬约束）

续接拿上一段尾帧（22 帧上下文）当锚。**切点两侧的机位、景别必须一致**，否则参考帧与目标画面不同构，模型只能硬融，出跳变或身份漂移。

判据：读上一段 `detailed_description` 的末句（尾帧描述）与下一段的首句（起幅），逐项对齐 **机位 / 景别 / 朝向 / 动作状态**。

机位变化要放进段内用运镜完成，不能落在切点上。反例：段 1 尾是「低机位中远景、正面偏下」，段 2 头是「低角度侧面中景、左前方」—— 差约 90°，不合格。改法是段 2 起幅沿用段 1 尾的正面低机位，段内两秒内侧移转到侧面跟拍。

景别轻微推近（中景 → 中近景）可接受，属连续运动；换机位不行。

## 缺节点诊断（工作流打不开时）

不要凭节点名猜包，三步定位：

1. 读工作流 JSON，每个 node 的 `properties.cnr_id` / `properties.aux_id` 直接给出来源包名
2. `curl -s --noproxy '*' http://127.0.0.1:8188/object_info` 取全部已注册节点，与 `node.type` 求差集
3. 差集里剩下的才是真缺的；`Note` 是前端节点不注册到后端，忽略

装包后重启并复查差集，别采信"装好了"。

## 装包失败的真实原因

ComfyUI-Manager 日志出现 `Cannot connect to comfyregistry.` + `Due to a network error, switching to local mode.` 时，不是包坏了，是 ComfyUI 进程没有代理：git 的全局 `http.proxy` 只管 git，aiohttp/requests 不读它。要么给服务进程注入 `HTTP_PROXY/HTTPS_PROXY`（本机 `tray_app.py` 起服务那段的 `env` 就是注入点，别动 `--disable-pinned-memory` 等参数），要么直接 `git clone` 进 `custom_nodes` 再重启。
