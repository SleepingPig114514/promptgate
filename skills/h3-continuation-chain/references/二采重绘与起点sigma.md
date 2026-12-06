# 二采重绘：起点 sigma 怎么定，以及为什么调不动

二采是"放大后精修"还是"高 sigma 重画"，**只由二采采样器拿到的第一个 sigma 决定**。
这一点没搞清之前，换节点、换 LoRA、换提示词都不会让画面变细腻。

## 一、起点 sigma 的两个入口

| 做法 | 起点 | 说明 |
|---|---|---|
| `BasicScheduler(denoise=D)` 直连二采 sampler | **≈D** | 直接旋钮，推荐 |
| 一条 `BasicScheduler(denoise=1)` + `SplitSigmas(step=k)` | sigmas[k] | 等价但间接，起点取决于总步数与切点 |

`comfy_extras/nodes_custom_sampler.py` 的 BasicScheduler：

```python
if denoise < 1.0:
    total_steps = int(steps/denoise)
sigmas = calculate_sigmas(model.get_model_object("model_sampling"), scheduler, total_steps)
sigmas = sigmas[-(steps + 1):]      # 只留末尾 steps+1 个 → 起点 ≈ denoise
```

参考量级（同一条链）：总 9 步、切在第 6 步 → 二采起点 **≈0.276**，等于只收尾磨边；
`denoise=0.5` → 起点 ≈0.5；`denoise=0.25/0.50` 在 Hand-Tie-Clips 自家 refine 里对应
`[0.80, 0.63, 0]` / `[0.92, 0.80, 0]`（见其 `h3_ref_chain.py` 里 Universal Refine v2.1 注释）。

**参考实现默认值是重画级**：`refine_denoise=0.50`、`refine_steps=2`。也就是说"二采能补细节"
的那套实现，起点在 0.8–0.9，只有 2 步；而我们常见的 0.276/3 步在语义上根本不是同一件事。

## 二、别用 SigmaShift 当重画旋钮

`MiniMaxH3SigmaShift(shift_video, shift_audio)` 的实现是给 model 打 `model_sampling`
的 object patch（`comfy_extras/nodes_minimax_h3.py`）：

```python
m = model.clone(); m.add_object_patch("model_sampling", model_sampling)
```

它理论上会改 `model_sampling.sigmas`，从而改变同一 `SplitSigmas` 切点的实际起点。但把它串在
model 链上（`UNET → shift → LoRA → guider/scheduler`）实测**输出与不加逐像素相同**（逐帧 MSE 0.000）。

规矩：**先量再谈**。任何"改了调度"的实验，跑完先把输出与上一版逐帧 MSE 一比：

- MSE ≈ 0 → 改动没进采样链，不要讨论"效果好不好"；
- MSE 明显大于 0 → 才是真的改了行为，再看画质指标。

要"重画多少"就直接用 `denoise`，不要走 shift 这条间接路。

## 三、ref 类节点拿不到"本段一采"的条件锚

| 节点 | 参考输入 | 能不能带 latent 上下文 |
|---|---|---|
| `H3ContinuousStart` / `H3ContinuousContinue` | 只有一张 `reference_image`（Qwen-only，**无 VAE ref 块**） | Continue 有 `previous_latent` + `handover` |
| `MiniMaxH3ReferenceToVideo` | `ref_images.ref_image_N` / `ref_videos` / `ref_audios`（VAE 编码，真 ref 块） | 没有 |

所以两类能力只能拆开组合：**ref 块走 ReferenceToVideo，锚定走 MotionContext 串在它后面**。

Hybrid 模板的实际接法（别想当然）：

- 首段：一采与二采各自一个 `H3ContinuousStart`，**都没有 previous_latent**；
- 续段：一采 `Continue.previous_latent ← h3dual/A`（上一段一采），二采 `← h3dual/B`（上一段二采）。

也就是说**首段和续段都只有一条"一采→二采"通道：放大后的 latent 当初始值**，没有任何"本段一采"的
条件锚。跨段才有 22 帧锚，且是一采接一采、二采接二采。

## 四、MotionContext 的两个硬约束

1. `context_latent` 必须是**带音频流的 AV latent**。喂 `LTXVSeparateAVLatent[0]`（视频-only）会报
   `context_latent has no audio stream`；要用放大视频 + 原音频重新 `LTXVConcatAVLatent` 合流后的那份。
2. 分辨率必须与本次生成一致。一采锚用一采自己的 latent，二采锚用**放大后**的 latent；
   跨分辨率直接 shape mismatch（比值 = 放大倍数的平方）。
3. 窗口是 END-aligned，`context_length` 只有整 latent 步数可用（22/39/56 一类）；
   用它锚"本段末尾"会把尾巴钉成未重画的样子，而这段尾巴正是下一段的上下文——锚错对象会把"糊"传下去。

## 五、改调度的实验纪律

- 一次只改起点 sigma，其余（画布、seed、LoRA、权重、提示词）全部冻结。
- 结论只认**同一张图**的单变量对照；两张不同节点链的输出差异不能归因于某个参数。
- 记录要写"起点 sigma / 步数 / 画布 / 权重 / LoRA"四项，缺一项下次就得重推。
