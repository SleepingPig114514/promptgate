# ref2va 采数与模板对照（1 采 / 2 采 / 3 采 / 原生二采）

适用：被问「我们现在默认用哪个模板」「2 采 3 采有什么区别」「他们的参考输入是多少」这类需要一眼分清采数的时候。**采数名字听起来像四条路线，其实只有两条机制。**

## 一、一张表分清

| 采数 | 模板（`workflows\自制\`） | 生成节点 | latent 放大 | 参考口 | 一采尺寸 | 默认帧数 |
|---|---|---|---|---|---|---|
| **1 采**（名字里带 `latent`，**不是 2 采**） | `ref2va_latent续段_模板` | `H3RenderSegment` | 0 | `reference_image` 单槽 | 模板落盘 1440×768，运行时被 `--megapixels` 覆盖（默认 0.5 → 512×960） | 秒数吸附 17k+5 |
| **2 采** | `ref2va_2采_首/续段_API.json` | `MiniMaxH3ReferenceToVideo` | **1** | **2 图 + 1 视频** | 960×512 | 73 |
| **3 采** | `ref2va_3采_首/续段_API.json` | 同上 | **2** | 2 图 + 1 视频 | 960×512 | 73 |
| **原生二采** | `ref2va原生二采_首/续段_API.json` | 同上 | 1 | 2 图 + 1 视频 | 960×512 | 73 |

首段 / 续段是**同一套模板的两份**，不是两种机制；1 采更是首续共用一份，靠 `chain_state` + `handover` 区分。

## 二、`ref2va_2采` 与 `ref2va原生二采` 的差别在调度，不在路线

节点数、节点类完全一样（首段 30 / 续段 35），差别只有一处：

| | 调度写法 |
|---|---|
| **2 采** | **两个独立** `BasicScheduler`：一采 `beta` 6 步 `denoise 1.0` → 放大 → 二采 `beta` 3 步 `denoise 0.5`（二采自己从头降噪） |
| **原生二采** | **一个** `BasicScheduler` `steps=9` + `SplitSigmas(step=6)` 拆两段，同一条 sigma 曲线连着跑 |

名字里的「原生」指后者（脚本叫 `run_ref_native.py`），不代表更好、也不是第四条路线。脚本**不写死模板**（`--template` 显式传），所以到底用哪份取决于任务命令；手册正文写的是 `ref2va_2采_*`。

## 三、交付分辨率不是一次生成出来的

一采恒为 960×512，靠在 **latent 空间**放大 ×1.5（2 采 1 次、3 采 2 次，`MinimaxH3LatentUpscaler3D` + `minimax_h3_latent_upscaler_3d_fp16`）后继续采样，**全链只 VAE 解码一次**（末尾）。

这是与已归档 pixel 路线（`ref2va_续段_验证`，每采之间解码成像素再放大）的本质区别。回答「是不是都在 latent 上改」：**是**，2 采/3 采/原生二采全部如此。判据别看手册描述，数节点：`MinimaxH3LatentUpscaler3D` 个数 = 放大次数，`VAEDecode` 个数应为 1。

## 四、参考口：2 图是模板写死，不是节点上限

`MiniMaxH3ReferenceToVideo` 的 `ref_images` / `ref_videos` 都是 `io.Autogrow.Input(optional=True)`：

| 口 | 前缀 | min | max | 备注 |
|---|---|---|---|---|
| `ref_images` | `ref_image_` | 0 | **9** | 大图自动缩到 2048 短边，从不放大 |
| `ref_videos` | `ref_video_` | 0 | **3** | 每段 2–15 s |
| `ref_video_audios` / `ref_audios` | — | 0 | 3 | |

模板只接了 2 图 + 1 视频。要第三张图得改模板：加 `LoadImage` → 连 `ref_images.ref_image_2` → 提示词里补 `<Subject 3>` / `retention_analysis` 条目。

**「接上了但这次不用」的合法做法是 Bypass**，不是留个空文件名：`execute()` 里是 `for img in (ref_images or {}).values(): if img is None: continue`，被 Bypass 的口变 `None` 直接跳过；而 `LoadImage` 的 `image` 值指向不存在的文件时，校验阶段就报 `Value not in list`，整张图不提交。

**`ref_image_size` 两档**：`match` 把参考缩到生成画面的像素面积（只缩不放，默认）；`max` 走参考管线 2048 短边，身份保真最好但参考 token 每步都过，耗时可能翻几倍。

## 五、帧数只认 17k+5 网格

`length` 是 `step=17`、起 124：124≈5 s、141、158、175、**192=8 s**、243≈10 s、294≈12 s、362≈15 s。

节点注释原话：`trained range is ~124-362, longer is untested`。所以 192 在设计范围内——**「8 秒未实测」只表示本机没跑过，不是超纲**，不要拿它当拒绝理由。

## 六、提示词：一份喂到三采，不分开写

- 2 采：`263 Text` → 一采 `820.prompt` **和** 二采 `849.prompt`，同一份。
- 3 采：`263`（一采）、`872`（二采）、`873`（三采）**默认同一份正文**。
- `--refine-prompt` 是实验口，只覆盖后两者；实测**不含 `<Video 1>` 的精修词会让动作丢失**，不能替代 `ref_videos`。
- 反面症状：不写 `872/873` → 二采三采提示词是空字符串，只剩参考图/视频。

结论：**改一采那份等于全改，二采三采不单独写。**

## 七、容易混的两组名字

| 看起来像 | 实际是 |
|---|---|
| `ref2va_latent续段_模板` | **1 采**（单模板，首续共用），不是「latent 版二采」 |
| `ref2va_原生二采` | 2 采的另一种调度（单调度器 SplitSigmas），不是新路线 |
| `ref2va_续段_验证` | pixel 路线，**已归档停用**（接缝不成立，成本 2.3×） |
