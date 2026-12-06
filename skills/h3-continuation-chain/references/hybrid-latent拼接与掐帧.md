# Hybrid（二采 latent）线的拼接：靠节点掐头，不是 ffmpeg

适用：`00_2采latent_首段.json` / `_续段.json`（`H3ContinuousStart` / `H3ContinuousContinue`）。

**这条线和 ref2va 的拼接方式不一样，不要拿 ref2va 的「ffmpeg 掐 22 帧」套过来。**

| | ref2va | Hybrid |
|---|---|---|
| 重叠帧来源 | 固定 `frame_load_cap=22` | 运行时算：`actual_head_context_frames`（`phase_aligned_extended` 会扩展到最近边界，不恒等于 22） |
| 谁负责掐 | ffmpeg 手工 | 节点（`StitchOutputV14` / `H3ContinuousTrim`） |
| 首段 | 不掐 | `head_context_frames` **不接**（=0） |
| 多段批量 | 手写 concat | `StitchSavedChainV14`，自带 crossfade |

## 核心事实：掐多少帧是运行时才知道的

`H3ContinuousContinue` 输出五个口：

```
positive / latent / actual_head_context_frames / ignored_tail_frames / handover_info
```

- `actual_head_context_frames` —— 这一段开头有多少帧是**复用上一段**的，拼接时必须掐掉
- `ignored_tail_frames` —— 尾部被丢弃了多少帧

`context_frames` 只是**最小值**（5 / 22 / 39），`alignment_mode=phase_aligned_extended` 会把它向后扩到最近的 latent 边界；`manual_landing_tail_frames`（默认 34）只在 manual / 回溯时用。所以**不能假设掐 22 帧**。

## 三条可选接线

**① `H3ContinuousStitchOutputV14`（推荐，自动）**

```
images              ← 本段完整渲染帧
head_context_frames ← Continue.actual_head_context_frames   # Clip 1 留空(0)
handover            ← Load AV Latent 的 handover            # Stitch Ready 裁尾需要
output_mode         = "Stitch Ready"
```

`output_mode` 三档：`Full` 保留完整渲染；`Stitch Ready` 去掉复用的头上下文 + 尾部；`Final Clip` 忽略尾部裁剪。输出含 `trim_info` / `head_trim_frames` / `tail_trim_frames`，可直接进验收日志。

**② `H3ContinuousTrim`（手动，要先知道帧数）**

`head_trim_frames` / `tail_trim_frames` 填具体数字，`0` = 不裁。只做渲染输出裁剪，不碰 latent。适合已经知道 `actual_head_context_frames` 的场景，或事后补裁。

**③ `H3ContinuousStitchSavedChainV14`（多段批量，从存好的 latent 解码）**

```
video_vae / audio_vae   ← 两个 VAE
latent_prefix           ← SaveLatent 的前缀（相对 ComfyUI/output）
first_clip / last_clip  ← 0 = 自动取该前缀下最大编号
video_crossfade_frames  = 4      # 推荐值
audio_crossfade_ms      = 15     # 推荐值，只去 click
luminance_match         = OFF    # 老版兼容开关，v1.4 原生遮罩路线保持关
max_safe_tail_bridge_frames = 0  # v1.4 保持 0
crf                     = 18
```

输出 `video_path` + `stitch_info`，不返回 IMAGE。

## 这两个输出口没接 = 续段头帧没人掐

核当前模板：`733 H3ContinuousContinue` 的 `actual_head_context_frames` / `ignored_tail_frames` / `latent` 在首段和续段两个模板里 **links 都是空的**，顶层也没有 `StitchOutputV14` / `H3ContinuousTrim` / `StitchSavedChainV14`，只有 `661 VHS_VideoCombine` 直接吃解码帧。

后果：续段成片**带着复用的头帧**。直接 ffmpeg 拼就会重复，而按固定 22 帧掐也是对不上（`phase_aligned_extended` 可能给 22、39 或别的值）。

两条修法，选一：

1. 模板里接 `H3ContinuousStitchOutputV14`（`Stitch Ready`），`head_context_frames` 接 `actual_head_context_frames`，首段留空 —— 一次性解决，后续不用算
2. 模板不动，但每次跑完从日志/`trim_info` 取 `actual_head_context_frames`，交给 `H3ContinuousTrim` 或 ffmpeg 按该值掐 —— 手工、易错

## 验收

- 每段成片的**头帧不该重复**上一段末帧（看 `head_trim_frames` 是否非 0）
- 拼接后帧数 == 各段 `length − 本段 head_trim` 之和
- 接缝帧对 PSNR 与邻域均值持平（同 ref2va 的判据）
- 配乐时长 = 成片帧数 ÷ 24，现算
