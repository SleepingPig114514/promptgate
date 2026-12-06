# latent 拷贝 vs 条件注入（续段接续强度）

两套插件、两套机制，不能混谈：

| 机制 | 节点 | 前 22 帧能做到 | 结构事实 |
|---|---|---|---|
| 条件注入 | `MiniMaxH3MotionContext`（ComfyUI-H3-Motion-Context） | 与上段比 MSE 26–76（正常相邻帧 591；错位 3 帧劣化到 1280+） | 输出仅 `(CONDITIONING, trim_frames)`，**不输出 latent** |
| latent 拷贝 | `H3ContinuousContinue`（Herrgotts-H3-Infinite-Continuation-Suite） | 上段 latent 原样写入，可像素级相同 | 内部先 `_empty_av_latent()` 建空，再把上段末段填进头部 → **其余区域是空的** |

## 关键后果

1. **Continue 的 latent 当采样起点必须 `denoise=1.0`**（空区域要从满噪声渲）。配 σ0.5 直接出黑片：实测亮度 88 / P90 101 / 饱和 0%，正常段是 108–118 / 210 / 0.2%。整段 51 帧全废，不是接缝问题；一采不受影响（它走自己的参考链）。
2. Continue 不接 ref2va 的 VAE 参考块（`reference_image` 只有 Qwen 单图）。保参考的做法：它的 latent 只当 `RefineBlend.original`，guider 仍走 `MiniMaxH3ReferenceToVideo`。
3. `denoise` 就是 sigma 起点，不是强度旋钮：`1.0` = 从 σ_max 重生成，`0.5` = 从半程重绘。
4. 4+2（二采 2 步）与“采样起点用 Continue latent”互斥：2 步全量渲 1440 必糊。要真 latent 级接续就得抬二采步数（4–6）。

## RefineBlend 语义（`refine_blend.py`，别猜）

| 设置 | 实际行为 |
|---|---|
| `clip_index <= 0` | `w=[1.0]*total` → **全片取 refined**（hold/blend 被忽略） |
| `use_refine=False` | **原样输出 original**（不是全精修） |
| `blend_frames <= 0` | hold 之后直接 `w=1.0`，无渐变、不掺原图 |
| `hold=H, blend=B` | 前 H 帧取 original，接着 B 帧线性过渡，其余取 refined |

Continue latent 自带的 `noise_mask`（`NestedTensor(video,audio)`）会被 `SamplerCustomAdvanced` 当 `denoise_mask` 用（`nodes_custom_sampler.py` 里 `latent.get("noise_mask")`），但空区域问题不因此消失。

## 接缝验收分层（用户判据）

- **几何层**：续段一采前 22 帧 vs 上段一采后 22 帧 —— 条件注入时 26–76 MSE 算锁住（正常相邻帧 591）。
- **外观层**：交付首帧 vs 上段末帧的亮度 / P90 / 饱和占比。差 6 个亮度、3.5× 饱和 = 硬跳（实测 118.0 vs 112.1、0.21% vs 0.06%）。
- **覆盖层**：`hold + blend` 必须落在裁剪区内。`hold=22` 恰好等于裁剪 22 帧时，渐变从交付第 1 帧才开始 → 交付首帧是未精修图 → “突然变白”。

## 待验证的替代路线

不裁续段头，改让续段 `830.clip_index=0`（全片精修）+ 旁路 `844`（`VideoCombine.images/audio` 直连 `VAEDecode`/`VAEDecodeAudio`），首段丢尾 22 帧后再拼（51+73=124）。好处：交付区零 hold/blend 残留，也不需要 `hold < 裁剪帧数` 约束。风险：交付前 22 帧是上段同源画面的第二次独立精修。
