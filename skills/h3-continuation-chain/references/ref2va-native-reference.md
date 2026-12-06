# ref2va 原生参考 + latent 续接（V1 节点路线）

目标：每段都吃同一批角色参考图（身份锚），同时靠上一段 latent 传时序，最后仍用官方拼接节点出片。

## 为什么不能直接用 ref2va 节点

| 节点 | 参考输入 | tokenize 入口 | `previous_latent` |
|---|---|---|---|
| `MiniMaxH3ImageToVideo`（fl2va）| `first_frame` / `last_frame` | — | — |
| `MiniMaxH3ReferenceToVideo`（ref2va）| `ref_images`（≤9）+ `ref_videos`（≤3 段，每段 2–15 s、总计 ≤15 s）+ `ref_audios`（≤3）| `minimax_ref_items`（`<Picture i>` / `<Video k>` / `<Audio j>`）| **没有** |
| `H3ContinuousStart` / `Continue`（V1）| `reference_image` | `minimax_ref_items` | **有** |
| `H3ContinuousStartV14` / `ContinueV14` | `qwen_reference_1..9` | `images=`（关键帧语义）| 有 |

V1 的 `reference_image` 与 ref2va 节点同入口，且保留 `previous_latent` ⇒ **V1 节点 + ref2va 权重**是唯一能三样全占的组合。V14 的 `qwen_reference` 走 `images=`，是关键帧语义，别混用。

`ref2va` 节点还多一组 `ref_videos`（≤3 段、每段 2–15 s、总计 ≤15 s，24 fps 帧批次），标签是 `<Video k>`——它是**参考生成**（动作大体像、不保证逐拍对齐），不是逐帧控制；要逐帧跟就走 Fun ControlNet 骨架。两条路线的判据与材料见 `action-transfer-control.md`。

## 已实测成立

`H3ContinuousStart` + `unet_name=minimax_h3_ref2va_pruned_int8_convrot.safetensors` + `reference_image`，73 帧 → `status=success`，墙钟 24 s，latent 落盘且元数据完整：

```
format = h3_continuous_av_v8
frame_count = 73
handover.available = True
handover.handover_end_frame = 55
handover.landing_tail_frames = 17
```

说明 latent 续接与官方拼接所依赖的 handover 元数据在 ref2va 权重下照常生成。

## 解除首尾帧强制（改插件）

改 `custom_nodes/Herrgotts-H3-Infinite-Continuation-Suite/nodes.py`，**动手前先备份 `nodes.py`**。

**① `H3ContinuousStart.INPUT_TYPES`**：把 `first_frame` / `last_frame` 从 `required` 移到 `optional`（只加 tooltip 而不挪位置是最常见的假修复）。

**② `H3ContinuousStart.build`**：签名加 `first_frame=None, last_frame=None`，并改成按需累积 keyframes：

```python
def build(self, clip, vae, prompt, width, height, length, first_frame=None, last_frame=None,
          ref_image_size="match", reference_image=None, qwen_references=None):
    latent, frame_count = _empty_av_latent(width, height, length)

    if qwen_references is None:
        first = _resize(first_frame[:1], width, height, "disabled") if first_frame is not None else None
        last = _resize(last_frame[:1], width, height, "center") if last_frame is not None else None
        keyframes = []
        if first is not None:
            keyframes.append({"resolved_frame_index": 0, "latent": vae.encode(first)})
        if last is not None:
            keyframes.append({"resolved_frame_index": frame_count - 1, "latent": vae.encode(last)})

        if reference_image is not None:
            ref = _prepare_qwen_reference_image(reference_image, width, height, ref_image_size)
            tokens = clip.tokenize(prompt, minimax_ref_items=[{"type": "image", "data": ref}])
        elif first is not None and last is not None:
            tokens = clip.tokenize(prompt, images=[first, last])
        else:
            tokens = clip.tokenize(prompt)

        cond = clip.encode_from_tokens_scheduled(tokens)
        values: dict = {"minimax_frame_count": frame_count}
        if keyframes:
            values["minimax_keyframes"] = keyframes
        cond = node_helpers.conditioning_set_values(cond, values)
        return (cond, latent)
```

要点：`first_frame[:1]` 是原地切片，传 `None` 会崩，判空必须写在切片之前；`minimax_keyframes` 为空时**整个键都不要设**，只留 `minimax_frame_count`。

**③ 子类签名同步**：`H3ContinuousStartV1.build` 覆盖基类（参数第七位是 `duration` 而非 `length`，且不接 `qwen_references`），内部把 `duration` 换算成帧数后转调 `super().build(...)`。所以逻辑只需改基类，但**子类签名也要补 `first_frame=None, last_frame=None`**，否则 optional 输入缺席时路径会炸（Pyright 的 override 参数不匹配告警是设计使然，可忽略）。

`H3ContinuousContinue` 的 `last_frame` / `reference_image` **本来就是 optional**，续段不用改。

## 改完必须重启 ComfyUI

节点类在 `__init__` 时注册，改 `nodes.py` 不重启不生效。验证判据：

```bash
curl -s http://127.0.0.1:8188/object_info/H3ContinuousStart | python -c "
import sys,json; n=json.load(sys.stdin)['H3ContinuousStart']['input']
print('required:', list(n['required'])); print('optional:', list(n.get('optional',{})))"
```

`first_frame` / `last_frame` 出现在 `optional` 才算生效。

托盘 **不会** 自动重启服务：`tray_app.py` 的 `watcher()` 只在子进程死掉时把状态改判成 `error`，不管重拉。所以改完插件必须重建托盘：

```bash
# 1) 杀掉旧服务与旧托盘
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object {\$_.CommandLine -like '*tray_app*' -or \$_.CommandLine -like '*main.py*'} | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }"
# 2) 重建托盘（pythonw 无控制台，必须 Start-Process，不要用 cmd start 拉 .vbs）
powershell -NoProfile -Command "Start-Process -FilePath 'D:\AI_agent_workspace\comfyUI\launcher\.venv\Scripts\pythonw.exe' -ArgumentList 'D:\AI_agent_workspace\comfyUI\launcher\tray_app.py' -WindowStyle Hidden"
# 3) 等服务就绪（实测 15–20 s）
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8188/system_stats
```

`cmd //c start "" xxx.vbs` 在 Git Bash 里只会开一个交互 cmd 窗口，**不执行** VBS，看着像启动了实际什么都没发生。

**托盘静默退出的判据**：托盘进程存在但 `launcher/logs/launcher.log` 没有新的 `starting comfyui` 行——说明 `main()` 没跑到，多半是 `launcher/.venv` 缺依赖（`pythonw` 无控制台，报错看不到）。补依赖：

```bash
cd launcher && .venv/Scripts/pip.exe install psutil
.venv/Scripts/python.exe -c "import psutil, pystray, PIL; print('ok')"
```

## 生成侧的实际行为

- 无首尾帧 + 有 `reference_image` → conditioning 只有 `minimax_frame_count`，没有 `minimax_keyframes`；身份全靠 `<Picture N>` 视觉 token。
- 有首尾帧 → 回到 `images=[first, last]` 的 FL2VA 原生表现。
- 参考图走的是**文本编码器层的视觉 token**，不是 DiT 参考 latent。抓到的是「白发、白裙、腰带、瞳色」这类语义，微妙面部细节仍会偏——这是入口本身的上限。

## 搭 V1 续段工作流

从 `H3_续_续段_API.json` 改三处：`unet_name` 换 ref2va、节点 8 的 `class_type` 改成 `H3ContinuousContinue`、把 `qwen_reference_1` 换成 `reference_image`。**不能只改类名留着旧 `inputs`**——V1 的必填集与 V14 不同，旧键会被判为多余、新键缺失就 400。

V1 `H3ContinuousContinue` 的完整必填（`object_info` 实测）：

```
clip / vae / previous_latent / prompt / width / height
length                       ← 帧数，不是 duration（V14 才用 duration）
context_frames               ← combo，字符串 '5' / '22' / '39'
handover_mode                ← 'auto'
alignment_mode               ← 'phase_aligned_extended'
manual_landing_tail_frames   ← 34
ref_image_size               ← 'match'
可选：handover / last_frame / reference_image
```

**`handover` 要连 `H3ContinuousLoadLatent` 的第 4 个输出口（index 3），不是 index 1。**

```
H3ContinuousLoadLatent.output = ['LATENT', 'STRING', 'STRING', 'H3_CONTINUOUS_HANDOVER']
H3ContinuousLoadLatent.output_name = ['latent', 'resolved_path', 'latent_info', 'handover']
```

连 index 1 拿到的是 `resolved_path`（STRING），提交时报：

```
return_type_mismatch: handover, received_type(STRING) mismatch input_type(H3_CONTINUOUS_HANDOVER)
linked_node: ["5", 1]
```

这类 `return_type_mismatch` 是**提交阶段的 400**，不入队、不执行，所以日志里不会有生成记录——别去翻 `comfyui.log` 找，直接看 `node_errors` 里给出的 `linked_node` 和 `received_type`。手工重建节点 `inputs` 时，凡 `H3_CONTINUOUS_*` 类型的输入都要回查该节点的 `output` 列表对编号。

## 端到端实测：两段链已通过

`H3ContinuousStart`(V1) → `H3ContinuousContinue`(V1) → `H3ContinuousStitchSavedChainV14`，两段各 73 帧、8 步 turbo、seed 换掉模板默认值、每段同一张 `reference_image`：

| 环节 | 墙钟 | 产出 |
|---|---|---|
| 段 1 | 27.0 s | `handover.end=55` / `tail=17` |
| 段 2 | 42.1 s | `head_context_frames=47` |
| 拼接 | 9.0 s | 82 帧 / 3.42 秒 |

接缝帧差 ×1.15（全片中位 ×1.00），全片最大帧差 0.037 出现在段内动作而非接缝。人物特征（白发 / 薄纱白裙 / **浅蓝腰带** / 银剑）两段全对齐——浅蓝腰带这种参考图里的细节能还原，是 `minimax_ref_items` 原生入口确实生效的判据（V14 的 `images=` 路径下腰带颜色会漂）。

**这个长度不能证明拼接有效**：82 帧只比单段 73 帧长 0.38 秒，因为 73 帧段里有 47 帧被头上下文吃掉。要出可见的多段成片，段长用 192 帧（重叠占比降到 24%）。

## ref2va 的二采放大：缺的不是倍率，是 conditioning 同步放大

**ref2va 的 conditioning 里带 `minimax_refs`（参考图的视觉 latent）。视频画布一旦放大，这些参考 token 的相对尺度与 RoPE 行布局全部错位，二采在这个 conditioning 下采样就是彩色碎片——任务照样 `success`，规格全对，画面全废。**

所以「换个大一点的放大器」或「调 scale / precision / chunking」都不可能修好，那些参数再换一遍也是同一份错位的 conditioning。V14 系节点放大不崩，是因为 `qwen_reference_N` 是弱通道、不进 `minimax_refs`，conditioning 里没有需要同步缩放的视觉 latent——**这解释了「老任务放大器明明跑得好」，不是运气，是那条路线本来就没有这个约束。**

正确的节点组合来自 `rockerBOO/h3-latent-upscaler`（纯 Python 节点包，不含权重）：

| 节点 | 作用 | 必需性 |
|---|---|---|
| `MiniMaxH3LatentUpscale` | 放大视频 latent，`scale_by` 后**吸附到 latent 空间 2 的倍数**（DiT patch size `(1,2,2)`，奇数尺寸会崩） | 必需（也可继续用 LBH 的 `MinimaxH3LatentUpscaler3D`） |
| **`MiniMaxH3ConditioningUpscale`** | **把 conditioning 里的 `minimax_refs` / `minimax_keyframes` 按同一倍率重算** | **必需，就是崩的那一环** |
| `MiniMaxH3AddNoise` | 二采加噪，替代 stock `AddNoise`。stock 版对 CONST-flow 模型会被 `SamplerCustomAdvanced` 内部的 `noise_scaling` **再缩一次**（`(1-sigma)*latent`），输出接近纯噪点 → 解码成**棋盘/华夫饼格纹**，与 conditioning 错位的症状同形不同因。走 `RandomNoise` + `SplitSigmas` 路线时不需要它 | 视路线 |
| `MiniMaxH3ShiftSigmas` | 把视频 sigmas 重映射到音频调度（`shift_video=12` / `shift_audio=3`）。音频若按视频 sigma 加噪，噪声量远大于模型预期 ⇒ 二采后音频失真，画面正常。只在音频分支必要时用 | 视路线 |

**二采必须用另一个 ref2va 节点，不能与一采共用同一个。** `ref_videos` 是给一采的动作真值；二采只放大 + 在 latent 上精修，动作已经在一采 latent 里，再喂一遍参考视频没有任何好处且会拉偏精修。而 `conditioning` 是跟着生成节点走的，**共用一个节点 = 二采也带着 `ref_videos` 和 `ref_video_audios`**。

```
节点A: ref2va + ref_images + ref_videos      → ConditioningUpscale → guider 一采
节点B: ref2va + ref_images only（不接视频）  → ConditioningUpscale → guider 二采
        └ 两个节点的 prompt / width / height / length 必须一致
一采 latent → SeparateAV → LatentUpscale → AddNoise → 二采 SamplerCustomAdvanced
```

`ref_images` 在二采保留是对的（`ConditioningUpscale` 就是为它设计的），要去掉的只有视频那两路。

接线只多一步，主链结构不变：

```
ref2va(A) ─┬─ conditioning → ConditioningUpscale → guider(一采)
           └─ latent → 一采 → SeparateAV → LatentUpscale → ConcatAV → 二采 → 解码
ref2va(B) ─── conditioning → ConditioningUpscale → guider(二采)
```

**`ConditioningUpscale` 不需要旁路开关：** 没有 `minimax_refs` / `minimax_keyframes` 时它是 safe no-op（作者原话「leave it wired even for plain t2va graphs」）。所以同一个节点可以一直挂在纯图、首尾帧、ref2va 三条路线上，不必按模型做条件分支。

**放大器的 latent 整数约束单独成立**：`align=32` 要求输出像素是 32 的倍数，`align` 把 latent 从奇数硬抬到下一个偶数时，实际倍率就不是设定的那个了。产物会是一堆彩色碎片，且与 conditioning 问题长得一模一样——**先按「latent 宽高 × 倍率是否都是整数」排掉这一条，再去查 conditioning。**

### 一采尺寸按「短边 512 + 画幅比例」算，不要逐个试

`latent = 像素/16`，而 ×1.5 后要仍是偶数 ⇒ **latent 必须是 4 的倍数 ⇒ 一采像素必须是 64 的倍数**。基准取自成熟二采流程（一采 960×512 → latent 60×32 → ×1.5 → 二采 1440×768，latent 90×48）：**短边固定 512（latent 32），长边 = 512 × 长宽比再吸附到 64 的倍数，二采 = 一采 × 1.5。**

| 画幅 | 一采 | latent | 二采 | latent |
|---|---|---|---|---|
| 9:16 | 512×896 | 32×56 | 768×1344 | 48×84 |
| 16:9 | 896×512 | 56×32 | 1344×768 | 84×48 |
| 1:1 | 512×512 | 32×32 | 768×768 | 48×48 |
| 4:3 | 704×512 | 44×32 | 1056×768 | 66×48 |
| 2.39:1 | 1216×512 | 76×32 | 1824×768 | 114×48 |

**不要为了「保住某个习惯尺寸」去调倍率。** 544×960 的 latent 34 是个不合规的短边（34 不是 4 的倍数），×1.5 必出奇数；它只能配 2.0×。把短边定在 512 之后所有常见画幅都自洽，也不必为每个新画幅现算一次。

**二采不需要高初始分辨率。** 一采的作用是定构图与动作，清晰度交给二采；把一采推到 0.59 MP 只会让 `Model Initializing` 与每步耗时一起涨（实测 576×1024 的 124 帧任务卡在 `0/6 Model Initializing` 超过 6 分钟未出第一步，GPU 100% 但功耗仅 70 W = 在搬权重而不是在算）。

### 装这个包：零依赖，但必须按 V3 节点验证

```bash
cd ComfyUI_windows_portable/ComfyUI/custom_nodes
git clone --depth 1 https://github.com/rockerBOO/h3-latent-upscaler.git
```

`pyproject.toml` 是 `dependencies = []`、`requires-python >=3.11`（嵌入式 3.13 满足）。它走 **V3 节点 API**（`comfy_api.latest` 的 `io.ComfyNode` + `comfy_entrypoint`），因此三个验证要点：

- **`NODE_CLASS_MAPPINGS` 是空的**，拿它判「装没装上」必误判成失败——要看 `hasattr(mod, 'comfy_entrypoint')`。
- 目录名带连字符，不能 `import h3_latent_upscaler`。用 importlib 按路径加载验证：

```python
spec = importlib.util.spec_from_file_location('h3lu', p + '/__init__.py', submodule_search_locations=[p])
mod = importlib.util.module_from_spec(spec); sys.modules['h3lu'] = mod; spec.loader.exec_module(mod)
print(list(mod.NODE_CLASS_MAPPINGS), hasattr(mod, 'comfy_entrypoint'))
```

- 它 import 了 `comfy.ldm.minimax.model.time_shift_sigma` 与 `comfy_api.latest`；`ModelSamplingAV` 在本机不存在属正常（源码只用 `hasattr` 动态判断，不做硬 import）。

装完必须重启才进 `object_info`。判据是四个类名各返回**非 `{}`**：`MiniMaxH3LatentUpscale` / `MiniMaxH3ConditioningUpscale` / `MiniMaxH3AddNoise` / `MiniMaxH3ShiftSigmas`。**未知类名返回的是 `{}`，不是 404**——把 `{}` 读成「请求失败」会一直以为服务没起来。

## 仍未验证

- 192 帧 × 2/3 段的端到端成片长度与接缝（链路已在 73 帧上验通，长度按 `段数 × (段长 − 头上下文)` 估算，尚未实测）。
- ref2va 权重下 20 步的画质基线（`measure.py motion` 活跃像素面积）未测，无法与 fl2va 的 29.24% 直接比。
- 多图参考（改成 `io.Autogrow` 后 `reference_image` 吃多张）未实现，目前固定 1 张。已知三视图当首尾帧时白底与构图会渗进画面（黑峰轮廓），但作为 `reference_image` 未出现该问题。
