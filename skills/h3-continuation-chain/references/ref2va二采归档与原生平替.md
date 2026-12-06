# ref2va 二采：为什么放弃，以及原生节点怎么重搭

> SKILL.md 已达 100k 字符上限，本文件只能靠 `linked_files` 发现。

## 一、结论（2026-11-09，实测闭环）

ref2va 那条「`H3RenderSegment` 12+4」的二采路线**已归档放弃**：

| 项 | 实测 |
|---|---|
| 成本 | 续段 740 s、首段 620 s（一采 512×960 约 260 s）→ 2.3–2.8× |
| 接缝 | 参数修对后（`tail=0` → 锚窗口 51..72）重叠区 PSNR **14.28 dB**，比「故意取错前段」的对照 15.62 dB 还低 |
| 根因 | 第二次采样的条件里**没有 VAE ref 块**：`H3ContinuousContinue.reference_image` 是 Qwen-only，场景图/参考视频只接到一采 |

归档：`视频生成/archive/2采_已放弃_20261109/`。**别按「调 tail 修接缝」重开。**

## 二、三个必踩的参数坑

1. **`manual_landing_tail_frames` 是「丢弃末尾 N 帧」不是「取末尾 N 帧」**。73 帧段填 34 → 锚窗口 17..39（段首重演前段第 17 帧，实测 MSE 173）。无冻结尾时填 **0**（→ 51..72）。
2. **`head_context_frames` 与 `handover` 必须接**：`handover` ← `H3ContinuousAnalyzeHandoverV14`（吃本段解码图）；`head_context` 首段 0、续段 = 锚帧数。不接 → 无 `handover_json`，拼接按猜的裁，成片每段开头重复约 0.9 s。
3. **视频 VAE 必须 fp16**。int8 版解码做帧填充，**每 3 帧重复一帧（26–33%）**，fp16 降到 1%。

## 三、要二采就走 ref 原生节点（同一机制，别搬 hybrid 节点）

`MiniMaxH3ReferenceToVideo` 输出 **`CONDITIONING` + `LATENT`**，原生带 `ref_images`(9) / `ref_videos`(3, 2–15 s) / `ref_audios`(3)，全是 VAE 编码的块。所以 hybrid 那套机制可用 ref 节点原样重搭：

```
ReferenceToVideo(ref_images+ref_videos) → positive + 空 AV latent
  → SamplerCustomAdvanced(high sigmas)      一采，停中间 sigma，不解码
  → LTXVSeparateAVLatent → MinimaxH3LatentUpscaler3D(1.5×) → LTXVConcatAVLatent
  → SamplerCustomAdvanced(low sigmas)       二采
  → MiniMaxH3RefineBlend(original=放大后未重绘, refined=二采, hold_frames=22)
  → 解码一次（fp16 VAE）
```

提速补丁都挂 MODEL 链，且两个 sampler 必须共用同一份打过补丁的 model；`TESpeedMiniMaxH3` 会跳步 → 锚定头可能漂，必须 A/B。

## 四、双链必须「A 接 A、B 接 B」

一采 latent（960×512）与二采 latent（1440×768）分辨率不同，而锚的行索引绑在 latent 网格上，跨分辨率报 `shape mismatch`（比值 = 放大倍数²）。所以：

- 一采存 `A`、二采存 `B`，各自 `LoadLatent(index=N-1)`；
- 二采那路要单独一套续接条件：`MiniMaxH3ConditioningUpscale(×1.5)` 升格 positive，再 `MiniMaxH3MotionContext(context_latent=B, context_length='22')`；
- 输出端用 `MiniMaxH3MotionContextTrim` 切继承头（段 2 输出 = 段长 − 锚帧），拼接**不再二次裁帧**。

hybrid 成功案例（`docs/archive_20261028/成功案例_双链latent续接_2段_20261028.md`）就是 A接A/B接B，重叠实测 56 帧。

## 五、耗时标定（4070 Ti，73 帧段）

| 配置 | 每步 | 备注 |
|---|---:|---|
| 一采 960×512（0.49 MP） | **35.4 s** | |
| 二采 1440×768（1.11 MP） | **60.7 s** | 像素 ×2.25 → 单步 ×1.71（指数 0.66） |
| 6+3 首段总 | **559 s** | 213 + 182 + 放大/两次解码/编码 164 |
| 8+4 首段总 | 620 s | 一采 12 步 ≈ 420 |

**6+3 只快 ~10%**：非采样开销占约 30%。对照直出 1440×768/6 步推算 ≈ 400 s，**二采的价值在显存与 latent 级无缝续接，不在画质**。

## 六、二采到底补不补细节

| 二采条件 | vs 纯 Lanczos 放大 |
|---|---|
| 只有一张 Qwen-only 参考图 | Laplacian 1.9–2.6×，**Tenengrad 0.99–1.11×**（只锐化） |
| 补齐 ref_images + ref_videos 块 | **Tenengrad 1.09–1.49×**（结构真的来了） |

判据用 **Tenengrad + 高频能量**，别只看 Laplacian。

## 七、未解：白发「碎裂」

发丝长线变短碎段，在**四个配置**都出现（0.49 MP/6 步、1.03 MP/6 步、0.49 MP/9 步、1.03 MP/12 步）→ 不是分辨率或步数的函数。判据：Canny 边缘连通段平均长度（参考图 101 px，生成 42–45 px）。未测变量：提示词措辞（`loose strands` 类词）、参考图风格（平涂线稿 vs 渲染图）。
