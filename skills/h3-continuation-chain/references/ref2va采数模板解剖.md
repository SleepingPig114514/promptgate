# ref2va 采数模板解剖（1 采 / 2 采 / 3 采 / 原生二采）

回答「这几个模板差在哪、跑之前要改哪几个节点」时照这张表答，不要在对话里凭记忆推。数值来自模板 JSON 实际落盘值，**模板为准、手册可能滞后**。

## 一、三档采数与命名陷阱

| 采数 | 模板 | runner | 链目录 | 交付尺寸 | 首段/续段耗时 |
|---|---|---|---|---|---|
| **1 采** | `ref2va_latent续段_模板`（单模板，23 节点） | `tools/ref2va_资产替换/1采/run_latent.py` | `output/h3_continuous/<session>/` | 960×512 / 512×896 | 259 s / 292 s |
| **2 采** | `ref2va_2采_首段/_续段_API.json`（30 / 35 节点） | `2采/run_ref_native.py` | `output/chain2_2p/{A,B}` | 1440×768 | 305 s / 379 s |
| **3 采** | `ref2va_3采_首段/_续段_API.json`（42 / 49 节点） | `3采/run_3pass.py` | `output/chain2_3p/{A,B,C}` | 1920×1024 | 851 s / 1079 s |
| **原生二采** | `ref2va原生二采_首段/_续段_API.json` | 同 2 采（`--template` 传参，脚本无默认值） | 同 2 采 | 1440×768 | — |

**名字陷阱**：`ref2va_latent续段_模板` 名字里有 `latent` 和 `续段`，但它是 **1 采单模板**（首段/续段同一个模板，靠 `chain_state` + `handover` 区分）。被问「reflatent 2 采是什么」时先纠正这一点——不存在 `latent 2 采` 这个模板。

## 二、2 采 vs 原生二采：只差调度方式

两者节点数相同（首段 30 / 续段 35）、节点类相同，差别在这几处：

| | 2 采 | 原生二采 |
|---|---|---|
| 调度节点 | `804` `BasicScheduler`(beta, 6 步, denoise 1.0) **+** `853` `BasicScheduler`(beta, 2 步, denoise 0.5) | `804`(beta, **9 步**, denoise 1.0) 单条曲线 |
| 二采 sigma 来源 | 各自独立的 `853` | `818` **`SplitSigmas(step=6)`** 从同一条曲线上切 |
| 机位/参考 | 相同 | 相同 |

「原生」= 用模型原生 sigma 曲线在第 6 步切开接着跑，不是两次独立降噪。

## 三、2/3 采全部在 latent 上放大，VAE 只解一次码

| 采数 | `MinimaxH3LatentUpscaler3D` | `VAEDecode` |
|---|---|---|
| 1 采 | 无 | 无（走 `H3RenderSegment`） |
| 2 采 / 原生二采 | **1 个**（`811`，×1.5） | **1 个**（末尾） |
| 3 采 | **2 个**（`811` ×1.5、`864` ×1.3333） | **1 个**（末尾） |

放大权重 `minimax_h3_latent_upscaler_3d_fp16`，`align=32`。已归档的 pixel 路线（`ref2va_续段_验证`）才是每采之间解码成像素再放大——被放弃的原因之一就是多一次编解码丢细节。

## 四、参考槽实况：节点能接 9 图，模板只接了 2 个

`MiniMaxH3ReferenceToVideo` 的 `ref_images` 是 `Autogrow(min=0, max=9)`、`ref_videos` 0–3、`ref_audios`/`ref_video_audios` 各 0–3。但 2/3 采模板实际只接了：

- `51 LoadImage` → `ref_images.ref_image_0`
- `49 LoadImage` → `ref_images.ref_image_1`
- `27 VHS_LoadVideoPath` → `ref_videos.ref_video_0`（`frame_load_cap=73`）

1 采更少：`H3ContinuousStart` 只有一个 `reference_image` 槽（接 `51`）。

⇒ 被问「能不能多给几张参考」时，答「节点能到 9，模板只有 2 个口，要加得先改模板」，不要顺着节点上限承诺。

## 五、每次任务必改的节点（3 采首段，42 节点）

| 节点 | 类 | 模板值 | 改法 |
|---|---|---|---|
| `263` | `Text` | 空 | 提示词正文 |
| `872` / `873` | `Text` | 空 | **不用填**，runner 让它们跟 `263` 同步 |
| `51` / `49` | `LoadImage` | `char_ref_3view.png` / `scene_ref.png` | 角色图 / 场景图（文件名必须真实存在于 `input\`） |
| `27` | `VHS_LoadVideoPath` | `video=""` | 分段 `segN.mp4` 路径，空着就没有动作真值 |
| `824` / `825` / `868` | `RandomNoise` | 全 `0` | 每段换一组新 seed |
| `817` | `VHS_VideoCombine` | `refnative_seg1` | 输出前缀，不含 `/`；`crf 19`/`24 fps`/`h264-mp4` 不动 |

换画幅才改：`820`(960×512) / `849`(1440×768) / `870`(1920×1024) 三处尺寸 + `length=73`，必须按 ×1.5 / ×1.3333 递进；`811`/`864` 的 `mode.scale` 同步改。

## 六、绝不改（结构级）

`192` UNETLoader（换权重必须同步换 LoRA）、`38` CLIPLoader、`36`/`37` VAE、`898` SigmaShift（shift_video 12.0 / shift_audio 3，三个 scheduler 共用）、`803` `euler`、`804`/`853`/`865` 步数与 denoise、`822`/`823`/`871` guider、`810`/`863`/`814` Separate 与 `812`/`867` Concat（漏拆报 `NestedTensor has no attribute dim`，漏合出彩色噪点）、`830`/`869` RefineBlend、`840`/`841`/`879` SaveLatent 的 `chain2_3p/{A,B,C}`。

## 七、提示词：一份喂三采，别分开写

`263`（一采）、`872`（二采）、`873`（三采）默认同一份正文，runner 负责同步。`--refine-prompt` 是实验口，实测不含 `<Video 1>` 的精修词会让动作丢失 ⇒ 不要用它替代 `ref_videos`。

## 八、模板与手册的两处不符（改前先核活体）

1. 手册写 `830.hold/blend = 13/9`，模板实际是 `22/22`。
2. 手册写「参考槽 9 图 + 1 ref_video」，模板实际只有 2 图 + 1 视频。

两处均未实测哪种正确。**动作**：以当时打开的那份模板 JSON 为准；发现与手册不一致时当场报给用户并标注待复核，不要自行修改模板去「对齐文档」。

## 九、被问「这个 ref 节点是 int8 吗」时按部件分答

主模型 `Singularity_ref2va_v1.3_int8` = int8；**文本编码器 `qwen3vl_32b_..._nvfp4_awq` 是 4 bit**；LoRA 为 bf16；视频 VAE int8、音频 VAE fp32。日志会打 `Detected mixed precision quantization` 与 `Native ops: …convrot_w4a4, int8_tensorwise…, emulated ops: nvfp4, mxfp8`，计算精度仍是 `model weight dtype torch.bfloat16` ⇒「混合精度、int8 存储、bf16 计算」，不要一句「是 int8」带过。
