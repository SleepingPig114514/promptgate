# 无限时长：社区工作流解析与循环化方案

来源：B站教程配套工作流原文件（`视频生成/无限长视频流.json`、`视频生成/工作流/2采五段加速流.json`）+ 本机 `object_info` 实测。

## 一、无限时长的本质：没有 latent

段与段之间只传三样，**没有任何 latent**：

| 传什么 | 节点 | 参数 |
|---|---|---|
| 上一段末帧图像 | `MiniMaxH3AddGuide` | `frame_idx=0`，图来自 `GetImageRangeFromBatch(-1, 1)` |
| 上一段**补偿后**图像 | `MiniMaxH3ToneCompensate` | `mode=frame_shift, overlap=1, lut_bins=64` |
| 恒定参考图 | `MiniMaxH3ReferenceToVideo.ref_images` | 每段同一组 |

关键：`ToneCompensate.source` 接的是**已经补偿过的**上一段，不是原始上一段 —— 误差不累积。

推论：依赖轻 → 段可以循环；而我们 V1 latent 链的「动作速率断裂」是路线固有的（latent 传运动状态，传不好就断）。1 帧锚只锚位置/色调，不存在这个失败模式。

## 一之二、三条作者工作流的能力矩阵

三份原文件都是「恒定参考图 + 上一段画面锚」，**没有一条传 latent**：

| 工作流 | 锚几帧 | 锚的节点 | 备注 |
|---|---|---|---|
| `2采五段加速流` | 1 | `GetImageRangeFromBatch(-1,1)` | 四锚链，可减段数 |
| `10.16高尚最强武打` | 1 | 同上 | **段内三处 `Cut to` 硬切**，不是一镜到底；靠剪辑遮住连续性问题 |
| `MiniMaxH3+长视频生成` | **22** | `ImageFromBatch(-1,24)` | 作者注释说裁 24 帧后「时长不够」、退回最后一帧 |

判断参考价值时先分清它是哪种：**段内硬切的工作流不需要解决一镜到底的连续性**，它的 `Motion_Repair_V2` / `H3_Combat_V2` / `H3_speed_slider_1.1`（强度 6.0）都是动作风格 LoRA，与接缝无关。

## 一之三、锚多帧的时长账本

`guide_frames` 会被 `while guide_frames % 17 != 5` 裁到网格，合法值只有 **5 / 22 / 39**（1 帧是 `<5` 的退化分支）。于是生成多少、裁多少、提示词写多长全是硬算：

| 锚帧 | 前导时长 | 生成帧数（需在 17k+5）| 裁后帧数 | 裁后时长 | 提示词要写 |
|---|---|---|---|---|---|
| 1 | 0.042s | 124 | 121（再后期掐 3）| ~5.04s | 5 秒 |
| 5 | 0.208s | 124 | 119 | 4.958s | **5.208 秒** |
| 22 | 0.917s | 141 | 119 | 4.958s | **5.875 秒** |
| 39 | 1.625s | 158 | 119 | 4.958s | 6.625 秒 |

5 帧锚与 22 帧锚**落片时长相同**，差别只在时间轴扭曲小。优先 5 帧：扭曲只 0.208 秒，一句 `During the first 0.2 seconds…` 就能交代完。

三条不能省的：①锚进去的帧与新生成帧**重复**，不裁就是定格；②音频同步裁 `K/24` 秒；③每段落片帧数必须一致，否则拼出来总长对不上。

## 一之四、社区 latent 包（要传状态时走这些，别自写）

| 包 | 做法 |
|---|---|
| `HerrgottMargott/Herrgotts-H3-Infinite-Continuation-Suite` | **本机已装**（`Herrgotts-H3-Infinite-Continuation-Suite`）。freeze-aware + keyframe-anchored，`Continue from Latent v1.4` 原生在址保留 AV、用 saved shared boundary |
| `ZenHG/ComfyUI-H3-Latent-Relay` | 把上一段 AV latent 的尾巴切下来写回 `minimax_keyframes` 的真位置，**零 VAE 往返**；音视频同一次裁（Trim AV）；作者声称修了链式漂移 0.9 s/段 |
| `mark9009/ComfyUI-H3-LongTake` | 逐片渲染 + motion/identity transfer；一块 VRAM 只放一片，可恢复 |
| `loopforge0/ComfyUI-H3-Continuous` | 每段开头重放上一段最后 ~1.6 s，做成一条不断的长镜 |
| `ttulttul/ComfyUI-Minimax-H3-Continuation` | 原生 latent-tail 续接 |
| `NikoDemon80/ComfyUI-H3-Motion-Context`、`AraneaQwQ/ComfyUI-H3-ClipStream`、`knoic/…PrefixStream`、`seitanism/…MultiRef` | motion-context 链式；`seitanism` 的 `TECHNICAL_ARCHITECTURE.md` 把「native guide conditioning」与「latent masking」两家族分得最清楚，选路线时先读它 |

选路线的判据：像素锚强在身份/画面不漂，latent 强在动量与音频。**两者不是二选一** —— «参考图锁身份 + latent 锁状态» 可以叠，叠的时候参考图要每段重给。

## 二、两段采样（效率优化的核心）

`BasicScheduler(beta, 总步数 9)` → `SplitSigmas(step=6)` 拆两段：

| 阶段 | 分辨率 | 步数 | 做什么 |
|---|---|---|---|
| 一采 | 960×544（0.5MP / multiple 64） | 6 | 构图、动作、音频 latent 全部在低分辨率定 |
| 放大 | `MinimaxH3LatentUpscaler3D` ×1.5 | — | **只放大画面 latent** |
| 二采 | 1440×816 | 3 | 精修细节 |

音画重拼用 `LTXVSeparateAVLatent` → 放大画面 → `LTXVConcatAVLatent`。**音频 latent 不重采样**，所以音画必然同步 —— 这比「VAE 解码后放大图像」干净（后者往返有损）。

收益（按像素·步数，同最终规格）≈ 省 37%。准确说法是**单位分辨率成本降三成**，不是「更快」。

采样器：`euler`（老版用 `res_multistep`）；scheduler `beta`（老版 `simple`）。

## 三、循环化：本机节点实况（已验证签名）

### KJNodes `TensorLoop*`（`nodes_looping.py`）

`TensorLoopOpen`：
- `mode`: `iterations`(N 次) / **`total_frames`(目标总帧数，自己算轮次)**
- `initial_value` → 首轮的 `previous_value`
- 输出：`flow_control`, `previous_value`, `accumulated_count`, `current_iteration`

`TensorLoopClose(flow_control, processed, accumulate, overlap, stop)`：
- `overlap` 五种：`disabled` / `start` / `end` / `fade_linear` / `fade_smooth`
- **`start` 的 tooltip 原文**："Use when the model re-generates its context frames at the start of its output (most common for video continuation). The first generation is always kept whole; only iterations 2+ are trimmed."
- `end` 会把最后一段被裁的尾巴补回来（源码 `keep_end`）
- 实现细节：`execute` 里用 `graph.node("_IntOperations"/"_BatchOps", ...)` **执行期动态建图** —— 依赖 ComfyUI 内部 API，版本兼容性未验证

### ComfyUI 核心 `StartLoop` / `EndLoop`（`comfy_extras/nodes_loop.py`）

`StartLoop.mode` 三选：
- `simple`: `num_iterations`
- `For`: `start_iteration_index` / `max_iteration` / `step`
- `List`: `list`（每个 item 跑一轮）

输出：`iteration_index`, `is_first`, `is_last`, `list_item`, `current_iteration_value`

`EndLoop(accumulate, output_value, next_iteration_value, terminations)`

**`StartLoop` 有可选输入 `parent_iteration: INT` → 官方支持嵌套。** 但 `TensorLoop` 没有这个参数，两层混用可能打架。

### `_WhileLoopOpen` / `_WhileLoopClose`（同文件，`is_dev_only=True`，源码已读）

唯一能同时串多种状态的循环（5 个槽），因此也只有它能保住「直出」：

```
_WhileLoopOpen(condition, initial_value0..4) → flow_control, value0..4
_WhileLoopClose(flow_control, condition, initial_value0..4) → value0..4
```

- 首轮输出 = `initial_value*`；后续轮 = `Close` 回传的值。
- `Close.condition=False` → 把当前 `initial_value*` 原样吐出、循环结束；`True` → 调 `GraphBuilder` 把循环体克隆一轮，把当前值写成新一轮 `Open` 的 `initial_value*`。
- **循环体的范围不是框选出来的**：`_explore_dependencies` 从 `Close` 往上走、`_collect_contained` 再从 `Open` 往下走，**两者交集**才算循环体。所以接在 `Open` 上游的节点（比如第 1 段）天然在循环外；接在 `Close` 下游的（比如 SaveVideo）也天然在外。
- 循环体内指向外部节点的连线会原样保留引用（`else: node.set_input(k, v)`），所以 `LoadImage`、模型、VAE、`Text` 这些放在循环外不用克隆。
- `TensorLoop` 没有 `overlap` 以外的裁剪能力，而 `_WhileLoop` 没有 `overlap` —— **两者优点不能同时拿**。要自动裁重复帧就用 `TensorLoop`；要直出就用 `_WhileLoop` 自己在循环体里用 `GetImageRangeFromBatch` 裁。

## 四、提示词怎么进循环

**本机没有节点输出 LIST 类型**（扫 1544 个节点为 0）；`AppendStringsToList` 名不符实，实际是 `string1 + string2` 拼接、输出 STRING；无 `SplitString` / `LoadText`。

| 方案 | 做法 | 加一段的代价 | 现状 |
|---|---|---|---|
| A. 索引选择器 | `ImpactStringSelector(strings, select=current_iteration)` 每个 strings 槽挂一个 `Text` | 加一个 Text + 一条线（**不用复制采样链**）| 本机已有 |
| B. 单文件多段 | 一个 md 按 `---` 切，`TextAtIndex(text, sep, index)` | **只改文件**，段数=文件段数 | **缺节点**，需自写 ~30 行 |
| C. 图外注入 | 图上留占位，脚本按段提交 | 改脚本 | 即 `chain.py`，与「画布内做」矛盾 |

`ImpactStringSelector` 的 `strings` 在签名里是单个 required STRING，能否挂 N 个**【待复核】**。另备 `ImpactSelectNthItemOfAnyList(any_list, index)`、`ComfySwitchNode`、`_ConditionalSelect`。

B 最贴合「选次数自动传」：次数 = 文件段数，加段只改文件。

## 五、值得直接抄的四处（不依赖新节点）

1. **每段独立存盘 + 最终合成双轨**：哪一段废了只重跑那段。
2. **提示词写负向排除**：「不出现图3的白色女机器人，不复制图片上的文字、水印或对话气泡」——参考图自带元素时防止污染。
3. **seed 全局统一 fixed**（作者全链同一颗 `335941610081057`）：同场景多段同噪声基底，色调质感自然对齐。注意这与「模板 seed 写死导致画风无法换种排除」是两回事——前者是有意统一，后者是盲吃默认值。
4. **`ToneCompensate` 链式 source**：对齐已补偿的上一段，不累积误差。

## 六、依赖归属与取件路线（已补齐，别再报「缺」）

**节点包**（装完这 9 个，`2采五段加速流` 的 41 种节点类型全部可解析）：

| 节点 | 包 |
|---|---|
| `MinimaxH3LatentUpscaler3D` | `LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler` |
| `MiniMaxH3ToneCompensate` | 原包 `rkfg/ComfyUI-MiniMaxH3-Tone-Compensate` 已从 GitHub 删除；`ComfyUI-Hand-Tie-Clips/tone.py` 明写移植自它、接口一致 → 按原类名补注册 |
| `ReservedVRAMSetter` | `Windecay/ComfyUI-ReservedVRAM` |
| `TESpeedMiniMaxH3` | `HELPMEEADICE/TE-Speed-MiniMaxH3-OSS`（作者 mode=4 bypass，不用它那个改模型文件的 patch） |
| `忽略多组孤海` | `goohai/Goohaitools-comfyui`（**不是** zhihui；节点名是中文，类名 `IgnoreGroupsGuHai`） |
| `easy float` / `Text` | `yolain/ComfyUI-Easy-Use` |
| `VHS_VideoCombine` / `VHS_LoadVideo` | `Kosinkadink/ComfyUI-VideoHelperSuite` |
| 其余 UI 辅助 | `kk8bit/kaytool`、`ZhiHui6/zhihui_nodes_comfyui` |

装完必须在 `python_embeded` 里补 `pynvml`、`cryptography`（kaytool / zhihui 的导入依赖），否则 `IMPORT FAILED` 而端口照常 200。

**模型**：全部可从 ModelScope 直连取到，不要走 HF+代理。官方仓 `Comfy-Org/MiniMax-H3` 有 `video_vae_int8_convrot` / `audio_vae_fp32` / `video_vae_fp16` / `text_encoders` / 官方 loras；第三方文件（`minimax_h3_hybrid_fl2va_ref2va_b25-49-int8`、`minimax_h3_turbo_v4_step600_ema_pruned_comfyui`、`MysticXXX_MMH3-V1`、`minimax_h3_latent_upscaler_3d_fp16`）在 `alex191/<完整文件名>` 这类单文件镜像仓里，路径 `modelscope.cn/models/alex191/<文件名>/resolve/master/<文件名>`，**`<文件名>` 要连 `.safetensors` 一起写**。

`wushu_spatial_physics_v2_1000_pruned`（HF `Jojocodex/minimax-h3-spatial-physics-lora`，148 MB）**作者自己 mode=4 bypass**，不装也能跑，只是界面会标红。

**放大节点的模型要放对目录和名字**：目录 `latent_upscale_models`（`extra_model_paths.yaml` 映射到 M 盘），文件名必须是 `minimax_h3_latent_upscaler_3d_fp16.safetensors`；填 `..._conv_v1_bf16` 之类别的名字，下拉框里就没有它。

## 七、不要照抄的两处

- **删掉全部显存清理**（原版每段后 `VRAMCleanup + RAMCleanup`），换成 `ReservedVRAMSetter(reserved=2, auto)`。那是建立在他显存余量充足的前提上；4070 Ti 11.99 GiB 跑 5 段串行有爆显存风险，清理节点应保留。
- **三个 LoRA 串联但 `wushu_spatial_physics_v2` 处于 bypassed（mode 4）**，实际生效只有 MysticXXX + turbo。写进图里但不用，容易误判它在起作用。

## 八、未验证清单

1. `TensorLoop` / `_WhileLoop` 在本机 ComfyUI 版本上能否跑起来（两者都在执行期动态建图）。
2. `previous_value` / `value0` 串 IMAGE 接 `AddGuide.image` 的类型/shape 是否匹配。
3. **音频进循环**：已确定走 `_WhileLoop`（5 槽：末帧 / 累积帧 / 累积音频 / 轮次），靠循环体内 `AudioConcat` 逐轮累加，而非依赖 `accumulate`。已提交实测但未跑完。备选是 `StartLoop` 的 `next_iteration_value`，但它只有 1 个携带槽，装不下画面+音频。
4. `ImpactStringSelector.strings` 能否挂多个。
5. 多帧锚（5 / 22 帧）与 1 帧锚的实际差异。作者第三条工作流用过 22 帧（`ImageFromBatch(-1,24)`）后被自己退回 1 帧，理由写在他留的注释里：裁掉多余一秒会时长不够、提示词严格时间对不上。本机未做 A/B。

## 九、两采 + latent 续接的接线（本机已建图，机制未跑完）

目标：既要原生参考图（身份不漂），又要 `previous_latent`（动量与音频），还要两采加速。四条要在**一个**采样链里共存。

### 节点能力矩阵（按源码 `INPUT_TYPES` 与 `build()` 实读）

| 节点 | 原生参考 | Qwen 语义参考 | `previous_latent` | 音频尾接参数 | 返回 |
|---|---|---|---|---|---|
| `MiniMaxH3ReferenceToVideo` | `ref_images` ≤9 | — | ✗ | ✗ | positive, LATENT |
| `H3ContinuousStart`（V1） | `reference_image`（单张） | — | ✗（首段） | ✗ | positive, latent |
| `H3ContinuousContinue`（V1） | `reference_image`（单张） | `qwen_references` | ✓ | ✗ | positive, latent, **actual_head_context_frames**, ignored_tail_frames, handover_info |
| `H3ContinuousContinueV14` | ✗ | `qwen_reference_1..N` | ✓ | `audio_tail_carryover` / `audio_feather_ticks` / `masked_context_frames` | 同上 |

**tooltip 会骗人，以代码为准。** V1 `Continue` 的 `reference_image` tooltip 写着 “Optional **Qwen-only** identity/style reference”，但 `build()` 里的分支是：

```python
if qwen_references is not None:
    tokens = _tokenize_v13_picture_presentation(...)   # Qwen 语义路
if reference_image is not None:
    tokens = clip.tokenize(prompt, minimax_ref_items=ref_items)   # 原生 ref2va 入口
```

所以续段**能**给原生参考图。据 tooltip 下结论会误判成「续段只能用语义参考」，进而错选 V14、丢掉身份强度——**读 tooltip 之后必须再看 build() 的实际分支**。

### 索引坑：两采全程用 `SamplerCustomAdvanced` 的 index **1**

`SamplerCustomAdvanced` 输出两个 latent：`0 = output`（带最后一步噪声）、`1 = denoised_output`。作者两采链**两处都用 1**：

```
一采  latent_image ← ref2va/Continue 的 latent
分AV  av_latent    ← 一采[1]
放大  latent       ← 分AV[0]           # 0=视频, 1=音频
合回  video=放大[0], audio=分AV[1]
二采  sigmas ← SplitSigmas[1], latent_image ← 合回[0]
解码  samples ← 二采[1]
保存  latent  ← 二采[1]
```

写成 `[0]` 不会报错，但画面/接缝与作者的对不上，归因时会被当成「latent 续接本身不行」。**搭两采链时逐条核对这六个索引。**

### 落盘与还原链（必须成对）

```
H3ContinuousAnalyzeHandoverV14(images=解码)            → handover
H3ContinuousSaveLatent(latent=二采[1], handover, head_context_frames, filename_prefix, clip_index)
                                  → latent_path, latent_info
H3ContinuousLoadLatent(latent_path=<目录名>, clip_index) → latent, resolved_path, latent_info, handover
                                  → 直接喂 Continue 的 previous_latent 与 handover
```

- `LoadLatent.latent_path` 传**目录名**（相对 `output/`），按 `*_(\d{5}).safetensors` 扫描取 `clip_index`。
- 首段 `Start` 只返回 `(positive, latent)`，**没有 head_context**，`SaveLatent.head_context_frames` 传 0。
- 续段直接把 `Continue` 的第 3 个输出（`actual_head_context_frames`）接到 `SaveLatent.head_context_frames`。
- 每段是一次独立提交（下一段要读上一段的 latent 文件），不能塞进同一个 prompt。

### 本机建成的两个图（参数沿用两采，只换接续机制）

`视频生成/workflows/自制/2采续_首段_API.json`（23 节点）、`2采续_续段_API.json`（24 节点）：`H3ContinuousStart/Continue` → 一采 6 步 → 分 AV → 放大 1.5 → 合回 → 二采 3 步 → 解码 → VHS + SaveLatent。首段 960×512 / 124 帧；续段 `context_frames=39, length=158, alignment_mode=phase_aligned_extended, handover_mode=auto`。

**状态：【待复核】** 首段已通过服务端校验并提交成功（说明接口与索引全对），但两段串跑与接缝数值尚未拿到。不要把它当已验证方案引用；验证要看三样：接缝帧差、接缝后 3 帧光流、接缝音频跳变，且必须与像素锚版并排比。
