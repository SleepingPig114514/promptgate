# 段间偏色（漂移）与 latent 续接

## 一、像素锚为什么会漂

每段锚定的是**上一段成片的像素**，而模型要的是 latent：

```
读上一段 mp4 的 22 帧 → VAE 编码 → 生成 → VAE 解码 → 本段像素
                         ↑ 第1次偏移            ↑ 第2次偏移
```

关键推论：**「22 帧定死」只保证像素输入相同，不保证喂进模型的 latent 相同。**

并且这是个反馈回路——段 N 的起点就是段 N−1 的终点，偏差逐段继承叠加。任何补偿（`ToneCompensate`、`ColorMatch`、事后调色）都只是减小增益，不能断环。

## 二、先量再判，别凭观感归因

### 四个口径，错一个就会得出反向结论

**① 亮度/饱和用中位数，不用整帧均值。** 整帧均值把「主体占比」混进来了：生成段1 人物占 56%、源片 38%，白裙面积大一倍，均值就高出 46 灰阶，读成「画面偏亮」；换中位数复查，后续段收敛到 +1～+5，判词从「逐段变暗」翻成「首段偏亮后收敛」。

```python
g = img.mean(axis=2).ravel()
np.median(g)                   # 亮度（对构图不敏感）
np.percentile(g, [25, 75])     # 明暗分布，看对比是否被拉强
# 饱和同样用中位数，别用 HSV 通道均值
```

**② 接缝判「比值」，不判绝对值。** 接缝帧差 8.04 单看无法说好坏，要和邻帧比：

```python
near = [d(k) for k in range(s-3, s+4) if k != s]
ratio = d(s) / np.mean(near)          # < 1.3 正常
```

实测三段链三个接缝 1.25× / 1.16× / 0.95×——低于邻帧均值那个说明「比正常动作还平滑」。硬切是 50+，与 6 左右的运动帧差差两个数量级，**中间地带没有模糊空间**，不需要形容词。

**同一个指标在长链上会随段数单调恶化。** 8 段链（段长 90、步长 68、`drift_arrest=0.5`）7 处接缝实测 **1.06 / 1.11 / 1.21 / 1.41 / 1.43 / 1.51 / 2.20**：前 3 处过 1.3× 判据，后 4 处超，且逐处上升。成片在 12 帧抽检下仍看不出跳变——所以**「视觉过关」不能反推「数值安全」**，段数继续加会让末段接缝变可见。这条与上文「段内降幅递减、不是线性叠加」不矛盾：那是段内 L/S 中位数的漂移，这是接缝处的逐帧差比值，两个口径都在，汇报时分栏写，别合并成一个结论。

**③ 构图/景别变化必须对照源片同帧号。** 主体占比 56%→48% 不一定是生成在推镜，源片自己可能正往前走半步。同帧号并列量原片与成片（拼接后帧号 ≈ 源片帧号）：

| 帧 | 源片占比 | 生成占比 | 判读 |
|---|---:|---:|---|
| 36 | 38.12% | 56.09% | 首段人物偏大 |
| 71 | 39.87% | 49.57% | 收敛 |
| 174 | 42.23% | 48.55% | 仍偏大 6 个点 |

源片占比在**升**（人在走近）、生成在**降**，方向相反才叫「没跟随动作」；只看成片单边下降会误判成「镜头在推进」。

**④ 不要用两张静止帧脑补时间连续性。** 抽帧只能看「某一刻长什么样」，判断不了「中间有没有断」。手从胸前快速上举时，前后两帧姿态差异本来就大，肉眼比两张图得出「跳变」的假结论——必须算邻接帧差。同理，单帧看不出「动作没进展」，要数一段里姿态变了多少。

**⑤ 音画同步别用「画面帧差 vs 音频能量」的互相关。** 这一招在舞蹈/表演素材上不成立：实测三档十几段的相关系数只有 0.2–0.5、一半为负，最佳延迟在 −583 ms 到 +625 ms 之间**随机跳动**；真有系统性偏移时不会这样乱。拿它下「生成侧不同步」的结论一定是错的。

判定要用**离散可数的事件**：挑一个视觉上明确的动作点（拍手、跺脚、转身），在**输入切片**和**各档成片**里分别数它出现在第几帧，再与源片同点比对。

| 位置 | 拍手帧 |
|---|---:|
| 输入切片（三档同源） | 18–19 |
| 3 秒档成片 | 18（守住） |
| 5 秒档成片 | 18（守住） |
| 8 秒档成片 | 32（滞后 13 帧 ≈ 542 ms） |

两个指标给出矛盾方向时（例如「最大运动突变点」偏 +4，而「定点动作」偏 +13），**不要宣称「特定动作被拉慢」这种精巧结论**——先承认测量手段不足，按用户看到的事实走。整段平移是更常见的解释，而且能直接验证。

**整段滞后 N 帧的修法**：裁掉成片开头 N 帧，音频保持从源片第 0 帧取，两者就对齐。

```bash
ffmpeg -y -i 成片.mp4 -i 源片.mp4 \
  -filter_complex "[0:v]trim=start_frame=13,setpts=PTS-STARTPTS[v]" \
  -map "[v]" -map 1:a:0 -t <(帧数-13)/24> \
  -c:v libx264 -crf 10 -pix_fmt yuv420p -r 24 -c:a aac -b:a 192k 成片_修正.mp4
```

验证裁切是否真生效：取修正版第 N 帧与原片第 N+13 帧比，平均差应 < 1；与原片第 N 帧比则明显更大。只比「最大突变点位置」不可靠——删掉头部后前窗会冒出新的峰。

**裁帧是事后对齐；生成侧有正解：`MiniMaxH3AddGuide` 的 `audio` 口能把音轨钉在时间轴上。**

```
MiniMaxH3AddGuide(positive, latent, frame_idx, image?, audio?, vae?, audio_vae?)
  audio tooltip: Soundtrack to anchor starting at the same frame index,
                 cropped to the video's remaining duration.
```

它和 `H3RenderSegment.audios`（参考音频，模型自行发挥）**不是一回事**：`AddGuide.audio` 是锚定，画面必须跟着这条音轨走，音画同步在生成时就被钉住，不必事后裁帧补偿。

代价是放弃 `H3RenderSegment` 封装，回到 `MiniMaxH3ReferenceToVideo` + `AddGuide` + 手写采样——属于流程层改动，不是参数。只在「同一素材反复整段错位、事后裁帧顾头不顾尾」时才值得走。

顺带一条同族能力：`AddGuide` 的 `image` 口支持**多帧批次**（作为 clip 锚定并裁到 17k+5），所以单帧锚、22 帧锚、整段锚都能用它接；`frame_idx` 可为负（从末尾数）。

### 汇报口径：只给数字，不替用户下「有没有问题」的结论

交付时列可自己核对的量：接缝帧差÷邻帧均值、亮度中位数、主体占比与源片同帧号的差值、每段纯执行耗时。**不要写「这里跳变了」「逐段变暗」这类定性判词**——用户看的是成片，他一句「我没看出来」就把结论推翻，而且这三类错（抽帧脑补连续性、均值判亮度、不对照源片判镜头）会连着发生，之后所有判断都不再被采信。

数字明显异常时也只陈述事实与对照，让用户决定要不要当问题。

两条反直觉结论，量完再下判断：

1. **漂移方向可能是「向参考片收敛」，不是越接越差。** 把每段 L/S 与参考片同窗口的 L/S 并列，看差值随段号缩小还是放大。
2. **偏离最大的常常是首段，不是末段。** 首段没有锚可继承，模型按自身先验画，最容易成为异类；续段被锚和参考视频拉着走，反而互相接近。

所以「统一画面」的基准取**多数派段的中位数**——不是首段（可能是异类），也不是参考片。

用户在此类任务上的三条硬口径：

- **不拿参考片当统一基准。** 目标是生成结果彼此一致，不是复刻参考片的色彩。
- **不在成片后修。** 要的是模板层在生成时不出偏差；事后补偿会被判为「修结果」。
- **不把 N 段串成一条工作流。** 会丢掉断点续跑与任意段数。

### 接缝怎么量才对（对齐错了会误判整条路线）

有 N 帧重叠时，**不能用「段N 末帧 vs 段N+1 首帧」**。重放的是段 N 的**最后 N 帧这一段**，所以正确对齐是：

```
段N[L-N .. L-1]  vs  段N+1[0 .. N-1]        # L = 段长，N = 重叠帧数
```

两种对齐的判定会天差地别。同一次实测（L=73，N=22）：

| 对齐方式 | latent | pixel | 误读成 |
|---|---|---|---|
| 末帧 vs 首帧 | 33.08 | 35.87 | 「锚完全没生效」 |
| **重放窗逐帧** | **4.59** | **3.22** | 锚正常（<8 合格） |

错对齐时两段都判 FAIL、且 latent 看起来与 pixel 一样烂；对对齐后才看出 latent 略逊但都在合格线。**结论会被方法论直接反转，所以先对齐再谈好坏。**

判据阈值（重放窗均值）：`< 8` 锚已生效、`8–20` 部分生效、`> 20` 未生效；断链实测在 **60.90**。另外量一个「重放窗内部帧差」——越小说明越像静止重放，异常大说明窗内已被新内容污染。

现成脚本：`tools/seam_overlap_check.py`（按重叠窗对齐，同时给三组对照）。

## 三、根治路径：把送帧形态从像素换成 latent

**先划清它能治到哪一层（实测，别夸大）**：latent 只消除**接缝处**的 VAE 往返，让声明的那 22 帧真正等值；它**不消除整段渐变**。同一提示词同分辨率对照：像素锚段1→段2 ΔL=−14.18 / ΔS=+13.14，latent 段1→段2 ΔL=+10.24 / ΔS=+5.56 —— 量级同级，只是方向不同。整段慢漂要靠 `H3ChainToVideo.stabilize`。把 latent 当「治漂移」推销会翻车。

**三段链逐帧实测（73 帧/段，512×960，v7 提示词，drift_arrest=0.5）**——这是 latent 到底治住了什么的最干净证据：

| 帧 | 位置 | L | 相对首帧 |
|---|---|---:|---:|
| 36 | 段1 中 | 145.28 | — |
| 71 | 段1 末 | 130.21 | −15.07 |
| 72 | 段2 首 | **130.05** | −15.23 |
| 97 | 段2 中 | 125.29 | −19.99 |
| 123 | 段2 末 | 121.15 | −24.13 |
| 174 | 段3 末 | 120.05 | −25.23 |

- **接缝 71→72 只差 0.16**：锚把上一段末尾的同一水平原样交出去，接缝确实是焊死的。
- **漂移全在段内**：段内 ΔL 依次 `15.07 → 5.24 → 1.10`，**降幅递减、不是线性叠加**。所以「每接一段掉一档」是拿段均值算出来的假象——段均值把段内渐变摊到了接缝头上。判链长风险要看逐帧曲线，不要看段均值。
- 另一次两段链测出 ΔL=2.43 曾被当成「latent 压了 83% 漂移」，那是**两段的孤立值**：漂移只是被推迟，第三段就累积到与 pixel 同量级。少于三段的数据不足以判断长链。

前提硬事实：`MiniMaxH3ReferenceToVideo` **完全没有 latent 输入口**（只有 `clip/prompt/width/height/length/ref_image_size/vae/audio_vae` 与四组 `ref_*`）。要 latent 就必须换节点。

`H3RenderSegment` 是它的**完整超集**，参考能力一字不丢：

| 能力 | `MiniMaxH3ReferenceToVideo` | `H3RenderSegment` |
|---|---|---|
| 参考图 | `ref_images` 0–8 | `images` **1–9** |
| 参考视频 | `ref_videos` 0–2 | `videos` **0–3** |
| 视频音轨 | `ref_video_audios` 0–2 | `video_audios` 0–3 |
| 独立音频 | `ref_audios` 0–2 | `audios` 0–3 |
| latent 续接 | ❌ | ✅ `chain_state` |
| 像素/latent 切换 | ❌ | ✅ `H3ChainSettings.handoff_mode` |
| 漂移抑制 | ❌ | ✅ `H3ChainSettings.drift_arrest` |

### 节点组合

```
H3ChainSettings(model, clip, vae, audio_vae, sampler, sigmas,
                width, height, chain_seed, session_name, ref_image_size,
                handoff_mode, drift_arrest)                → settings
H3RenderSegment(settings, resume, prompt, seconds, handoff_seconds,
                seed_override, chain_state?, images?, videos?)
                                                          → video / chain_state / summary
SaveVideo(video, filename_prefix, format)                 ← VIDEO 直出，含音频
H3LoadSession(session_name, handoff_mode) → chain         ← 续段跨提交恢复
H3ChainToVideo(chain, crf, stabilize) → video             ← 自动拼接 + 成片级去漂
```

### 字段硬事实（都会踩）

| 字段 | 事实 |
|---|---|
| `handoff_mode` | `['latent','pixel']` 两档；pixel 没被废弃，是可选的一档 |
| `drift_arrest` | **只在 `latent` 生效**：tooltip 明写 "the pixel path has no latent to correct"。「保留帧锚 + 要漂移抑制」技术上不成立 |
| `H3RenderSegment.video` | 输出类型是 **`VIDEO`**（视频+音频一体），不是 `IMAGE`。接 `SaveVideo`，**接不上 `VHS_VideoCombine`** |
| `handoff_seconds` | 吸附到 **5 / 22 / 39 / 56 帧**；22 帧 = 0.917 s；建议不超过段长 1/5 |
| `seconds` | 吸附到 17k+5 帧网格 |
| `ref_image_size` | `['match','max']`。`match` 把每张参考缩到生成本身的像素量（只缩不放）；`max` 用参考管线的 2048 px 短边换最佳身份保真，但参考 token 每一步采样都参与，可能慢好几倍 |
| `resume` | 默认 `True`；指纹包含**前一段**，已渲染且设置未变则跳过 → 天然断点续跑 |
| `H3LoadSession` | 让续段仍可单独提交恢复 session，**不必把 N 段串成一条工作流** |
| `H3ChainToVideo.stabilize` | "Flatten the finished cut's slow drift away from its own opening" — 成片级去漂，且自己完成拼接，外部拼接脚本可退役。**有用范围 0.7–1.0，0 = 关**；官方限制 "This fixes colour only"（修不了身份漂移，那归 `drift_arrest`），增益封顶 ±25%，代价是一次额外解码、不占 GPU |
| `H3ChainToVideo` 的裁切 | **不裁重叠**：两段 73 帧拼出 146 帧。它只负责编成一个文件，重叠帧要靠别的节点或外部脚本处理 |

### 完整段 latent：先查这个口有没有

**动手前先查** `curl -s http://127.0.0.1:8188/object_info/H3RenderSegment`，看 `output_name`：

| 现状 | 输出口 | 完整 latent |
|---|---|---|
| 有 `latent` | `['video','chain_state','summary','latent']` | ✅ session 目录额外落 `seg_NN.full.latent.safetensors`（fp16，约 2 MB/段），可直接给二采或 `H3ContinuousSaveLatent` |
| 只有三个 | `['video','chain_state','summary']` | ❌ 只有 `seg_NN.tail.latent.safetensors`（22 帧尾锚） |

三输出口时根因：采样出的完整 latent 在节点内部直接 VAE 解码成 VIDEO，中间态不保留，`H3ContinuousSaveLatent`（要 `latent: LATENT`）接不上。**四输出口时这条已不成立**——`video_io.save_latent_full()` 会把整段 AV latent 写盘，与 `save_latent_tail` 的 22 帧尾锚并存。

| 节点 | LATENT 输出 | 能接 `H3ContinuousSaveLatent` |
|---|---|---|
| `H3RenderSegment` | 看上面 | 四输出口时 ✓ |
| `H3ContinuousStart` / `H3ContinuousContinue` | ✓ `latent` | ✓ |
| `MiniMaxH3ReferenceToVideo` | ✓ `LATENT` | ✓ |

**丢的是「段的母版」，不是续接能力**——22 帧尾锚已落盘，后续段的接力是安全的。真正的代价只有三条：

1. 重跑某段后无法精确回退到旧版本（新采样覆盖，旧 latent 没留）
2. 想换 VAE / 解码参数重解一次，必须整段重采样
3. 无法用 `H3ContinuousLoadLatent` 从某段完整 latent 直接续接

（**像素层拼接本身不是问题**：每段多一次编解码有风险但实测无碍，别拿它当论据——把完整 latent 的价值说成「减少拼接漂移」会被当场纠正，真实价值是母版可回滚。）

要补母版就换 Hybrid 链：`H3ContinuousStart` / `H3ContinuousContinue` 后接 `H3ContinuousSaveLatent`（`filename_prefix` + `clip_index`，输出 `latent_path` / `latent_info`），续段靠 `previous_latent` 串联，比 `H3RenderSegment` 多一道手工接线。`H3ContinuousSaveLatent` 的 description 原文：`Save the COMPLETE H3 AV latent plus non-destructive handover/head-context metadata for later continuation or seamless saved-chain stitching.`

### AUTOGROW 在 API 里的键名

`ref_images.ref_image_0` 这类写法同样适用于新节点：

```
images.image_0 / images.image_1
videos.video_0
video_audios.video_audio_0
audios.audio_0
```

## 四、提示词：锚进来的片段没有 tag

> 相关硬约束：**无锚的首段，角色只能靠提示词文字指定。** 只写 `appearance comes from <Picture 1>` 不够——实测该写法下模型直接照搬参考视频里的人（服装、发色全跟源片），因为「参考图是外观来源」是一句抽象指代，拼不过画面里占满屏的具体人物。首段必须写实外观（发色/瞳色/服装/鞋），逐词可查（`grep -c white|hanfu|golden` 不能是 0）。有锚的续段可以省，锚会带过去。**但占位内容必须现看参考图重写，不许沿用上一份提示词的占位**：一次直接沿用别段的四占位，实测出 6 处错——写了参考图里根本不存在的玉佩银链、发长少写一截（图里过膝到地面，写成到腰）、亭子方位写反（图里在左侧，写成右后方），还漏掉石灯笼与崖上松树。落笔前把角色图和场景图各过一遍视觉，外观分六项（眼睛/头发/衣物逐件/鞋/配饰/脸型）逐项对上；图里看不出的（鞋被裙摆遮）就不写，别补。

- 从上一段带进来的那截**没有标签**，给它写 `<Video N>` 会是**未解析引用**；`<Video 1>` 只能指 `videos.video_0`（参考视频）。
- 锚进来的开头必须用**散文**描述，例如「目标视频以同一连续镜头上一段结尾 N 秒的精确重放开场，并从那里直接继续」。
- **重放的开头区间里不能安排新动作**（Nothing new can be scheduled inside the replayed opening）。

### 换节点不改变动作精度（实测对照）

同一提示词、同分辨率、同参考素材：`H3RenderSegment`（latent）与 `MiniMaxH3ReferenceToVideo`（pixel）逐帧对照源片，**都是 7 帧里对 4 帧，错的那 3 帧错法也一样**。结论：

- 「动作跟不上参考视频」是 H3 模型 + 提示词的共同上限，**不是换 latent 引入的**；
- 反过来，为了解决动作不跟去换节点也没用。

### 素材职责边界：只有一半有官方依据

引官方原话前先确认**那段讲的是同一场景**。`docs/how-it-works.md` 的 *"Anchor the tail, don't reference it"* 讲的是**段间接续**（拿上一段当锚，结论是 ref_videos 不适合当锚），不能拿来给「动作迁移里 `<Video N>` 的职责」背书 —— 同一段话用在别的场景就是反例，被追问依据时会立刻穿帮。

写「每个输入管什么 / 不管什么」时可引用的官方原话只有两条：

- `ref_videos` 是 *reference* conditioning，**framing and the light carry over**，但重构的是「合理的延续」而不是复制像素（`docs/how-it-works.md`）→ 构图与光线归参考视频。
- `stabilize` **This fixes colour only** → 颜色归它，身份不归它。

「`<Picture N>` 只管外观、不管构图」是**推断**（官方没明文排除参考图），引用时必须标成推断。

### 生成露脚：先查自己提示词里的景别词

症状：参考图是全身三视图、原视频取景只到腰膝，生成却拉远到露脚。

**第一嫌疑是自己写的 `detailed_description`。** 六段模板的起手句常被写成 `[Shot 1] Fixed frontal full-body shot.` —— 这等于直接命令模型出全身，同一段末尾那句 `Framing and timing follow <Video 1>` 压不过它。先 grep 自己的提示词：`full-body` / `full shot` / `wide shot` / `establishing`，与参考视频的实际取景核对一遍。**这条是实测确认过的。**

确认不是自己的措辞，再剥夺参考图的构图话语权：

```
Framing, shot size and crop follow <Video 1> exactly: a mid-shot cropped above
the ankles, the feet are never visible in any frame. <Picture 1> defines
appearance only and never sets the framing, shot size or camera distance.
```

后一种归因（参考图构图先验压过 framing）与这种写法**都还没实测**，别当结论引用。

### 六段模板自查清单

改完提示词逐条核，每条对应一个可预见的失败：

| 查什么 | 失败症状 | 依据 |
|---|---|---|
| 景别词与参考视频实际取景一致 | 拉远、露脚、景别漂 | 实测 |
| 首段写实外观（发色/瞳色/服装/鞋） | 照搬参考视频里的人 | 实测 |
| 画面文字/水印/字幕显式排除 | 参考片自带字幕被复刻 | 实测生效 |
| 参考图是白底时显式排除那张底 | 白底可能被画进背景 | 推断 |
| `overall_soundscape` 写明是否继承参考片音频 | 声音有无不可控 | 推断 |

## 五、不换节点时的像素侧上限

- `ColorMatch(image_ref, image_target, method, strength)` 是 `drift_arrest` 的像素版思路。要点：`image_ref` 必须固定为**同一张绝对基准**（首段导出的帧），否则照样逐段累积。`method` 可选 `mkl / hm / reinhard / mvgd / hm-mvgd-hm / hm-mkl-hm`。
- `ToneCompensate.mode`：`frame_shift` **只对齐逐帧亮度**，不碰饱和度；要匹配整体色调得用 `gain_bias` 或 `lut`（只有 `lut` 才用到 `lut_bins`）。只看到亮度对得很准而饱和一路偏，就是这两者用错。

## 六、外部原版可借鉴与不可借鉴

`workflows/外部原版/无限长视频流.json`：5 段串一条工作流，`GetImageRangeFromBatch(-1,1)` **单帧锚**，`ToneCompensate` 的 `overlap=1`，**帧在内存里从 `VAEDecode` 直传下一段 `AddGuide.image`，不落 mp4**。

- 可借鉴：内存传帧，省掉 VAE 往返与落盘。
- 不可借鉴：它的 `ref_videos` **全空**（纯图文参考），接法不能直接套到视频参考任务。
- 它的三条 `ToneCompensate` 也全部指向「自己上一段」，同样会累积——不要当「不漂」的样板。

## 七、首段必须也声明 handoff，否则段 2 断链

源码 `H3RenderSegmentNode.execute` 的落盘条件是 `if pixel_tail is not None`，而 `take_tail(..., handoff)` 在 `handoff <= 0` 时返回 `None`。于是：

```
首段 handoff_seconds = 0
  → 不存 seg_01.tail.mp4，也不存 seg_01.tail.latent.safetensors
  → 段 2 的 H3LoadSession 读不到任何锚（_anchor_from_disk 的 latent 与 pixel 两条路都空）
  → 段 2 独立生成，画面与段 1 无关
```

**症状**：拼接成片帧数等于各段相加（73+73=146，不裁），逐帧 diff 在第 73 帧处突然冲到 50+（正常运动 5–12），肉眼看是一记硬切；同时段 2 的人物、构图跟段 1 毫无关系，容易被误判成「参考图失效」或「节点不认锚」。

**做法**：首段也给 `handoff_seconds` 声明尾窗（22 帧 → 0.924 s）。首段本来就没有前段可锚，那 22 帧由模型自己起头，但它会把尾 22 帧的 latent 落到 `session/seg_01.tail.latent.safetensors`，段 2 才接得上。

`_anchor_from_disk` 有 pixel 兜底（latent 侧车缺失时读 `tail.mp4`），**但首段 handoff=0 时连 tail.mp4 都不存在**，兜底也无处可兜。

## 八、产物形态（备份与核查要看对文件）

`output/h3_continuous/<session>/`：

| 文件 | 内容 | 量级 |
|---|---|---|
| `manifest.json` | 每段 key/length/handoff/seed/prompt/**signature**（latent 的 24 维 mean/std，`drift_arrest` 靠它算偏移） | 3–7 KB |
| `seg_NN.mp4` | 成片，**CRF 10**（近乎无损，比 VHS 默认大一截：73 帧约 4 MB vs 0.8 MB） | 4 MB/段 |
| `seg_NN.tail.mp4` + `.wav` | 尾窗像素锚 | 1.3 MB + 230 KB |
| `seg_NN.tail.latent.safetensors` | 尾窗 latent 锚，**fp16**，误差约 1e-4（比 VAE 往返低三个数量级） | ≈0.6 MB/段 |

**每段都带一条 aac 音轨，关不掉。** H3 是音视频**联合**生成：`LATENT` 里视频和音频一起采样（所以同时要 `video_vae` + `audio_vae`，插件里还有 `LTXVSeparateAVLatent` / `LTXVConcatAVLatent` 做分离）。提示词把 `overall_soundscape` / `non_diegetic_music` 写成 `N/A` 只影响**内容**，管不了**是否生成**——实测单段仍是 RMS −16.9 dB、峰值 −2.4 dB 的正常音量，不是静音空轨。

所以声音一律按「后处理决定」规划：成片要用原片音轨就在拼接时 `--audio 源片` 覆盖（段里的音轨直接丢，不必先清）；要静音就 `-an`。别指望在提示词里关。

**备份必须同时收 `.tail.latent.safetensors`**：只备份 mp4，续跑会静默退回 pixel 锚，latent 方案白做。session 在共享 `output/` 下会被清、被同名覆盖，所以 session 名带版本号（`<项目>_<路线>_v01`），并每段完成后复制进项目（`tools/backup_session.py`），且只复制不剪切。

## 九、迁移时的验证顺序

1. 先用 **API 格式**单段提交跑通（`node_errors` 为空且真实出片），再动 UI 模板——UI 的 `links` 落盘格式与子图旁路会静默出错，见 `ui转api转换.md`。
2. 首段用 `handoff_seconds=0.924`（见 §七），跑完先查 session 目录**有没有 `.tail.latent.safetensors`**。没有就先修这个，别急着跑段 2。
3. 跑段 2 后只量两件事：**接缝**（第 length 帧前后的逐帧 diff，硬切会冲到 50+）与 **L/S 相对段 1 的差值**。
4. 画面参数别单独看数值下结论：latent 版首段 L/S 天然更贴参考片，是因为角色被参考片整体带走了——同一次实测里它的 S 从 100.75 落到 75.16（v4 提示词补回外观描述后），数值「变差」其实是角色归位。数值要和抽帧一起看。
5. 模板复制着改，现有可用模板不覆盖。
6. **耗时要在同一口径、同一工况下比，否则会得出反向结论。**

   两个口径不能混：`run_segs.py` 的墙钟含提交、轮询、复制（≈310 s）；日志 `Prompt executed in N seconds` 才是纯执行（≈302 s）。拿前者比后者的纯执行值，会凭空造出「快 12 s」的假收益。

   实测（73 帧/段，512×960，带锚）：

   | 工况 | `Prompt executed` | 每步 |
   |---|---|---|
   | pixel 续段（3 次） | 304.61 / 298.25 / 303.49 | 39.07–39.99 s |
   | latent 续段（真带锚） | 298.12 | 39.54 s |
   | latent 首段（无锚） | 260.39 / 265.65 | 33.5 s |

   **结论：latent 接手续段不省时间**，差 1.3% 在噪声内。首段快 35 s 是「没有锚」省下的——少做了一次锚定与一次 VAE 编码，与 latent 无关。

   **不要拿「首段耗时」和「续段耗时」对比**，两者不是同一种工作；也不要拿「无锚的假续段」（读不到侧车、跳过锚定）当 latent 收益。要看收益去看 `每步` 那一列是否真的下降——它没有。

## 十、帧数网格 17k+5 与末段陷阱

`seconds` / `handoff_seconds` / `length` 全部吸附到 **17k+5**：

```
22, 39, 56, 73, 90, 107, 124, 141, 158, 175, 192, 209, 226, 243 …
```

官方依据（`MiniMaxH3AddGuide` 的 `image` tooltip）：`Multi-frame batches are anchored as a clip and cropped down to the model's valid clip lengths: 5, 22, 39… (17k + 5)`。

**切分时把末段帧数取成非法值 = 静默多出帧，不报错。** 源片 373 帧、段长 73（步长 51）往下切，末段落在 67（`(67−5) % 17 = 11`，非法），模型实际输出 73 帧。后果不是崩，而是三个数字互相矛盾：

| 量 | 值 |
|---|---|
| manifest 末段 `length` | 67 |
| 实际生成帧数 | 73 |
| `stitch.py` 按实际帧算的 `total` | 379（73 + 6×51） |
| `stitch.py` 复检 `probe_frames` | 371 |
| `--expect-frames`（manifest 口径） | 373，差 −2，**在 22 帧容差内通过** |

日志于是报 `拼接失败: 输出帧数 371 != 预期 379`，**但成片是对的**——完整解码无错、首尾帧可解、时长与源片差 0.08 s。

**判据**：`--expect-frames` 校验通过 + 完整解码无错 + 首尾帧可解 = 成片可用；日志里的「拼接失败」是自检口径混用（`total` 用实际探测帧数算，复检又用 `expect_frames`）。改脚本时让「给了 `expect_frames` 就只认它」二选一，别两套口径同时当硬性断言。

**切分侧的对策：末段往下对齐到 17k+5，且把取舍交给用户。**

非法末段（如 67）会被模型向上补到 73：多出的那几帧**没有对应源片参考**，模型自由发挥；同时各段实际生成帧数之和 ≠ manifest 之和，`--expect-frames` 与产物对不上。**往上对齐只是把这个偏差写进 manifest，问题没消失。**

往下取能装下的最大网格值（67 → 56、63 → 56），代价是成片比源片短几帧（22.458 s → 22.167 s，少 0.292 s）。

两种取舍的**损失性质不同**：向上 = 尾部几帧内容失真，向下 = 少几帧时长。陈述两者的成片帧数、与源片的差额、有无无参考帧，让用户选；**默认倾向向下**（宁可短，不让模型在没有参考的帧上编）。切分脚本的落点：末段走 `snap_grid_down`，吸附后若 ≤ 重叠帧就直接报错停——该段没有有效输出。

## 十一、挂动作迁移 LoRA：一个节点，三处接线

`minimax_h3_motion_transfer_v1.0_ref2va.safetensors`（592 MB，取 `base_loras_ignore/` 那份——作者文档写明 `training adapter V2 merged in`；根目录的同名 176 MB 版不带 adapter）。

**先验权重范围再选节点**（决定用 `LoraLoaderModelOnly` 还是 `LoraLoader`）：

```python
import struct, json
with open(p, "rb") as f:
    n = struct.unpack("<Q", f.read(8))[0]
    hdr = json.loads(f.read(n))
keys = [k for k in hdr if k != "__metadata__"]
# 全是 diffusion_model.* → 用 LoraLoaderModelOnly
# 出现 text_encoder.* / te_* → 才用 LoraLoader
```

实测：416 个张量全是 `diffusion_model.*`、rank 64、**text encoder 权重 0 个** → 必须 `LoraLoaderModelOnly`。用 `LoraLoader` 会把权重硬套到 CLIP 上，键名对不上，轻则静默丢、重则加载报错——症状是「LoRA 不生效但也不报错」。

接法（`H3RenderSegment` 链）：

```
UNETLoader → LoraLoaderModelOnly(strength_model=1.0)
                ├→ ReservedVRAMSetter.anything
                ├→ H3ChainSettings.model
                └→ BasicScheduler.model
```

**三个消费点全部要改，漏一个 LoRA 就不生效。** `ReservedVRAMSetter` 的输入口叫 **`anything`**（类型是 MODEL，但口名不是 `model`），按 `model` 去遍历输入的脚本会静静漏掉它——改完必须回读一遍「谁吃了新节点」：

```python
[f"{k}.{i}" for k,v in api.items() for i,vv in (v.get("inputs") or {}).items()
 if isinstance(vv,list) and len(vv)==2 and vv[0]=="806"]
# 应为 ['725.anything', '800.model', '804.model']
```

作者要求 `strength_model=1.0`，并在 DMD 8 步 / Euler-simple / CFG 1 上验证。用现有的 6 步 beta 也能跑，属于效果打折而非不能用；turbo 只是步数蒸馏，不加不影响能否加载。

**新 LoRA 落盘后必须让 ComfyUI 重新认列表**：`object_info/LoraLoaderModelOnly` 的 `lora_name` 里搜不到文件名就不能提交（节点下拉是启时扫描的）。

**动手前先备份，用副本改**：`workflows/_archive/<日期>_<改动名>/` 存 UI + API + snapshot 三份，记 md5 当回退锚点；并把当前可用模板的副本（如 `..._LoRA.json`）单独拿出来改，原模板冻结。

## 十二、二采（latent 放大 + 二次采样）

### 一采必须跑满，二采只接手尾段

```
BasicScheduler(steps=12) ──┬──→ H3ChainSettings.sigmas     ← 一采，跑到 sigma=0
                           └──→ SplitSigmas(step=8)
                                   ├─ high（止于 0.276）    ← 丢掉，一采不用
                                   └─ low （0.276→0）       ← 二采 sigmas
```

`H3RenderSegment` 内部把采样结果直接 `vae.decode()` 再返回 `samples`。喂它 `SplitSigmas.high`（止于 0.276）时，那个 `samples` 是**未收敛 latent**：节点自己解出来是满屏马赛克（`SaveVideo` 那个 512×960 中间产物，属预期、不是 bug），下游二采从它起步也救不回。

**`SplitSigmas` 切点算清楚再选 `steps`**：`high = sigmas[:step+1]`、`low = sigmas[step:]`。beta scheduler 实测（`ModelSamplingDiscreteFlow`）：

| steps | sigmas |
|---|---|
| 6 | 1.0, 0.909, 0.725, 0.501, 0.276, 0.092, 0 |
| 9 | 1.0, 0.953, 0.855, 0.725, 0.577, 0.424, 0.276, 0.146, 0.048, 0 |
| 12 | 1.0, 0.971, 0.909, 0.824, 0.725, 0.615, 0.501, 0.386, 0.276, 0.177, 0.092, 0.03, 0 |

`9 步 step=6` 与 `12 步 step=8` 的 high 段末值**都是 0.276** —— 只改 steps 不抬切点，等于白跑一次。

### 二采要再锚一次，且两个阶段锚的不是同一个东西

hybrid 参考实现（`外部原版/2采五段加速流.json`，子图封装）用 `GetImageRangeFromBatch(widgets=[-1, 1])` 取末帧，串起两套锚：

| 阶段 | 锚来源 |
|---|---|
| 段 N 一采 | **段 N−1 二采**的末帧（跨段，接上一段最终交付画面） |
| 段 N 二采 | **段 N 自己一采**的末帧（段内，二采在一采基础上精修） |

一采锚「上一段一采的 tail」而拼接用「上一段二采的画面」时，两端不是同一个东西，二采那几步的改动量会原样变成接缝偏差。

本线实测（73 帧 / 22 帧重叠，一采 12 步 + 二采 4 步，768×1440）：

| 阶段 | 接缝 PSNR |
|---|---|
| 1 采（`handoff_mode=latent`，`chain_state` 有锚） | **34.39 dB** |
| 2 采（guider 直接吃 `H3ContinuousStart` 的 cond，**无锚**） | **20.99 dB** |
| 参照：老基线 1 采 / 对照组 1 采 | 32.06 / 32.53 dB |
| 参照：源片自身重叠窗 | 41.58 dB |

**PSNR 与 §二 的「帧差均值」是两把尺子，阈值不能互换**（那里 `< 8` 合格是 0–255 平均绝对差，不是 dB）。用 dB 只在同批次内部比较，别跨口径引用阈值。

修法（**未实跑验证，只到方案层**）：二采照 hybrid 接一个 `MiniMaxH3AddGuide`——`positive` ← 一采 cond、`latent` ← 放大后的 `LTXVConcatAVLatent`、`vae`/`audio_vae` ← 加载器、`image` ← 本段一采末帧、`frame_idx` 按锚点取。`H3RenderSegment.video` 是 `VIDEO` 不是 `IMAGE`，取末帧要中间加一层（`VHS_LoadVideo` 读 session 的 `seg_NN.mp4` 再 `GetImageRangeFromBatch(-1,1)`），或给节点加 `images` 输出。

### `MiniMaxH3AddGuide` 两个参数别混

```python
def execute(cls, positive, latent, frame_idx, vae=None, audio_vae=None, image=None, audio=None):
    samples = latent["samples"]
    if not samples.is_nested or len(samples.tensors) != 2 or samples.tensors[0].ndim != 5 or samples.tensors[0].shape[1] != 24:
        raise ValueError("MiniMaxH3AddGuide expects a MiniMax H3 AV latent")
    if image is None and audio is None:
        raise ValueError("MiniMaxH3AddGuide needs an image or an audio to anchor")
```

- **`latent`** = 目标视频的 AV 画布（决定尺寸/帧数，必须 24 通道 nested）。**不是锚内容**。
- **`image` / `audio`** = 锚的内容，内部经 `vae` 编码成 latent，再钉进 `positive` 的第 `frame_idx` 帧。

「锚最终是 latent」和「这个口要传图像」两句都对，说的是不同层——别拿前者去否定后者的接法。

### 同名节点分属两个插件

`H3RenderSegment` / `H3LoadSession` 在 `ComfyUI-H3-Continuous`；`H3ContinuousStart` / `H3ContinuousContinue` / `H3ContinuousSaveLatent` / `H3ContinuousLoadLatent` / `H3ContinuousAnalyzeHandoverV14` 在 `Herrgotts-H3-Infinite-Continuation-Suite`，显示名前缀是 `H3 Continuous - … (Legacy v0.x)`。两套锚机制不同（前者 `chain_state` + `H3LoadSession` 读 session，后者 `previous_latent` 手工串联），**混接会静默丢锚**：续段照跑、画面正常、接缝跳。查归属：`grep -rl '"<节点名>"' custom_nodes/`。

### session 名非 ASCII 会被改写

`session.py` 的 `sanitize()`：`re.sub(r"[^A-Za-z0-9._-]+", "_", name)`。`y1y_2采_v14c` 落盘成 `y1y_2__v14c`。两个入口都会 sanitize 所以不会读错，但**日志里「session 不存在: …\y1y_2采_v14c」是假警报**——去看清洗后的目录。脚本回读 session 时先清洗再拼路径。

### 成本对照与命名（3 秒档 73 帧，同一素材）

| 配置 | 墙钟/段 | 出片 |
|---|---|---|
| 6 步单采 | 260 s | 512×960 |
| 9 步切 6 + 3 步二采 | 435.6 s | 768×1440 |
| 12 步跑满 + 4 步二采 | 570 s | 768×1440 |

二采按「每净增帧」算值不值，别只比单段耗时。**试模板时文件名别把提示词版本和模板版本混在一起**（`seg1_2采_v13` 与 `seg1_2采_v3` 同批出现时分不清哪个是提示词、哪个是模板）——前缀写清版本属于哪一层，或用 `_ok` / `_fail_<原因>`。

