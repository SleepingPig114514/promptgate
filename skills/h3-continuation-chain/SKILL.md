---
name: h3-continuation-chain
description: Use when 本地 H3 出片：续接链、参考图/参考视频换人换景、拼接与验收。
license: MIT
metadata:
  hermes:
    tags: [comfyui, h3, video, continuation, stitch]
---

# H3 续接链出片

本地 ComfyUI 用 MiniMax H3 出**超过单段上限**的一镜到底：首段生成 → 续段载入上一段 latent → 拼接成片。

## 两条线与模板

| 线 | 模板（工作区 + UI 双份） | 生成节点 |
|---|---|---|
| 二采 latent（Hybrid） | `00_2采latent_首段.json` / `_续段.json` | `H3ContinuousStart` / `H3ContinuousContinue` |
| ref2va（默认 `ref2va_latent续段_模板`） | `H3RenderSegment` |

**硬规则**：①提示词的约束句承重，删约束句会让身份/动作/机位一起退化（详见 `references/ref2va提示词与参考通道.md` §九）；②社区 LoRA 非即插即用，先读 `__metadata__` 确认配套 conditioning（§十）；③判谁在真正生成用 `SaveVideo` 反追；④步数与 turbo LoRA 必须配套，裸跑基座要 20 步（`references/步数与LoRA配套.md`）。

接缝/双链/Tenengrad → `references/二采接缝与画质判据.md`；槽位与分辨率 → `references/hybrid-模板槽位与分辨率.md`。

**拼接**：ref2va 掐固定 22 帧；Hybrid 省解码 + `StitchSavedChainV14` 自动掐。**`604.skip` 恒为 `L−22`**（成片是完整 L 帧，不掐），逐段递减会锚到上段中间姿态，症状是前 22 帧对、后面动作突然自由发挥。

**选段与耗时**：续段 ≈ `5.0×F−55` 秒、首段再减 32（F=段帧数）；短段更贵，每段约 107 秒固定开销摊不开。
**多采 1/2/3 采、模板三处存档、规则 25、耗时标定见 `references/多采路线与模板存档.md`。**

**二采**：一采跑满 sigmas（`800.sigmas` 直连 `BasicScheduler`）；未收敛的 `samples` 救不回。**重绘是否生效用逐帧 MSE 验**；`denoise`/步数绑定、参考 `match|max`、像素预算见 `references/二采重绘与参考分辨率.md`；锚点见 `references/二采锚点与插件归属.md`。

**2D 动画词条**：干净系与摄影感系互斥，须可指认且有改错症状 → `references/2d动画风格词条与节奏.md`。**步长波动** → `references/显存不足与步长波动.md`。

**段间偏色要从送帧形态治**：像素锚每段要走 VAE 编码→生成→解码，两次偏移且逐段继承；换 `H3RenderSegment` + `H3ChainSettings(handoff_mode=latent, drift_arrest)` 才断环，续段仍可单提交。事后调色只减小增益。详见 `references/latent续接与漂移抑制.md`。

**UI → API 转换有两类静默错**（`links` 两种落盘格式、子图内旁路节点引用不回溯），不报错但会引用到不存在的节点。见 `references/ui转api转换.md`。

**参数手册是交付物**：要的是照手册确认每个参数怎么填/怎么改/怎么查漏，不是脚本重构。四步见 `references/参数填写单.md`，每项一句可判断言。

**已验收的产物不要再验**：说「没问题」后是落档（模板双份、手册），不是重跑指标。开工前置、提示词四道判据、帧数口径、画幅/种子覆盖见 `references/跑前前置与参数覆盖.md`。

### 什么时候该多存一套模板

判据是**节点图变没变**，不是**任务变没变**：

| 改了什么 | 存不存新模板 |
|---|---|
| 步数、分辨率、段长、提示词、seed | **不存**，这些是参数，写进参数表 |
| 旁路一条链、开关一个节点 | **不存** |
| **生成节点换了**（`H3ContinuousStartV14` ↔ `MiniMaxH3ReferenceToVideo`）、拆合节点多一层 | **存** —— 这是不同的图，下次手拼一定会漏节点 |
| 一个任务一套 | **永远不存** |

命名按结构、不按任务：`ref2va_单段双采_API.json` 可以，`爻一爻_舞蹈复刻_模板.json` 不行。同一份 JSON 里另记 `_meta` 说明「为什么独立存在、与另一套差哪几处、哪几处相同」，否则半年后没人敢删也没人敢用。

**反向的错也要防**：把「换模型」当成「换方案」重写整条链——放大、二采、解码那些节点两边一模一样，重写等于亲手制造第二份要维护的副本。

**同一条路线只留一个定版，其余归档。** 判据是「这个模板的节点图能不能被定版完全覆盖」：能被覆盖（只差参数、只差首段/续段接线）就归档，别指望「留着以后可能有用」——同一个生成节点攒到七八个变体后，没人分得清哪个是当前有效的，改参数时照着旧的那份填，症状是「值全对但效果不对」。归档时 **UI 目录与工作区两份一起移**（只移一边会让 `check_templates.py` 报 md5 不一致，那个红是假信号），移进 `workflows\自制\_archive_<日期>_<主题>\`，别删。

### 改模板：整份复制，不要照着结构手拼

要基于一个跑通的模板做改动时，**`cp` 整份文件再改目标那几处**，不要「看着它的结构、在自己拼的图上照着接」。手拼会漏节点，而且漏的全是不报错的那种：拆合节点、同号音频参考、输出口选择——任务照样 `success`、规格全对，画面是碎片或软绵绵，一路要重跑排查。

判据：改完的图与源模板做**节点类型集合对差**，除目标改动外应为空。手拼的图往往从上百个节点缩到二十个，那个差值就是这次要踩的坑。

`cp` 之后只动这几类：尺寸、步数、提示词、参考图指向、以及明确要换的那一个子图。其余一律不碰——包括看起来没用但没旁路的加速节点。

**取证「某个历史产物到底用的什么参数」：mp4 的 `prompt` 格式标签里存着完整 API 图。**

```bash
ffprobe -v error -show_entries format_tags=prompt -of json <产物.mp4>
```

值是 `{"1":{"class_type":...,"inputs":...}, ...}`，逐节点逐输入可读。比翻 `/history`（会被轮换掉）和凭记忆重述都可靠；拿它和当前模板做节点集合对差，差异一次列全。`VHS_VideoCombine` 与 `SaveVideo` 都会写这个标签。

**`ResolutionSelector` 的输出不要手算。** 它按「宽高比 + 百万像素 + 倍数」算完还要吸附网格，9:16 / 0.5 MP / 64 实际是 **512×960**（长边 943 向上吸到 960），不是按「短边 512 × 16/9」推出来的 896。手算错一格，二采尺寸、解码尺寸、`align` 全部跟着错。可靠来源只有两个：把模板 `build()` 成 API 后读那个节点的实际输出，或者直接读已出片产物的 `ffprobe` 分辨率。

### 存下来必须是 UI 格式，而且两份

**API 格式（`{"1":{"class_type":...}}`）在 ComfyUI 界面里打不开、看不见、改不了，只有 agent 能读——当成模板交出去等于没归档。** 它只配做提交中间件（`run_shot.py` 运行时生成到 `temp\`）。

一份模板 = 两份 UI 格式文件 + 同 md5：

| 位置 | 路径 |
|---|---|
| 本体（界面里能打开） | `ComfyUI\user\default\workflows\<名>`（不带扩展名） |
| 工作区副本 | `视频生成\workflows\自制\<名>.json` |

**判据可机检**：`python tools\check_templates.py` —— 逐个查「工作区有同名文件 / 能解析成 UI 格式（顶层同时有 `nodes` 与 `links`）/ md5 与本体一致」，`--sync` 双向补齐。手工路径：改完模板后先写 API，再用 `tools\_archive_20261107\api2ui.py <api.json> --out "<UI 目录>\<名>"` 转一次，然后 `cp` 到工作区；窗口打开后先 `Ctrl+F5`，前端列表只在页面加载时拉一次。

**这条属于「交付物必须人能看见」，不只适用于模板。** 任何给用户的东西——片子、参数表、模板——都要落在他能打开、能改、能检查的形态上；只有 agent 读得懂的中间产物不算交付。

### 模板「固定」的三道验收（过了才算定版）

说「这个模板定版了」之前，三样都要真跑过，缺一样都只是「文件看起来对」：

| # | 验什么 | 怎么验 | 不过的症状 |
|---|---|---|---|
| 1 | 双份同 md5 | `python tools\check_templates.py` | 只有 API 那份 → 界面里根本看不到这个模板 |
| 2 | 转 API 不丢参数 | 用转换器把模板转一遍，**逐个检查子图内的 widget 型输入还在不在** | `VHS_LoadVideo.video` / `skip_first_frames` 直接消失，转换后只剩几个占位字符串；提交后用的还是上次的旧值或默认值 |
| 3 | **实跑等价** | 同一份参数，一路用「模板转出的 API」、一路用「手工构造的 API」各跑一发，产物**逐帧比 PSNR** | 转换器有 bug 时第 2 步可能看不出来（字段在、值错），第 3 步一定露 |

第 3 步判据用 dB：**逐帧 PSNR 中位 > 60 dB = 两发完全相同**；低于 45 dB 说明不是同一份图。它把「转换器对不对」和「模型随机性」拆开了——同 seed 同参数本该逐像素一致，不一样就一定是图不同；只跑一发看画面正常证明不了模板可用，参数被静默换成默认值时画面往往也正常。

### 续段到底靠什么保真：六个机制，按「有没有动作真值」取舍

问「续接靠什么接得上」「视频参考时哪些可以省」时按这张表答，不要笼统说「latent 续接」：

| 机制 | 在哪 | 干什么 | 有 `ref_videos` 真值时 |
|---|---|---|---|
| latent 交接 | `ContinueV14.previous_latent`（必填） | 把上段采样状态传下来 | **可省** —— 真值已提供动作对位 |
| 受保护上下文 | `ContinueV14.masked_context_frames`（39/90/141/192） | 上段末 N 帧锁为不可改动上下文 | **可省**，它是 latent 的附属机制 |
| 冻结尾巴检测 | `AnalyzeHandoverV14` | 判上段结尾是否静止、算安全裁剪点 | 生成时不用（裁剪点由重叠量确定），**验收时仍可用** |
| 末帧/首帧像素锚 | `ContinueV14.last_frame` / `PK.first_frame` | 把指定帧硬钉成 latent keyframe | 改成**首帧锚**（钉上一段末帧） |
| 画面交叉淡化 | `StitchSavedChainV14.video_crossfade_frames`（4 帧） | 拼接期软过渡 | **必须保留**，与生成方式无关 |
| 音频去爆音 | `StitchSavedChainV14.audio_crossfade_ms`（15 ms） | 拼接期去段首起音 | **必须保留**，同上 |

配两个开关：`duration_mode=Net New Content`（时长只算新增）、`audio_tail_carryover=Full Previous Tail`（音频尾承接）。

判据一句话：**有逐段动作真值 → 只留首帧锚 + 拼接期那两个；没有真值 → 六个全用。** 前半句成立是因为 latent 交接的主要功能是「传递动作」，而真值切片已经把动作钉死了，剩下的只有接缝对齐。

### 模板矩阵：按「节点能力 + 模型兼容」拆，不按任务拆

三个约束叠起来决定模板数，每条都有实测依据：

| 约束 | 后果 |
|---|---|
| `hybrid` 配 V14 系节点正常，配原生 `MiniMaxH3ReferenceToVideo` **一采就出彩色碎片** | 生成节点与 DiT 必须成套 |
| `ref2va` 节点有 `ref_images` + `ref_videos` 但**没有 `first_frame`**；V14 系有首尾帧/latent 但**没有 `ref_videos`** | 两条路线无法用一个节点图覆盖 |
| 放大二采要求 conditioning 同步放大（见排查第 7 步） | 放大器只属于有配套节点的路线 |

落地就是三套：

| 模板 | 生成节点 | DiT | 覆盖 | 接缝手段 |
|---|---|---|---|---|
| 参考文献/视频 | `MiniMaxH3ReferenceToVideo` | `ref2va_pruned` | 纯图强参考 / 换人换场景 / 视频参考逐段 | 首帧锚，或重叠切片 + airlock |
| 首尾帧首段 | `H3ContinuousStartV14` | `hybrid` | 要首尾帧控制的首段 | 无（第一段） |
| latent 续段 | `H3ContinuousContinueV14` | `hybrid` | 无真值的续段 | 六个机制全用 |

`PK_MiniMaxH3Combined` 同时有 `first_frame` + `reference_images` + `video`，若验通可把前两套合为一套（差一根 `first_frame` 线）；但 `ContinueV14` 的 `previous_latent` 是 required，**第三套换不掉**。

**有真值的多段任务里，每一段都是「首段」，不是「续段」**——各自有自己的源片切片，段间只差要不要钉上一段末帧。所以不要为「视频参考续段」再存一套模板，`first_frame` 接不接就够。

### ref2va 双采：一采和二采必须是两个生成节点

**`conditioning` 跟着生成节点走，所以一采二采共用一个 ref2va 节点 = 二采也带着 `ref_videos`。** 参考视频是给一采的动作真值，二采只负责在已生成的 latent 上放大精修，动作已经钉在里面了；再喂一遍视频只会把精修拉回「重新按视频重画」，而且白付一份参考帧的 attention 开销。

```
节点A: ref2va + ref_images + ref_videos      → ConditioningUpscale → guider(一采)
节点B: ref2va + ref_images only（不接视频）  → ConditioningUpscale → guider(二采)
```

`ref_images` 二采要留（`ConditioningUpscale` 就是为它设计的），`ref_video_audios` 同理也要断。判据：**手拼后逐个打印两个 `BasicGuider` 的 `conditioning` 上游，指向同一个生成节点就是错了。**

一采尺寸按「短边 512 + 画幅比例吸附 64 倍数」，二采自动 = ×1.5；不要为某个习惯尺寸去调倍率，也不要把一采推高（清晰度是二采的事）。对照表与推导见 `references/ref2va-native-reference.md`。

## 流程恒定，参数每次填

**流程**（不变）：首段 `StartV14` → 续段 `ContinueV14` 读上一段 latent → `StitchSavedChainV14` 从 handover 元数据裁剪拼接。节点、顺序、latent 传递、拼接依据，全都不随需求变。

**参数**（每次由需求给）：步数、分辨率、帧数、段数、seed。

两件事必须分开：**参数填错时不要改流程**——换链路只会丢掉手头验证过的机制，且新问题归因不了；**也不要把某次测试的参数写死成流程默认值**——那会让后续每次填错，而且错得看不出来（15 步就是这么来的：模板里一个中间值被当成默认）。

本技能后面给的具体数值都是**参考基线**，需求不同就按需求填，只需守住两条：帧数落在 `17k+5` 网格、有身体互动的镜头别降步数。

### 参数分两类，盯错一类就在无关的地方反复调

| 类 | 参数 | 判据 |
|---|---|---|
| **效果参数**（决定「参考/动作是否真生效」） | 节点版本与参考口落位（`qwen_reference_*` 是否真进 `minimax_refs`）、`strength`（FunControlNet 强度 0–1）、步数、提示词是否点名 `<Picture N>` | 这几个填错，画面出来的东西根本不按资产来，而且**不报错** |
| **工程参数**（只影响力清晰度与耗时） | 输出分辨率、二采倍率、LoRA 档位、latent 前缀 | 填错最多是糊或慢，参考通道的结论不变 |

**分辨率不是效果参数。** 把它当关键参数去和输入资产尺寸对齐，既不改动作也不改身份，只会把耗时推过超线性拐点。反过来，下半身不跟骨架时先动 `strength` 与步数，不要先换权重或改分辨率——那两项是工程旋钮，改了也不会把参考通道变强。

**先查台账再选档位，不要自己现算一个。** 参数表里列出的待测项（如某个竖版档位是否跑过）就是当前唯一的依据；自选一个「看起来更整齐」的尺寸，很可能正好落在已实测过的舒适档之外（见下节 0.52 → 0.59 MP 的跳变），白付几倍时间。

**段长/成本的账也在这一条里——先读现成的表，不要拿手上几档实测去外推。** `docs\任务计划模板.md` §3.3 有「每 1 秒成片要等多久」的实测拐点（8.00 秒 / 192 帧最低，含固定开销，4 步口径）。拿自己那两三档去自建成本曲线会算出**相反**的结论，因为口径根本不同：实测点可能是 6 步、固定开销也得自己估（估成 90 秒而不是实际十几秒，差 6 倍），再按帧数平方外推，短段就被算得格外划算。**用户说「每次我们算下来都是 8 秒是峰值」时，先翻这份表核对口径，别用自己的模型去推翻它。**

加了重叠之后拐点会**后移**（重叠量固定，段越长摊得越薄）：22 帧重叠下 8.00 s 与 10.12 s 几乎打平（21.1 对 20.9 s/有效秒）。所以 8 秒仍然是好选择，理由换成「拐点附近 + 接缝数少」——不必为了 1% 换成 10 秒。这一段是按文档表推算的，不是实测。

## 铁律：拼接必须走 `H3_续_拼接_API.json`

**不要用 ffmpeg 手工裁重叠再拼。** 每段生成时已把「本段该被裁掉几帧」写进 latent 的 handover 元数据，拼接节点直接读：

```python
end_frame = int(handover.get("handover_end_frame", frame_count - 1))
tail = int(frame_count) - (end_frame + 1)
stored = handover.get("landing_tail_frames")
```

手工拼接只能看图猜重叠帧数（实测猜 55、56 都错），猜偏就跳帧。真实裁切值 = `frame_count − handover_end_frame − 1`，实测首段为 `124 − 106 − 1 = 17`。

`chain.py` 里的 `out_frames = n * frames - 22 * (n - 1)` 只是**用于文件命名的估算值**，不是实际裁切量：三段 175 帧的成片实测 464 帧，公式算出来是 481。以节点从元数据算出的数为准。

latent 里可直接核对的值（实测，`format: h3_continuous_av_v8`）：

```
frame_count: 124          handover_end_frame: 106
landing_tail_frames: 17   context_frames: 39
masked_av_source_start_frame: 68      ← 重叠区起点
freeze_detected: False    detector_mode: stable_tail_consensus
lock_final_active_area_percent: 9.70
```

拼接调用：

```bash
python tools/run_api.py workflows/自制/H3_续_拼接_API.json \
  --set 4.latent_prefix=<output 下的目录名> \
  --set 4.first_clip=1 --set 4.last_clip=<段数> \
  --set 4.filename_prefix=<目录>/成片 \
  --set 4.video_crossfade_frames=4 --set 4.max_safe_tail_bridge_frames=2 \
  --label 拼接 --timeout 3600
```

`latent_prefix` 传**目录名**（相对 `output/`）会触发目录模式 `.*_(\d{5})\.safetensors$`，所以各段 latent 文件名前缀可以不同，只要**尾号连续**（`seg1_00001` / `seg2_00002` / `seg3_00003` 可用）。

## 重叠到底几帧：实测 56，不是 39

别按 `context_frames=39` 推成片长度。实测法（两段视频，零 GPU）：

```
段2第0帧 在 段1尾部做最近邻 → 落在 段1第68帧（差 2.36，其余帧 14–19）
124 − 68 = 56
穷举 k：比较「段1尾k帧 vs 段2头k帧」
k=56 平均差 6.28   ← 唯一最小值
k=55 → 18.92      k=57 → 19.42
```

**真实重叠 56 帧**（`= 17×3+5`，同族的网格刻度是 5 / 22 / 39 / **56**）。节点会把你设的 `context_frames` **向上补齐到网格**：设 39 → 实际吃 56。

拼接总裁切 = `声明的 head_context_frames + 17`（17 = 声明为 0 时它按 handover 元数据自己算出的 tail）。所以 2 段 124 帧：声明 39 → 出 **192 帧**（124+124−56，无重复）；声明 0 → 出 231 帧，残留 56−17 = 39 帧重复。用户看 231 那版「跳帧明显」、看 192 那版「顺」，差别就在这 39 帧。

**`H3ContinuousSaveLatent.head_context_frames` 必须接**：`forceInput` 的 INT，Clip 1 留空（=0），Clip 2 起给真实值，来源是 `Continue` 第 3 个输出 `actual_head_context_frames`（或一个 `PrimitiveInt(39)` 常量）。拼接节点**没有**这个输入，它读 latent 内嵌的元数据 → **改完必须重存 latent（重跑该段）才生效**，只改拼接节点的参数无效。用 `--resume-from` 只重跑续段即可，首段元数据本来就对。

### 定版参数：`context_frames="22"`、声明值也填 22

两档都实测过，规律固定为：

```
节点实际吃进的上下文 = context_frames + 17
拼接节点实际裁掉      = 声明值 + 17
⇒ 零重复的唯一条件：声明值 == context_frames
```

| `context_frames` | 实测重叠 | 声明值该填 | 两段成片 | 每段净增 |
|---|---|---|---|---|
| `"39"` | 56 帧 | 39 | 192 帧 | 68 帧（2.83 s）|
| **`"22"`（定版）** | **39 帧** | **22** | **209 帧** | **85 帧（3.54 s）** |
| `"5"` | 22 帧 | 5 | — | 102 帧 |

22 档实测：209 帧 / 8.71 s / 1440×768，相邻重复帧 0%，偏移 17/22/39 的重复对全为 0，接缝帧差 33.0 与邻帧 30.7/32.5/31.6 同水平（看不出接缝）。22 档是已定版的生产配置。

**三个新坑（都踩过）：**

1. **`context_frames` 是字符串枚举**，`object_info` 给 `['5','22','39']`；填整数 22 提交时整链被丢弃：`value_not_in_list: context_frames: 22 not in ['5','22','39']`。改模板时一律写 `"22"`。
2. **safetensors 元数据只能存字符串**。直接改 latent 的 `__metadata__.head_context_frames` 写整数 22，拼接节点会报 `invalid JSON in header: invalid type: integer '22', expected a string`。
3. **ComfyUI 有输出缓存**：只改元数据再提交拼接，会命中 `execution_cached`（1 毫秒返回 success 且不产出文件）。换 `filename_prefix` 才能真跑。改 latent 元数据后重拼只需 35 秒，比重跑一段省得多。
4. **改一个参数要同时改三处，否则「看着改了、跑起来还是旧值」。** 三处是：模板节点 widget（`widgets_values`）、由它重新生成的 API 图、以及**已落盘 latent 的内嵌元数据**。
   **`widgets_values` 之外还有一份 `widgets_values_named`，转换器在槽位数对不上时会读它。** 实测被它盖掉过的有三类：`LoadImage.image`（改完转换出来还是旧文件名）、`PrimitiveFloat.value`（界面 15 秒、转换出来 10 秒）、`ReservedVRAMSetter.reserved/mode`。所以改完必须**走一次 `build()` 并把生成的 API 输入打印出来核对**，只看模板 JSON 里那一行会以为改好了——本轮同一个坑踩了三次。实测把 `context_frames` 改成 `"22"`、也把已存 latent 的 `head_context_frames` 补成 `"22"`，却漏了图里那个常量节点（仍为 5），下一轮又回到「少裁 17 帧」。改完逐处 `print` 一次并对比，不要只看其中一处就宣布改好。

**接缝判定不能拿全片中位当基准**（这条推翻了早期结论）：全片帧差可能在一低一高交替（实测 2.9/7.7/5.1/8.4…，交替指数 100%），中位落在低谷侧，于是把正常峰值读成「接缝跳变 2.74×」。接缝要和它左右各 2–3 帧比；成因是模型时间压缩（约 3.35 像素帧 / latent 步）带来的每两帧推进量大小交替，不是接缝问题。

**改小重叠按「声明值 = 目标重叠 − 17」反推。** 实测映射：目标 56 帧 → `context_frames=39` + 声明 39；目标 22 帧 → `context_frames=22` + 声明 **5**（22 已在网格上、节点不再补齐，拼接按 5+17 只裁 22 帧）。想降到 1 帧做不到，两个原因叠着：节点把 `context_frames` 往下裁到 `17k+5`，最小合法值是 5；而且 1 帧只有位置没有速度（那正是像素锚段首停 2–3 帧的成因）。5 档可用率能到 96%，但上下文只有 0.2 秒，动量和音频交接都会变弱——**默认用 22**；用户问「能不能只 1 帧」时按这两条解释，不要许诺 1 帧。

### 段长的经济账：重叠固定 → 短段浪费一半

重叠量几乎不随段长变（固定 ~56 帧），所以段越短浪费越大：

| 段长 | 每段生成 | 净增新内容（22 档，重叠 39） | 可用率 | 首段 / 续段（实测） | 两段成片 / 耗时 | 每成片秒 |
|---|---|---|---|---|---|---|
| 124 帧（5 s） | 5.17 s | 3.54 s | **68%** | 4.2 / 6.5 分 | 8.7 s / ~11 分 | 1.23 分 |
| **192 帧（8 s）** | 8.00 s | 6.38 s | 80% | **8.3 / 10.3 分** | **14.4 s / 19.5 分** | **1.36 分** |
| 243 帧（10 s） | 10.12 s | 8.50 s | 84% | **11.9 / 15.4 分** | **18.6 s / 28.7 分** | 1.54 分 |
| 294 帧（12 s） | 12.25 s | 10.63 s | 87% | **16.0 / 20.1 分** | **22.9 s / 37.6 分** | 1.64 分 |
| 362 帧（15 s，网格上限） | 15.08 s | 13.46 s | 89% | 34.8 / 40.3 分 | 28.5 s / 75.1 分 | 2.63 分 |

**已定版定价（2026-10-28 三档实测，二采 1440×768）：目标 ≤12 秒走单条，>12 秒分段且每段 ≤8 秒（192 帧）。**

单条比分段便宜，所以能单条就别拼：单条 8 s 8.3 分（1.04 分/秒）、10 s 11.9 分（1.18）、12 s 16.0 分（1.31）；而同长度用两段拼是 1.36–1.64 分/秒。超过 12 秒只能拼，且 8 秒的**续段边际成本最低**（1.62 分/秒 vs 10 秒 1.81、12 秒 1.90）——段越长每个续段越贵，这是「每帧后处理恒定、但二采采样与初始化随帧数超线性」的必然结果。

**10 段 = 65.4 秒成片 / 约 105 分**（8 秒档）；同样 10 段换 10 秒要 154 分、12 秒 201 分。段数 ≥4 前要先验三项：跨段漂移、拼接节点多段处理、音频接点连续性。

**60 秒片的总耗时只能按「续段边际成本 × 段数」算，不能用两段平均外推**：`段数 = 1 + ceil((1440 − 首段帧数) / 净增帧数)`，`总耗时 = 首段 + (段数−1) × 续段`。两段平均把只出现一次的首段摊进均值，长片会严重低估——实测 10 秒档按均值算 63 分、按段数算 81 分，**差 18 分钟**；8 秒档 78 → 95 分。用户按这个数排生产计划，答错等于让他把一天排成半天。

**这张表只到 10 秒。15 秒档在同卡同图上实测崩溃**：二采每步 534–570 秒（243 帧档是 65 秒/步），首段实测约 36 分钟，3 段 58.8 分钟才出 12.25 秒片。所以「段越长越快」在 243 帧以后失效——**重叠账只在能跑完的前提下成立**。

**8 / 10 / 12 三档均已实测（画风锁定版，二采 1440×768）**：8 s 两段 19.5 分、10 s 28.7 分、12 s 37.6 分，接缝比 0.72× / 0.82× / 1.11×，重复帧全 0。**安全边界在 294 帧（12 s），越线在 362 帧（15 s）**：12→15 只多 23% 帧数，二采净采样 6.7→16.3 分、二采初始化 201→569 秒。早前那句「已测最大值 10 秒」已过时；准确的表述是「≤294 帧安全、362 帧越线，两者之间未细分」。用户会质问「你怎么确定是 10 秒的，你只是根据测试结果在猜吧」——回答必须区分「已测通过」与「未测边界」。

**崩的时候先看 GPU 利用率与功耗，不要归因 PCIe 或页面文件**：实测 362 帧档 `nvidia-smi` 读到 GPU util **100%**、功耗只 **168–185 W**（TDP 285 W）、显存 11.8/12 GB。GPU 打满却上不了功耗 = 在跑低效内核（长序列注意力退化），不是等搬运——真在等 PCIe 的话 util 会是 20–40%。日志里那几百条 `prepared for dynamic VRAM loading` 是伴生现象，不是主因。

5 秒档只适合调试（快、便宜）；出片段长按上面的定版（≤12 秒单条、否则每段 8 秒），别再用「出片用 10 秒档」这个已被三档实测覆盖的旧口径。用户问「10 秒怎么只有 8 秒」时按这张表答——丢的是交接重复，不是丢帧，也不算 bug。

**「8 秒一段效率最高」这条已经不成立。** 它属于单段生成时代；在 latent 续接上，重叠固定 39 帧 ⇒ 段越长可用率越高，效率随段长单调上升。8 秒现在只剩两个价值：单段失败代价可控、提示词时间轴好写（不是效率最优）。用户问「8 秒这个结论还能不能沿用」时按这条答。

**算力账要按成片每秒比，不能按每段比。** 每段算力 ∝ 帧数 ×（一采 0.5MP×6 步 + 二采 1.11MP×3 步）= 帧数 × 6.33 MP·步。折算每 1 秒成片：像素锚原版 1.00×（无重叠）、latent 10 秒段 1.10×、5 秒段@22 档 1.22×、5 秒段@56 档 1.82×。所以「latent 慢」大半是短段放大重叠造成的，不是机制本身贵——**比较两条路径必须先对齐段长**；fp16 解码的额外耗时属于画面修复成本，同样不能算进路径差异。用户问「双采原始路径和我们现在的路径差在哪」时，先给这张按成片秒的对照，再谈重叠、拼接位置、动量这三条结构差异。

### 速度定价：有上下文就慢，与窗口大小无关

四个实测点（同一张 0.5 MP 图、1440×768 二采、124 帧段）：

| 段型 | 上下文 | 一采每步 | 二采每步 | 单段合计 |
|---|---|---|---|---|
| 首段（作者像素锚图） | 无 | 13.3 s | 47.3 s | 303 s |
| 首段（latent 图，省解码） | 无 | 13.0 s | 45.0 s | **251 s** |
| 续段（`context_frames="22"`） | 实吃 39 帧 | **21.8 s** | **80.0 s** | 393 s |
| 续段（`context_frames="39"`） | 实吃 56 帧 | **21.8 s** | **79.6 s** | 393 s |

两条结论，都反直觉：

1. **成本是阶跃，不是线性也不是指数。** 无上下文 → 有上下文，每步 +70%；但窗口从 39 帧加到 56 帧（+44%），每步**一帧的差别都没有**。所以「把窗口压小来提速」是错的——压到最小档也不会快，决定成本的是「有没有进入续接模式」（带掩码 AV 上下文、锚定条件那一整套），**不是序列长度**。用户问「窗口影响多大、是线性还是指数」时按这张表答：平台型，低端（22 帧档）未实测。
2. **首段不比像素锚路线慢。** 同分辨率下首段 13.0/45.0 对作者 13.3/47.3，再加省掉的中间解码，首段反而快 52 秒。**换 fp16 解码器不是「为了画面牺牲速度」的理由**——它只影响解码那一步（约 20 秒，占单段 8%），不影响每步耗时。别再拿编码器解释「latent 慢」。

续段比首段总时长多 **57%**（393 对 251 秒），这才是 latent 续接的真实定价；按成片秒算，5 秒段 @22 档是像素锚的 1.22×。

**别用 int8 解码器换速度**：它每 3 帧重复一帧，而剩下那次解码是喂 `AnalyzeHandover` 做冻结检测的——把重复帧喂给裁切判定，等于赌接缝。省十几秒换接缝不稳，不划算。

### 提速：每段那次多余的解码是唯一能省的固定开销

latent 路线每段图里有两个解码，只有一个必须留：

| 解码 | 喂给谁 | 能否旁路 |
|---|---|---|
| `611:253 VAEDecode`（base 分辨率）| `AnalyzeHandover.images` | **不能**，handover 分析需要画面 |
| `612:116 VAEDecode`（出片分辨率）→ `VHS_VideoCombine` | 只写中间 mp4 | **能**：把 VHS 设 `mode=4`，`612:116` 没人请求、一起不执行 |

中间 mp4 驱动脚本从不读（只读 latent），代价是每段一次 1440×768 × 124 帧解码 + h264 编码，实测 **30–60 秒/段**。旁路后 3 段 = 3 个 latent + 1 个成片 mp4。

**旁路 VHS 之后，那一轮就没有 mp4——采样不算白跑。** 长任务前必须确认「至少有一个输出节点未旁路」，否则等了十几分钟只落两个 latent，看起来像白干。真遇到了**不要重跑**，直接从一个已落盘 latent 解码：

```
H3ContinuousLoadLatent(latent_path="<output 下的目录>", clip_index=N)
  → LTXVSeparateAVLatent → 输出 video_latent / audio_latent
  → VAEDecode(vae=minimax_h3_video_vae_fp16)  +  VAEDecodeAudio(vae=minimax_h3_audio_vae_fp32)
  → CreateVideo(fps=24, audio=...)
  → SaveVideo
```

`H3ContinuousLoadLatent` 返回的 `LATENT` 是嵌套 AV 张量（`LTXVSeparateAVLatent` 拆开），所以两条解码都要接；这一步只花解码时间，与重采样相差一个量级。把「输出节点未全旁路」写进提交前预检，与必填项、`node_errors` 同级。

**旁路的判定要认三种 mode，不是只认 4。** `mode`：`0` 正常执行、`2` 静音（never）、`4` 旁路（bypass）——**只有 `0` 会真写文件**。预检里写 `mode != 4` 会把一个 `mode=2` 的 `SaveVideo` 当成「有输出节点」，闸门全绿、跑完只落 latent。判据：出片节点用 `mode == 0` 逐个核，把结果打印出来。

### 省解码模板不许为了出片加解码节点，收尾走统一拼接

省解码的意义是**多段时每段省一次解码**（实测 294 → 251 秒/段）。给模板本身加回 `VAEDecode + SaveVideo`，等于把省下来的又付回去，而且每段都付一遍。

正确结构是**两段分离**：

| 阶段 | 做什么 | 有没有 mp4 |
|---|---|---|
| 采样（首段 / 各续段） | 只落 latent | 没有，这是设计 |
| **统一收尾** | `H3ContinuousStitchSavedChainV14` 读 latent → 解码 → 拼接 | 一条成片 |

收尾调用：

```bash
python tools/run_shot.py --stitch --latent-prefix <output 下的目录>/clipB --shot <成片名>
```

`latent_prefix` 传**文件词干**（`test_v14/B/clipB`），节点自己拼 `_00001`；`first_clip` / `last_clip` 给 0 = 到最后一个。它内部就是 `LoadLatent → 解码 → 按 handover 裁剪 → 拼`，跟手写的解码链等价但边界正确。

**预检的正确写法**：模板无启用出片节点 + 本次不是 `--stitch` → 提示「这是省解码版，跑完用 `--stitch` 收尾」，**不要报成错误、更不要去改模板**。写成「必须有出片节点」会把省解码整条设计判死。

**作者那条减不掉**：他靠 `ImageBatchMulti` 拼像素，每秒段必须解码（实测 10 个 `VAEDecode` + 6 个 `VHS_VideoCombine`）。所以「能不能省这次解码」是两条路线的**结构差异**，不是配置差异——用户问「哪个是白白做的」时按这张表答，别只说「没用」。

副作用与替代：没有段视频就量不了「段1尾 k 帧 vs 段2头 k 帧」。改从 latent 量——`safe_open` 取 `video` 张量 `(24,T,H,W)`，找使尾首距离最小的偏移 k，零解码且比像素法准。要临时看某段就把那个 VHS 打开跑一次。

**落成两套正式模板，不要只改一处 mode**：稳定版（带中间 mp4，`00_2采latent_首段/续段`）与实验版（省解码，`…_实验_省解码`）并存；驱动脚本默认走实验版，`--debug-mp4` 切回带 mp4 那套。实测差 **294 → 251 秒/段（-15%）**。命名要一眼分得清哪套是验过效果的——用户会追问「哪个是稳定版」，答错一次就得重新核对四份文件的哈希与 `mode`。改模板后必须重新生成 `_API.json`，并把两份同步拷进 `ComfyUI/user/default/workflows/`（自制与 UI 用 md5 对齐，只看其中一处会以为改好了）。

其余提速旋钮按代价排序（先零代价、再有损）：把基础 0.5MP 降到 0.4MP（二采自然落到作者原始 1344×768）→ 二采 3 步降 2 步 → 一采 6 步降 5 步。**别一次改多个**，否则出问题分不清是哪个造成的；`--disable-pinned-memory` 与 fp16 解码器不在可省清单里。

## 铁律二：显式传 `12.steps`，别裸跑 `run_api.py`

工作流模板里有两个**必须手写覆盖**的值，裸跑 `run_api.py` 会静默吃它们：

| 模板字段 | 模板值 | 不覆盖的后果 |
|---|---|---|
| `12.steps`（`BasicScheduler`）| **15** | 画面介于原生和 turbo 之间，看着「糊了一层」，最难归因 |
| `13.noise_seed`（`RandomNoise`）| **`678497667356297` 写死** | 所有测试共用一颗种子，画风异常也无法通过换种排除 |

`chain.py` 只覆盖步数，不覆盖 seed：

```python
NORMAL_STEPS = 20
TURBO_SHOTS = {"S07", "S09"}      # 纯运镜、无交互 → 快档；其余 20 步
"--set", f"12.steps={steps}", "--set", f"8.duration={round(frames / 24, 4)}"
```

**凡手动提交，`12.steps` / `13.noise_seed` / `8.duration` 一律显式写出。** 怀疑画风异常时，先确认 seed 不是模板里那颗——同一 prompt 连跑几次结果一模一样，就是 seed 没换。

**turbo 快档有两个，别一律用 4 步**：4 步 LoRA 是 R2V / Multiframe / Fun 的默认，**续接场景的 turbo 默认是 8 步 LoRA**（8 步明显优于 4 步）。续接链要快档就用 8 步，4 步只在纯运镜空镜上见过可接受结果。

优先走 `chain.py`（manifest 驱动，参数齐全）；只有调试单段才裸跑 `run_api.py`，那时手工补齐 `12.steps` / `8.duration` / `21.filename_prefix` / `21.clip_index`。

`run_api.py` 只在 `output/video/` 里找产物。`--set 18.filename_prefix=<子目录>/成片` 会把文件写到 `output/<子目录>/`，它便误报「没有文件产出」——去那个子目录找，别以为失败了。

**API 工作流 JSON 的顶层键必须全是节点**：加 `_meta` / `_note` 之类自述字段会被当成节点，提交直接 400 `{"type":"missing_node_type","message":"Node 'ID #_meta' has no class_type"}`。要留改动说明就写进文件名或项目的改动台账，不要塞进 JSON。

## 接缝：不要加交叉淡化

续段本来就在上段之后接续生成，内容天然连续。再叠 xfade 会把两帧混成软影，成片出现一段「虚化」。`video_crossfade_frames=4`（0.17 秒）是插件默认值，够用；手工做不要超过 4 帧。

## 参考图：V14 和 V1 走的不是同一个入口

这是选错版本会白跑一轮的地方。

**版本号往上走不等于能力往上走：`V13` / `V14` 把 `reference_image` 这个输入口直接删掉了。** `H3ContinuousStart` / `StartV1` / `StartV11`（`Continue` 三档同理）都带单张 `reference_image`；升到 V13/V14 后那个端口在图里消失，原来接的参考图整条线悬空——不是变弱，是**没有这个入口了**。所以**给成熟模板换节点版本之前，先用 `object_info` 把新旧两个类的输入清单各打一遍对差**：少一个端口是调参数补不回来的，只能换回旧版节点，或改走 `MiniMaxH3ReferenceToVideo` 的 `ref_images`。用户拿「我们老模板跑得好、你改完就不对了」来质问时，先跑这个对差，别先怀疑权重、步数、提示词。

同一件事的反向判据：**带版本号≠更新，裸类名≠旧**。`H3ContinuousStart`（无版本号）与 `StartV11` 都有强参考口，`StartV14` 反而没有——按「数字大的更新」去挑必然挑错。

| 节点 | 参考输入 | 实际代码路径 | 强度 |
|---|---|---|---|
| `H3ContinuousStartV14` / `ContinueV14` | `qwen_reference_1..9` | `clip.tokenize(prompt, images=...)` | **弱**：纯文本编码器 |
| `H3ContinuousStart` / `Continue`（无版本号 / V1 / V11） | `reference_image`（**V13/V14 已删此口**） | `clip.tokenize(prompt, minimax_ref_items=[...])` | **也是弱**：只是 `<Picture 1>` 视觉 token。`_prepare_qwen_reference_image` 注释明写 *"does NOT VAE-encode this image and does NOT put it in minimax_refs"* |
| `MiniMaxH3ReferenceToVideo`（ref2va） | `ref_images.ref_image_0..8` | `vae.encode` → `conditioning_set_values(cond, {"minimax_refs": [...]})` | **强**：参考潜变量，每次采样进 DiT |

**判据：先看落到哪个数据结构，再看节点名。**

| 落到 | 含义 |
|---|---|
| `clip.tokenize` 的 token | 语义，模型自己想象人物 |
| `vae.encode` → `minimax_refs` | 进 DiT 的参考潜变量，强 |
| `vae.encode` → `minimax_keyframes` | 像素级锚帧，最强但锁构图 |
| `control_video` | 结构 hint，管动作不管长相 |

**槽位名叫 `reference_image` 不等于它是参考生成入口。** `H3ContinuousStart.DESCRIPTION` 原文：*"Optional \<Picture 1\> is Qwen-only (no persistent ref latent)"*。按输入名或 tooltip 下结论会选错入口、整条线返工——这一条已实测踩过。

**快速判真假**：提示词不变，只把 `reference_image` 换成明显不同的另一张图（比如换成一张风景图）。人物长相跟着变 = 走了 DiT；人物不变 = 还在语义。

**数 `[H3-ref]` 行数 = 数真正进 DiT 的图数。** 接两张图（人物 + 场景）就该出现两行 `[H3-ref] ... -> minimax_refs`；只 grep 到一行却报「两张都进了」是自欺——另一张要么没打补丁、要么那一槽的连线在中转节点上断了。提交后 30 秒内先数行数，再谈画面。

### 改模板里的「参考图指向」：必须穿透 SetNode/GetNode 变量池

参考图在 UI 图里常经变量池中转：`LoadImage(51) → SetNode「图像1」→ 各 GetNode「图像1」→ 生成节点的参考口`。从目标端口反查 links 拿到的是 **GetNode 的 id，不是 LoadImage 的 id**。

按 GetNode 去改 `widgets_values`，会把它的变量名（`["图像1", …]`）覆盖成文件名，变量池这一对就废了——**该端口在 `build()` 之后静默消失**（API 里根本查不到 `qwen_reference_1`），而症状读起来像「参数没填」，实际是连线被改坏。

正确做法：反查到 `GetNode` 时读它的变量名 → 找同名 `SetNode` → 再取 SetNode 的上游，才是真正的 `LoadImage`。判据：改完 `build()` 一次，把目标节点上每个 `reference*` / `qwen_reference*` 端口逐个打印出来，**同时打印它指向的源 class_type 与 `LoadImage.image`**；出现 `None` 或指向 `GetNode` 就是没穿透。

**同一个道理适用于断言本身：解析逻辑改完必须跑正例 + 反例。** 正例通过只证明它没挡路；反例（故意把端口指向另一张图）必须被拦下。只跑正例时，断言的 bug 和正确行为长得一模一样——实测就是正例「全部通过」，而两个参考口里已经少了一个。

**「参考位有几个」和「参考有多硬」是两个问题，别混答。** 未打补丁时 `qwen_reference` 最多 9 个但全弱，`reference_image` 只 1 个。**打了 v1.3 补丁后 9 个 `qwen_reference_1..9` 也会全部进 `minimax_refs`**——实测接两张图（人物 + 场景）时日志出现两行 `[H3-ref]`，即两图都进了 DiT。要接多图就用 `H3ContinuousStartV13` / `H3ContinuousContinueV13` 的 `qwen_reference_1..9`（**V13 的时长参数是 `duration`（秒），不是 v0.x 的 `length`（帧）；返回多一个 `picture_map`**），**不要自己给 v0.x 加 `reference_image_2/3`**：V1/V13 都继承 `H3ContinuousStart.build()`，改基类签名会破坏子类 override（LSP 报 `reportIncompatibleMethodOverride`）。源码判据：`qwen_guides.py` 的 `MAX_QWEN_REFERENCES = 9`（默认只露 1 个，界面上点加号逐个长出），以及 `nodes.py` 里 `_tokenize_v13_picture_presentation` 的注释——「this helper never adds anything to `minimax_refs`」「does NOT VAE-encode this image」。所以用户说「参考图口不够、想把多视图拼成一张」时，先分他是哪条入口：V1 单口要塞多图得改 Autogrow；V14 九口但全部只是语义，锁身份仍得靠那一个 `reference_image`。

`minimax_ref_items` 内部（`comfy/text_encoders/minimax.py`）做的是 `add_text("<Picture N>: ")` + `add_vision(...)`——本质是**文本编码器层的视觉 token**，不是 DiT 参考 latent。所以它和 `previous_latent` 不冲突，可同时用。

实际差别在**权重训练时见过什么**：

| 模型 | 训练条件 | 对参考图的利用 |
|---|---|---|
| `fl2va` | 首帧/尾帧 | 弱，抓大特征够用，微妙细节会偏 |
| `ref2va` | `<Picture N>` 多参考 | 强 |

**节点能力边界（实测，逐个 `object_info` 核过）**：

| 节点 | `ref_videos` | `first_frame` / `last_frame` | `previous_latent` |
|---|---|---|---|
| `MiniMaxH3ReferenceToVideo`（ref2va） | **有**（≤3 段） | **无** | 无 |
| `H3ContinuousStartV14` | 无 | 有（都 optional） | 无 |
| `H3ContinuousContinueV14` | 无 | 只 `last_frame` | **required，关不掉** |
| `MiniMaxH3ImageToVideo`（fl2va） | 无 | 有 | 无 |
| `PK_MiniMaxH3Combined`（PlagueKind） | **有**（`video` 单路，2–15 s） | **有**（都 optional） | 无 |
| `H3RefChain`（Hand Tie Clips） | **有**（`reference_video_file` + 第 2/3 路） | 有（`start_image_file` + `last_frame_guide`） | 内部自己管，不暴露 |

**三条推论，问「能不能既用参考视频又用首尾帧」时按这张表答**：

1. **在 Herrgotts 续接链 + 原生 ref2va 这一对里做不到，不是整个生态做不到。** `PK_MiniMaxH3Combined` 同时有 `first_frame`/`last_frame`/`reference_images`/`video`/`references`/`mods`；所以要「参考视频 + 首尾帧」不是没路，是自己选错了节点。**写「H3 做不到」之前先把全部带 `clip` 的生成节点列一遍**（实测 18 个），别只核了手上那两三就下结论。
2. **`ContinueV14` 的 `previous_latent` 是 required，不是可选。** 想「关掉 latent 只留首尾帧」必须换成 `StartV14`（每段都当首段跑），不是把连线拔掉——拔掉会在校验阶段被拒。
3. **ref2va 节点本身不能续接**，所以「参考视频 + latent 续接」这条组合在节点层面也不存在，只能靠重叠区对齐。
4. **`MiniMaxH3ReferenceToVideo` 没有 `model` 输入**（它只接 `clip` / `vae` / `audio_vae`，模型走 `BasicGuider`）。所以它的 conditioning 与任何 **model patch**（FunControlNet、LoRA、注意力 patch）**天然可叠加**——两者在不同通路上，不需要、也不应该为了共存去改链。判断「某两个能力能不能一起用」时，先看它们是否竞争同一个输入口：争同一个口才是互斥，走不同通路则不是。

### 先看 `H3RefChain`：它就是你手拼的那一整套

`ComfyUI-Hand-Tie-Clips` 的 `H3RefChain` 一条节点包含：多段链（`chains` 1–7）、每段时长（`duration`）、重叠（`overlap`，默认 **0.9 s**）、参考视频（`reference_video_file` + 第 2/3 路）、首图与末帧引导（`start_image_file` / `last_frame_guide`）、文本编码器定位（`pin_to_qwen`，默认 `last frame`）、二采（`refine_steps` 默认 2 / `refine_denoise` 默认 0.5）、末尾放大（`upsample`）、换人（`swap_script` 六字段契约 + `swap_refs`）。

手工拼这条链时，真正在解的都是它已经解掉的问题：段间重叠多少、上段结尾怎么告诉编码器、二采力度、放大放哪一步。**遇到「多段 + 参考视频 + 接缝」需求，先评估它，再决定要不要自己拼**；手拼的唯一优势是完全可控，代价是每个接缝参数都要自己验一遍。

两条可当作旁证的参数注释（作者自己写的）：

- `overlap`：“How much of the previous hop each hop continues from. **0.9 s is the default and usually right.**” ⇒ 重叠量就是 0.9 s 量级（≈2 个 17k+5 刻度），与本技能里 22–39 帧的实测一致。
- `duration`：“A shot can set its own. **Judge joins at 8 s or longer; 5 s is too short to stitch.**” ⇒ 与「重叠固定 → 短段浪费大」同一结论，但它说的是**拼接质量**而不只是效率：5 秒段的头上下文占比高到接缝判定本身不可靠。

**有参考视频时的多段拼接，社区三条实现都用「重叠 + 裁掉」，没有一条靠 latent 猜**：MacroSony 链式换人取上一段**最后 22 帧**当 context 视频（并注入 chroma 噪点 taper 防清晰度衰减）、TimelineDirector 每段开头留固定 Guide 重叠区、SW-H3Segments 用 `anchor_frames=5` 在 latent 域锚定后拼接。判据：**参考视频已提供逐帧真值，续接的作用退化成「对齐接缝」而不是「传递动作」**——所以不要再按「没有真值所以要 latent」的思路配这条路线。上游真值越强，越该用已知重复段精确裁切，而不是让模型猜。

`ref_videos` 每条**必须 2–15 秒**，所以想拿「上一段最后若干帧」当衔接参考时至少要取 2 秒（48 帧），取不到 22 帧那么短；多给一路会再抬升每步耗时，先按单路跑通再谈。

**要「原生参考 + latent 续接」并存，必须给插件打补丁**：V1 节点的 `reference_image` 天生只走 token，靠换权重（`unet_name=minimax_h3_ref2va_*`）也补不上这条通道——权重对了但条件里没有 ref latent，照样是语义。

本机已改 `Herrgotts-H3-Infinite-Continuation-Suite/nodes.py` 三处：新增 `_image_ref_block(image, width, height, mode, vae)`（`vae.encode` → `{"kind":"image","latent_h","latent_w","latent"}`）、`H3ContinuousStart.build` 的 v1.2 分支与 `H3ContinuousContinue.build` 各在 `conditioning_set_values` 时把该 block 追加进 `minimax_refs`。`previous_latent` 不受影响。

**两个必须知道的副作用**：
1. `H3ContinuousContinue` 原有的 `minimax_refs` 装的是**音频续接上下文**，只能 `list(...) + [block]` 追加，覆盖会让音频断。
2. **插件重装/升级会把补丁静默冲掉**，参考图无声退回语义，不报错、画面只是「这个人每次都长得不一样」。升级后必须重打，并按上面的「换图判定法」验一次。

**V1 `Continue` 的 tooltip 会骗人**：`reference_image` 标着 “Optional **Qwen-only** identity/style reference”，但 `build()` 在 `reference_image is not None` 分支里调的是 `clip.tokenize(prompt, minimax_ref_items=…)` —— **原生 ref2va 入口**。据 tooltip 下结论会误判成「续段只能用语义参考」，进而错选 V14、丢掉身份强度。**读 tooltip 之后必须再看 build() 的实际分支。** 同时 V1 `Continue` 返回 5 个值，第 3 个是 `actual_head_context_frames`，正好接 `H3ContinuousSaveLatent`。

**每段都要重新注入同一张参考图，不能只给首段**：`previous_latent` 传的是时序，段数一多身份会累积漂移；`reference_image` 每段独立 tokenize，等于每段把身份锚重置一次。分工固定——**latent 管「接着动」（动作/动量/音频相位，实测移交 47 帧的状态量），`context_frames` 管「画面连续」（39 帧实际上游画面），`reference_image` 管「还是这个人」**。所以问「都有 latent 了为什么只取 1 帧」时答案不是 1 帧：走 latent 的图里没有像素锚，`reference_image` 接的是**用户原始资产图**（不是上一段末帧，不绕二次编码），真正扛时序的是 39 帧上下文 + latent 状态。作者原版 2采 的 `GetImageRangeFromBatch(-1, 1)` 确实是 1 帧，那条是像素锚，两者不是同一个东西——用户拿「作者取 1 秒」来质疑时，先核文件：取 24 帧（`ImageFromBatch(-1, 24)`）的是他另一个长视频工作流，且他自己已退回单帧。

**V1 的 `reference_image` 是单张 `IMAGE` 输入**，只吃得下 1 张参考图（ref2va 节点的 `ref_images` 才有 ≤9 槽）。要多图得改成 `io.Autogrow`，改动比解除首尾帧强制大；先用单图（三视图信息最全）验证效果，再决定值不值得扩。

**槽位不对称 ⇒ 风格锚该放哪，是一个要问用户的选择，不是能自己定的细节。** 实测结构里 `H3ContinuousStart.reference_image` 只有 1 个（接三视图）、`MiniMaxH3ReferenceToVideo.ref_images` 有 9 个，所以「一采只看得到三视图、看不到画风图」是**结构限制**，不是接线漏了——别把它当 bug 去修。两条路代价不同：

| 做法 | 得到什么 | 失去什么 |
|---|---|---|
| 一采保持三视图，风格图只进二采 | 身份最稳 | 基础画面靠提示词描述画风，视觉锚弱 |
| 一采改接「同角色的风格插图」 | 画风最贴（那张图本身就是这个角色） | 三视图的正面/侧面对照丢失 |

用户说「参考这张的画面风格」时，先把这张图复制进 `ComfyUI/input/`（中文名可用），再接一个空槽，然后把上面两条摊给他选。

**参考可以一张都不给。** 原生 `MiniMaxH3ReferenceToVideo` 的 `ref_images` 是 `optional=True`、`min=0`，全部空着就只送文本条件，不报错——但那是拿 `ref2va` 权重跑它没训过的模式。**三种权重里只有 `hybrid` 是双模的**（fl2va 打底 + ref2va 的 adaln 第 25–49 层），同一条链里可以让需要锁身份的段灌参考、纯风景段不灌。`fl2va` 不收参考图，`ref2va` 纯文本属于勉强可用。

**V1 原版 `first_frame` / `last_frame` 是必需输入**，纯文生场景填不了——硬喂一张角色设定板当首尾帧，设定板的白底与构图会渗进画面（实测画面里冒出设定板的黑峰轮廓）。改插件两处即可解除（约 30 行；改法、重启验证、剩余未验证项见 `references/ref2va-native-reference.md`）。改完 `object_info` 里两参数落到 `optional`，`H3ContinuousStart` 才能纯文生 + 原生参考。

## 动作迁移（换人换场景）：先选路线，再谈材料

**先列清楚要复刻几样东西、各走哪条通道，漏一条就变成「只有动作、没有身份」。**

| 要复刻 | 来源资产 | 通道 |
|---|---|---|
| 动作 | 参考视频 | `control_video`（SDPose 骨架 + FunControlNet） |
| 人物 | 角色图 | `ref_images[0]` → `minimax_refs`（或补丁后的 `reference_image`） |
| 场景 | 场景图 | `ref_images[1]`，提示词用 `<Picture 2>` 点名 |
| 配乐 | **按任务指定，没有默认值** | 模型本身会生成音频。要「保留原片音轨 / 配乐不换」才用 `ref_video_audio` / `ref_audios`，或解码后 ffmpeg 贴原音轨。**走 `ref_videos` 时同号 `ref_video_audios.ref_video_audio_k` 接不接，是个待定项，别当定论讲。** 已核实的机制只有一条：接了之后 `_encode_ref_audio` 把它编码成 `audio_latent`，`minimax_refs` 里那个块的 `kind` 从 `"video"` 变成 `"video_audio"`，模型走的路径确实不同。「音频驱动动作力度、缺了就软绵绵」是推论，**没有 A/B 证据，用户已明确判断音频不影响、问题在参数节点**。要验就单变量：同 seed 同提示词，只加/不加这一路。详见 `references/ref2va-native-reference.md` |

只喂人物图不喂场景图，场景就全靠提示词文字，画风一饱和就与参考图脱节；不喂音轨，每段各自生成环境声，拼接处必断。**四项资产都在手上却只接了一项，是最容易被判「白做」的浪费。**

### 开工前先把这张表填满，填不满就不许提交

拿到任务先列要素（人物 / 动作 / 场景 / 配乐 / 运镜 / 时长结构），逐行指定通道再动手。**有任一行是空的，就当场说明缺什么或做不到，不要「先跑一版试试」**——跑完才发现少接一路，白烧一轮 10–15 分钟，而且用户会判成「所有工作都白做」。这条比技巧重要：任务规模由用户给的素材定，通道清单由模型能力定，两样都填满才算方案成立。

**提交前还要核资产是否已归档进项目，而不只是躺在 `ComfyUI/input`。** `input` / `output` 都是共用中转区（托盘没传 `--output-directory`，无法按子区切换），会被清掉、也会拖慢后台索引。核法：**按内容哈希（md5）比对项目 `01_参考` 下的文件，不要按文件名**——归档时通常会改成中文语义名（`char_ref_3view.png` → `角色1_三视图.png`），按名比会把已归档的判成未归档，反而又复制一份。同一个哈希就是同一张图，名字无关。

这类检查要**正反例都跑**：正例（项目里有副本）必须放行，反例（只在 `input` 的图）必须被拦下并说明该归档到哪。只跑正例等于没验——断言写错和正确行为长得一模一样。

### 通道有没有生效，必须有可断言的证据

参考图真正进了 DiT 的唯一自证是 conditioning 里出现 `minimax_refs`。给 `_image_ref_block` 加一行 `[H3-ref] reference_image -> minimax_refs latent_h=.. latent_w=..`，跑起来 30 秒内 grep 得到就算过，grep 不到就是又退回语义了。

能提前断言的项全部在提交前断言，**不要把「跑完看像不像」当检查手段**：画幅比与骨架同比例、一采二采参考图槽位指向同一文件、二采 guider 的模型来源、`force_unload=False`。一个错往后推十几分钟，五次错就是两小时返工的来历。

### 骨架提取必须给人体 bbox，否则下半身不对

`SDPoseKeypointExtractor` 有可选输入 `bboxes`。不给它时模型在全画面里找关键点，腿和地面、水面、影子的边界容易判错——实测症状是**上半身跟得住、下半身完全不跟**（骨架四帧腿都大张开，生成全是并拢站姿）。

ComfyArt 原链（`src/videoGraphs.ts` 的 `motionGraph`）的接法，照这个顺序接：

```
LoadVideo → Video Slice(0, duration) → GetVideoComponents
  → ResizeImageMaskNode(scale longer dimension = 1024, lanczos)
  → UNETLoader(rt_detr_v4-x-hgnet_fp16) → RTDETR_detect(class_name="person", threshold=0.5, max_detections=2)
  → SDPoseKeypointExtractor(image = resized, bboxes = RTDETR 输出)
  → SDPoseDrawKeypoints(stick_width=4, face_point_size=2, draw_feet=true, score_threshold=0.5)
  → FunControlNetApply.control_video
```

`stick_width` 与 `face_point_size` 上限都是 **10**，传 14 直接 400 Bad Request。

**骨架帧率必须等于生成帧率（24 fps），否则动作被拉慢而不是被裁掉。** `prepare_control_latent` 的 `_fit_frames` 按**索引**取前 N 帧、不重采样时间：30 fps 的 450 帧骨架配 362 帧生成，只有前 362/450 ≈ 12.07 秒的内容被摊到 15.08 秒输出，**整支动作慢约 25%**，而日志里看不出任何异常。要 24 fps 就用 `-vf fps=24` 重采样并保证帧数够（15.5 秒素材需 373 帧），不要拿「取前 N 帧」凑数。

**有 bbox 也不保证下半身跟住**：把同一条源按 bbox 链重提一次，腿的比例与粗细和原来几乎一样（只是多出孤立脚点）。所以 bbox 是必要条件，不是充分条件；下半身仍不跟时，回到分辨率（latent 里线条剩几像素）、步数、patch 版本这三项去查，不要在骨架提取上反复重跑。

### `MiniMaxH3FunControlNetApply` 没有 `control_type`

它把 `control_video` 的 RGB 帧直接 `vae.encode` 成 hint 注入（内部 `_fit_frames` 走 `common_upscale(..., "center")`，即中心裁切）。骨架、深度图、灰度图都走同一个入口，**控制类型完全由你喂的图长什么样决定**——所以不存在「选了 Pose 类型」这回事，骨架图画成什么样就控成什么样。给竖版骨架就得出竖版画幅，横版会把四肢裁掉、动作变冻结。

**只有画幅方向要比对齐（横/竖），分辨率不比对。** 输入 720×1280、576×1024 还是任意别的大小，`_fit_frames` 自己缩到输出尺寸；比例差几个百分点时中心裁掉的是画边，关节位置不受影响。**不要为了「零裁切」把输出分辨率改成输入尺寸**：实测 9:16 从 544×960（0.52 MP）提到 576×1024（0.59 MP），像素只多 13%，二采每步从约 60 s 涨到 **155 s**、单段 13 分钟——白付 2.5 倍时间，画面与动作都没变强。输出分辨率只按【速度档 + 目标画幅】选，与输入资产无关。

### 挂骨架后 `Model Initializing` 会吃掉大半时间，甚至把内存吃穿

`prepare_control_latent` 把 `control_video` **整段** `vae.encode`（不是分块）。段越长、分辨率越高，这一步越重。实测 15 秒 / 450 帧 / 768×1344：直接卡在 `0/20 Model Initializing` 十几分钟没有推进，GPU 100% 但功耗只有 **68 W**、VRAM 11.7/12 GB、**RAM 只剩 2.5 GB**。同机换成 8 秒 / 192 帧 / 576×1024 就正常出片。

判据：**`Model Initializing` 超过 5 分钟就同时查 GPU 功耗与 RAM 剩余**，不要等。低功耗满占用 + RAM 见底 = 在给 control latent 做整段编码并在换页，不是模型加载慢。注意 `s/it` 会把这段初始化算进第一步，读耗时时要单独把它摘出来。

连原生 ref2va 那条链（无续航、无 2 采、V1 patch、20 步）在这个配置下也卡住同样的位置，说明**限制来自「整段骨架编码 + 大画幅」本身，不是我们这条链的结构问题**。

**降分辨率后同样的帧数能跑，但会换成另一种慢法：不是卡死，是每步五分钟。** 实测 576×1024 / 362 帧 / 20 步：`Model Initializing` 正常走完，第 1 步 329 s、第 2 步飙到 639 s，进度条给的预计总时长 **1 小时 44 分**。判据是**功耗跳变**——采集序列里 68 W ↔ 174 W 交替出现，说明每一步都在把 20 GB 权重换入换出，不是死锁（真死锁会停在低功耗不动）。同机 124 帧 / 6 步是 **43 s/步**：所以「5 秒验证」和「15 秒出片」的代价差一个数量级，验证阶段一律用 5 秒。

### 二采 guider 不要接挂过骨架的模型

patch 后的模型（`SetNode 模型`）只喂**一采**的 guider 与 scheduler，两者必须同源否则报模型不匹配；二采 guider 直接接 turbo LoRA 输出。二采也吃 patch 时，`prepare_control_latent` 会把整段骨架再 `vae.encode` 一遍，实测多花 10–15 分钟（GPU 100% 但功耗只有 67 W，典型的低效换页），而且精修被骨架约束住。二采的职责是按参考图提清晰度，不是重新锁动作。

拿别人的视频当动作参考、换自己的人与场景，两条路要复刻的东西不一样：**换人首选 `ref_videos`（源片直接进参考），骨架只留给「必须判接触/受力」的镜头。**

| | **`ref_videos`（参考视频，换人首选）** | Fun ControlNet（骨架控制） |
|---|---|---|
| 动作还原 | 源片当**最强动作信号**：动作、节奏、机位、光影、场景一起带过来；但**不是逐帧像素真值**（见下条） | 逐帧跟骨架，动作准，但只有结构 |
| 身份 | `ref_images.ref_image_0` = 一张定妆图 | 参考图 + 骨架，两套信号互相拉扯 |
| 场景/机位/光影 | **由源片自动保留**（这正是换人要的） | 骨架里没有，全靠图与文字编 → 容易乱长、镜头漂 |
| 要下载 | 无（`ref2va` 已装） | `minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot` 4.22 GiB + `ModelPatchLoader`（**选 2.0**；v1 已标 legacy） |
| 时长 | 每条 2–15 s；**必须按段切**（见下条） | 骨架可逐段切，无总量限制 |
| 单步代价 | 参考帧全部进 attention：192 帧参考把 13 s/步推到 **82 s/步（6.3×）** | 每段多一次整段 VAE encode（`Model Initializing` 里吃） |

**社区成熟换人方案（逐段 vid2vid、SAM3 + Ref2VA、Character-Swap-LoRA）全是「源片当 `ref_videos` + 定妆图当 `ref_images`」，没有一条提取骨架。** 理由在机制里：换人任务有**逐帧真值**，每段重新对位同一段源片就能把漂移钳在段内；骨架是把这个真值丢成 4 px 线、再让 VAE 压成 latent hint 的有损中转，等于自己先毁一遍信息。

判据：**任务是「换成我的人」就走 `ref_videos`；只有「判定凿子是否真压进木料」这类接触/受力关系才值得上骨架。** 先跑骨架再换人，是最常见的绕路。

**片长由用户给的素材决定，不由链路能力决定；但分段按 `流程规格`，不按「这条链支持单段」。** 用户递来一段 15 秒视频并说「换个人」＝ 一条 15 秒片，且 >12 秒必拆落成 **2 段（8.00 + 7.54）**。**只跑首段 8 秒就报「跑通了」，等于交了一半的片子**——用户会当场问「15 秒的视频要分成两段，你不跑完我怎么知道你怎么分段」。段数 = `ceil(源时长 / 8.0)`，最后一段按剩余时长，拼接后总帧数 = `round(源时长 × 24)`；60 秒 = 8 段（7×8.00 + 4.00）。不要因为这条链支持无限续接，就把它规划成 60 秒、循环多段、或「后面几段怎么延展」——那是拿工具能力反推任务规模，会被当场判成幻觉。**方案若只在更大的规模下才成立，说明方案选错了或规模待定，当场提出来问，不要默认放大规模替方案找理由。** 这条与 SOUL「判断默认值」里的范围规则同源。

骨架控与续接链的接口是 **model patch 挂在 `LoraLoaderModelOnly` 之后、`BasicGuider` / `BasicScheduler` 之前**，链路、段长、2 采、拼接参数全不动——只多一个输入分支。至于场景图要不要收，先分清自己在给哪一种参考：语义（`qwen_reference_N`）、首帧锚（`first_frame`）、结构（占掉 `control_video`）、还是像素保留（`mask`+`source_video`，可与骨架共存）。四档细节见 `references/action-transfer-control.md`。

**身份账先算，别默认全身资产图够用**：0.5 MP 出 960×544，全身人物脸约 60 px；`ref_image_size=match` 会把 1920×1088 的资产图缩到生成像素面积，脸只剩 ~50 px，低于可辨识下限 ⇒ 跳完一支舞人已经不像。补一张近景正脸图一起喂（`ref_images` 有 9 个槽），或 `ref_image_size=max`（慢数倍）。

节点清单、权重在 ModelScope 的 `model_patches/` 路径与列文件 API、官方范例图位置、最小验证顺序见 `references/action-transfer-control.md`。

## 段长下限：续接的有效增量 = 段长 − 头上下文

每段实际贡献的新内容 = `段长 − head_context_frames`。短段做续接，重叠占比会高到看不出续接：

| 段长 | 头上下文（实测）| 占比 | 该段有效贡献 |
|---|---|---|---|
| 73 帧（3 秒）| 47 帧 | **64%** | 26 帧 |
| 192 帧（8 秒）| ~47 帧 | 24% | ~145 帧 |

73 帧 × 2 段实测成片 **82 帧（3.42 秒）**，比单段 73 帧只长 0.38 秒——接缝帧差再漂亮（×1.15），观感上就是「这是一段 3 秒视频，拼接在哪」。

**出片前先算 `段数 × (段长 − 头上下文)` 估成片帧数**，拿它跟目标时长对，就知道段长够不够。头上下文从上一段 latent 的 `head_context_frames` 读（同一套参数下是稳定值，但不是常量），别照抄 22 或 39。用户说到「拼三段」「拼出多长」时，这一步没算就开跑，很可能跑完才发现长度不对。

**上面这条只适用于 latent 续接。`AddGuide` 路线段间不裁重叠，短段不被浪费**，3 秒段的性价比反而很好（实测 73 帧 = 3.04 s、512×960、6 步、不降分辨率）：帧数只有 124 帧段的 59%，每步却从 80.6 s 降到 **32.4 s**，单段总耗时 9 分 37 秒 → **4 分 17 秒**。所以「段越长越划算」是 latent 路线的结论，换成 AddGuide 就反过来——短段便宜、适合快速验证，要出片再按镜头的动作量取舍。

**段长按 24 fps 的 `17k+5` 网格算，别四舍五入到整秒**：3.0 s → `round(3.0×24)=72`，`72 % 17 = 4`，补到 `+1` → **73 帧**（73 % 17 = 5）。这个公式就是模板里 `ComfyMathExpression` 那条 `max(5, round(a*24)) + (5 - (max(5, round(a*24)) % 17)) % 17`，填时长时让它自己算，别手写帧数。

## AddGuide 路线（优先，成熟方案已验证）

**比 latent 链简单、接缝更好**：每段用原生 `MiniMaxH3ReferenceToVideo`，再用 `MiniMaxH3AddGuide` 把上一段最后一秒钉在本段第 0 帧。

| 环节 | 做法 |
|---|---|
| `AddGuide.image` | 三种锚长度都是合法值（见下）。**22 帧已实测优于 1 帧，定版**（单变量 A/B 见下节）。作者两条旧工作流用 **1 帧**（`GetImageRangeFromBatch(-1,1)`），第三条长视频工作流用 **22 帧**（`ImageFromBatch(-1,24)` 被裁到 22），但他自己注释说「需要裁掉多余的一秒 → 时长不够 → 退回最后一帧」——那是段长没按含重叠的帧数留够，不是 22 帧这个长度不行 |
| 参考图 | 原生 `ref_images`，可多张（优于 V1 节点的单张） |
| 拼接 | 裸 concat，**不加 xfade**（淡化只会造成虚化） |
| 音频 | 作者**从未接** `AddGuide.audio`；节点本身支持（见下） |

### AddGuide 到底锁住了什么

它把图**编码成 latent** 写进 `minimax_keyframes`（`keyframe["latent"] = vae.encode(frames)`），是硬钉不是软参考 —— 所以它强在哪、弱在哪都能从这一行推出来：

| 能力 | 机制 | 结论 |
|---|---|---|
| **身份、画面不漂** | 硬钉 latent，钉住的帧必须原样复现 | 这是它最扎实的地方，长链也不漂 |
| **动作动量弱** | 只告诉模型「这一帧长什么样」，**不告诉它「正在怎么运动」** | 模型拿到静止图只能自己重新起势 → 段首 2–3 帧停帧 |
| **音频可锁但没人用** | 源码有 `if audio is not None: keyframe["audio_latent"] = _encode_ref_audio(...)` | 作者三个工作流 `audio` 口全空，所以每段音频全新生成、段边界必断；**这是没被使用的能力，不是节点做不到** |

要三样齐全，路只有两条：给 `AddGuide.audio` 接线（原作者生态无人验证），或换 latent 续接（一个 latent 同时带运动轨迹与音频状态）。

### 首帧锚和视频参考能不能并存：能，机制上是两条独立通路

问「钉了首帧会不会压掉动作模仿」时按源码答，不要凭感觉。`comfy/model_base.py` 里两者是 payload 的**两个并列字段**，各自往 `cond_video_latents` 里追加，不互相覆盖：

```python
keyframes = kwargs.get("minimax_keyframes", None)   # AddGuide 写这里
if keyframes is not None:
    payload["keyframes"] = keyframes
    payload["cond_video_latents"] = [kf["latent"] for kf in keyframes ...]
refs = kwargs.get("minimax_refs", None)             # ref_images / ref_videos 写这里
if refs is not None:
    payload["refs"] = refs
    payload["cond_video_latents"] = payload.get("cond_video_latents", []) + [r["latent"] for r in refs ...]
payload["layout"] = PackedLayout(..., keyframes=payload.get("keyframes"), refs=payload.get("refs"))
```

`comfy/ldm/minimax/model.py` 的 `PackedLayout` 再把两者排进同一条序列：硬锚用**目标时间线坐标**（`cond_t = cursor + FRAME_RESCALE * resolved_frame_index`），段类型标 `cond`、`img_update=False`（是条件不是生成目标，模型不重绘它但生成必须经过它）；软参考是独立段，从 `text_len` 之后另起排布。

所以：**只有 `frame_idx` 钉住的那一帧被硬约束，其余帧照旧由 `ref_videos` 支配**，不存在结构性的二选一。代价只有 token 数增加（注意力变慢），没有语义冲突。实测段 2 用段 1 末帧做 `frame_idx=0` 锚：首帧与锚图结构完全一致（PSNR 32 dB，差异只来自 VAE 编解码），0–4.4 秒动作紧贴源片切片，抬手高度与伸展幅度没有衰减。

官方 Minimax H3 multiframe 文档另外三条，接 AddGuide 路线时必须知道：

| 事实 | 后果 |
|---|---|
| 只接 `AddGuide` 的图**对文本编码器不可见** | 硬锚只管像素对齐，模型并不知道那是「延续」；要它知道就得同时把这张图接进一个 `ref_images` 槽并在提示词里用 `<Picture N>` 点名 |
| `<Picture N>` 的编号 = `ref_images` 槽位顺序 | 槽 0 = `<Picture 1>`，接错顺序提示词全部指错人 |
| 多个 `AddGuide` 的 `positive` 要**串联**（前一个输出接下一个 `positive`），最后才进 `BasicGuider` | 并联会丢掉前面几个锚 |

官方还明写 turbo LoRA 档是 *lower audio and motion quality* ——「6 步 + turbo LoRA 恰好还能保持动作幅度」是实测到的巧合，不是这条档位安全。换成 4 步 turbo 时动作最先崩。

### 首段复用续段模板的接法

同一个模板兼做首段，只改两处：`BasicGuider.conditioning` 从 `AddGuide` 输出改直连生成节点的 `positive`（`554.conditioning ← 574.positive`），`ToneCompensate.mode` 设 `off`（首段没有上一段，`source` 无从谈起）。实测由此兼做首段：动作跟随、场景完整、月亮/山/湖都在，不必维护第二套模板。

**实测走的是改接线这条路。`AddGuide` 的 `mode=4` 旁路理论上也会把 `positive` 透传下去，但本轮没测** ——要多帧 IMAGE 透传的场景才需要关心旁路语义，这里透传的是 CONDITIONING。

### 22 帧锚是定版：单变量 A/B 已完成

同一条 3 秒段、同一份源片，只改锚长与拼接掐帧数（512×960 / 73 帧 / 6 步）：

| 锚长 | 拼接处理 | 接缝 ΔY | 接缝帧对 PSNR | 全片最大 ΔY |
|---|---|---|---|---|
| 1 帧 | 掐 1 帧 | 4.95 | — | — |
| 1 帧 | 掐 2 帧 | 5.44（**反而更大**） | — | — |
| **22 帧** | **源片前移 22 帧 + 掐 22 帧** | **2.07** | **24.53 dB** | **2.49** |

判据不是「跳变变小了」，而是**接缝帧对的 PSNR 与全片相邻帧中位持平**（24.53 对 24.46）——那一帧对已经和普通帧对没有区别。跳变降 58%，且最大值不再落在接缝上。

第二行要记住：**只掐帧、不加长锚，反而更差。** 段 2 自己的帧 0 被锚在锚图的亮度上、帧 1 立刻回落到模型自己的曝光基线（段内就掉约 5），掐掉首帧只是把落点换到更低的那一帧。「接缝跳」不是靠多掐帧解决的。

### 22 帧锚的正确接法：源片必须一起前移

**锚 N 帧，就要求段 2 的前 N 帧与上一段末 N 帧逐个对齐。** 所以源片切片不能从「下一段该开始的地方」切，而要**往前挪 N 帧**：

```
段1 生成 73 帧（源片帧 0-72）
段2 源片读 90 帧 = 源片帧 51-140        ← 前移 22 帧
AddGuide 锚段1 帧 51-72（22 帧）
→ 段2 帧 0-21 = 段1 帧 51-72（锚与参考同为源片 51-72，不打架）
→ 段2 帧 22-89 参考源片帧 73-140
拼接：段1 全 73 帧 + 段2 帧 22-89（68 帧）= 141 帧
接缝 = 段1帧72(≈源片72) → 段2帧22(≈源片73)，连续
```

**锚帧数 = 源片前移帧数 = 拼接掐掉的帧数，三个数必须相等。** 前移少了，锚和参考互相拉扯（动作倒退 N 帧再跳回来）；掐少了，重复帧留在段首。

段 2 长度 = 锚帧数 + 想要的新增帧数，再吸附到 `17k+5`：`22 + 68 = 90`（90 % 17 = 5 ✓）。代价是真的：每步 33.7 → **53.6 s**（+59%，超线性），而新增内容只有 68 帧。**重叠帧是纯成本**，这是 AddGuide 路线唯一比不重叠贵的地方；嫌慢就退回 1 帧锚并接受 5 个亮度点的接缝。

**`AddGuide` 只取传入帧的前 N 帧。** 源码 `frames = _resize(image[:guide_frames], width, height, "center")`，`guide_frames` 又被 `while % 17 != 5` 从**尾部**递减。传 24 帧想锚「最后 22 帧」会得到「前 22 帧」——**只传你要锚的那 N 帧，别多传**。取帧用 `VHS_LoadVideo` 的 `skip_first_frames` + `frame_load_cap`（段 1 共 73 帧时 `skip=51` `cap=22` 正好是最后 22 帧）。

**锚帧不是像素复制。** 它走 `vae.encode` → DiT → `vae.decode`，所以段 2 首帧与锚图只是「结构一致、亮度差约 5 点」（PSNR 约 32 dB）。**想让首帧更「死」在现有机制里做不到**——那要绕开 VAE，属于改模型代码。亮度台阶只能靠 `ToneCompensate`（`source` 接同一段多帧 IMAGE、`overlap=22`）或接受。

### 锚多帧的代价：只有 5 / 22 / 39 可选

`guide_frames` 若不是 5 帧以下，会被 `while guide_frames % 17 != 5: guide_frames -= 1` 裁到网格 —— 合法值只有 **5 / 22 / 39**。多锚几帧能带运动，但每一帧都是上一段的重复画面，**提示词时间轴必须按含前导段的完整时长写**（不是按落片时长），否则模型排的时间和实际帧对不上 —— 这就是作者注释里「匹配不上」的意思。时长账本与写法见 `references/loop-architecture.md`。

**提示词必须用六段结构**：`subject_definitions` / `summary` / `retention_analysis` / `detailed_description` / `overall_soundscape` / `non_diegetic_music`。关键是 `retention_analysis` 里明写「the first frame matches <Video 1>'s last frame」，光描述动作是不够的。

**这六段对 ref2va / 换人路线同样适用，不要只写前三段。** 三段式会丢掉 `detailed_description`（本段动作与镜头的具体时间轴）、`overall_soundscape`、`non_diegetic_music` 三路约束，模型只能自己发挥。换人路线的 `retention_analysis` 要逐项写明每个参考归哪类：`<Picture 1>: attribute_transfer`（身份/服装换过去）、`<Picture 2>: environment_transfer`（背景换成场景图）、`<Video 1>: fully_preserved`（时间轴/编舞/机位不动）；**二采的提示词与一采不同**：一采写「替换契约」，二采只写「原样提清晰度」，不要照搬一采。

**结构齐全 ≠ 可以写引导语。** 用户的要求是「不要给引导，只说明各个参考是干吗用的」：每张图、每段视频只写它**是什么**（人物长什么样、场景有哪些元素、源片是什么内容）。`retention_analysis` 的分类型标签（`attribute_transfer` / `environment_transfer` / `fully_preserved`）是「这个参考归哪一类」，留着；但**祈使句一律删**——`Keep the source timeline, choreography and camera`、`this pass only increases detail and sharpness`、`Do not change the framing` 这类都是引导。模型遇到「不要 X」会把 X 一起带进来，指令句只会让它在两个要求之间做平均。判据：提示词里搜 `keep` / `preserve` / `do not` / `only` 开头的句子，出现就改写成名词性描述或整句删掉。

**`non_diegetic_music` 写 `N/A`**（作者原值）。写氛围垫乐会让每段各带一个明确的起音，接缝处音频必然断开——判据与 A/B 数据见下文「音频连续性」。

**技术栈三处最容易漏**：`H3SigmaRefiner(extra_steps=1, start_at_sigma=0.7, spacing=cosine)`、scheduler=`beta`、sampler=`er_sde`。缺 SigmaRefiner 画面发软。

完整模板与实测数据见 `视频生成\docs\H3长视频一镜到底_工作流解析.md`。

## 从教程反推工作流：先要原文件

教程视频的字幕（尤其 AI 转写）和截图**读不出节点名**。靠误听的发音能拼出一个根本不存在的节点名，而你自己不会察觉——后续所有推断、以及基于它的安装建议全部挂在空气上。

| 证据 | 能用来断言什么 |
|---|---|
| 工作流 JSON 原文件 | 节点类型、连线、widget 值——**唯一可下结论的** |
| `object_info` 实测 | 本机有无该节点、参数签名、可选项 |
| 放大截图 | 只能确认「几组节点、几条线汇入一个节点」，读不出标题 |
| 字幕 | 只能定位「这段在讲哪个环节」，不能给名字 |

**没有 JSON 之前，只说「有这么一个环节」，不给节点名、不弹安装确认。** 用户手上已有原文件就先解析原文件。

**拿到 JSON 也别直接抄**：先把它的 `class_type` 集合与本机 `/object_info` 对差、把模型文件名与对应 loader 的 COMBO 选项对差，一次列清「缺节点 / 缺模型」再决定能不能跑。这一步用 `scripts/verify_workflow_deps.py <workflow.json>` 一条命令做完（同时列出被旁路的节点）。缺哪个包不要靠搜节点名——读每个节点的 `properties.aux_id`（+ `ver`）就是作者记下的来源，注册表 id 或 `owner/repo` 都有可能，**子图内部的 loader 也要扫，主干模型常藏在子图里**。对差表、包名解析与「1:1 落地先于改造」的动作清单见 `references/porting-foreign-workflow.md`。读 UI JSON 时还要看 `mode`（`0` 激活、`4` bypass）——图里有这个节点，不等于它在起作用。

**判「是不是直出」要看下游有没有合成链**：每段各挂一个输出节点，不等于要人再拼一遍；看最后有没有音频串联 + 合成节点收口。把「分段存盘」读成「要手工拼」，用户会当场纠正。

## 无限时长：循环化方案

**作者的「无限时长」不传 latent**——段与段之间只有一条 IMAGE 线：上一段末帧 → `AddGuide`（位置）、上一段补偿后图像 → `ToneCompensate`（色调）、恒定参考图 → 身份。因为依赖只有图像，**段数可以变成循环参数而不是拓扑**：加一段不用再复制一套节点。

### `ToneCompensate`：静默空转是最常见的坑

`MiniMaxH3ToneCompensate` 在 `source` 或 `target` 任一路为 `None` 时**原样返回 target，不报错、不打印、任务照样 success**。所以「这个节点在图上、也启用了」完全不能证明它在修色调 —— 唯一的自证是日志里出现 `[HTCTone] frame_shift r.. g.. b..`。

看不到这一行就是早退，按顺序查三处：

| 查什么 | 判据 |
|---|---|
| `source` / `target` 接的类型对不对 | `source` 必须是 **IMAGE**（上一段末帧，单帧够用）。实测有一版接成了 `CLIPLoader`（`["38", 0]`），校验不报错、运行静默传 `None` |
| 子图 `-10` 的 slot 有没有冲突 | 加新接口时 `slot` 若已被残留节点占用（如 `BasicScheduler.steps` 占着 `slot25`），新接口会拿到**那个占位者的值**（一个 INT），类型不匹配 → 传 `None`。加完打印 `{slot: [消费节点]}` 查重复 |
| `mode` 是不是 `off` | `off` 与任何不在 `MODES` 里的字符串都直接返回 target |

两个容易记反的行为：

- **`frame_shift` + `overlap=1` 修的是整段，不只是接缝。** 源码 `out[:n] -= drift` 修重叠帧、`out[n:] -= drift[-1]` 用最后一帧的 drift 平移全部后续帧。所以 `overlap=1` 等于「整段按段首那一帧的偏差统一平移」。
- **独立节点里的 `anchor` 模式会退化成 `frame_shift`。** 源码明写 chain-wide 的那一半在 `anchor_pull`，需要 hop1 的统计量，`compensate()` 从不携带 —— 想修**段内曝光衰减**（一段之内越走越暗、逐段累积）只能走 `HandTieClips` 链节点的 `tone_compensate=anchor` + `tone_anchor`，独立节点做不到。

`compensate()` 本身可以先离线验，不占 GPU：拿两段 mp4 抽首末帧、`import tone` 直接调，四种 mode 各跑一次看 `note` 与首帧均值变化。**函数正常而服务端没有日志，问题就一定在接线。**（离线验要用 `ComfyUI_windows_portable\python_embeded\python.exe`，沙箱解释器没有 torch。）

本机已有为此写的节点（KJNodes `nodes_looping.py`）：

| 节点 | 能力 |
|---|---|
| `TensorLoopOpen` / `TensorLoopClose` | `mode=iterations` 或 **`total_frames`（给总帧数自己算轮次）**；`overlap=start` 裁掉每段开头被重新生成的重复帧（tooltip 原文点名 video continuation）；`fade_linear/fade_smooth` 自动交叉淡化 |
| `StartLoop` / `EndLoop`（ComfyUI 核心）| `mode=simple/For/List`；`initial/current/next_iteration_value` 串任意类型；**`parent_iteration` 支持嵌套** |

**要保住「直出」就得换开闭环节点**：`TensorLoop` 的 `accumulate` 只收一种类型（IMAGE），音频进不了循环。改用 `_WhileLoopOpen` / `_WhileLoopClose`（同文件，dev-only）——它有 5 个状态槽，可以同时串「上一段末帧 / 累积帧 / 累积音频 / 轮次」，循环结束一次吐出全部画面和全部音频，仍然一个 `SaveVideo` 出成片：

```
value0 = 上一段末帧(1帧)  → AddGuide.image
value1 = 累积帧           → ImageBatch(value1, 本段图像)
value2 = 累积音频         → AudioConcat(value2, 本段音频)
value3 = 轮次             → _IntOperations 比较后喂 Close.condition
```

三条必须一起做，少一条就跑不起来：

- **首轮没有「上一段」**：`AddGuide` 首轮无图可锚。解法是**第 1 段跑在循环外**，循环只跑第 2..N 段，`initial_value*` 直接接第 1 段的末帧 / 画面 / 音频。不要试图在循环内用条件分支绕开首轮。
- **轮次终止条件**：`_IntOperations` 的 `==` `!=` `<` `>` `<=` `>=` 返回 BOOLEAN（第 2 个输出），直接喂 `Close.condition`。`Close.condition=False` 时把当前值原样吐出、循环结束。
- **累积帧吃内存**：864×480 的 124 帧 ≈ 617 MB，线性增长。循环直出只适合短段数（3–5 段）；段数再多必须回退成每段存盘 + 拼接，这也正是作者每段各挂一个输出节点的原因——不是因为他想手工拼。

状态：【待复核】该拓扑已按源码语义搭好并提交，容器与条件逻辑尚未跑完验证。

### 现成实现优先于自搭循环

`NikoDemon80/ComfyUI-H3-Motion-Context`（GPL-3.0，需 ComfyUI ≥0.34）把「循环 + latent 尾片 + 向后音频锚 + 多参考」一次做完了，**优先用它，不要先自搭 `TensorLoop`**：

| 能力 | 它怎么做的 |
|---|---|
| 无限延长 | `MiniMaxH3MotionContextChain`：`segments` 参数（`0` = 跑到手动停）+ 界面按钮自动推进 Save/Load 序号并排队 |
| 画面/动量 | 从上一段 latent 直接切尾片钉进锚点，不出像素 |
| 音频 | 窗口**结束在接缝、往回覆盖已播声音**（`AddGuide` 方向相反，这是关键差别） |
| 身份 | Ref2VA 多参考，补上 V1 `Continue` 只收 1 张的缺口 |
| 自检 | `layout_contract.py` 首次渲染前核对锚位与音频锚点，不对就拒绝运行并说明哪里变了 |
| 验收 | 自带 `SeamProbe`（判真延续 / 像而已 / 在漂）+ `tests/` 下 `seam_probe.py`、`level_step.py`、`freeze_detect.py` |

它的示例图另需四个包（`Veda-on-ComfyUI`、`CRT-Nodes`、`resolution-selector-live`、`ComfyUI-Image-Oasis`，来源读每个节点的 `properties.aux_id`）与六个模型（其中主干是 `fastvideo_fasth3_8step_v2_pruned_int8_convrot`、LoRA 是 `fasth3_v1_dense_datafree`）。**它的 `Refiner Pass` 是同分辨率一步混合、不是放大二采**，这正是它绕开「两采 + latent 不可组合」的原因。默认 20 步；要快档改 `Main Pass` 子图里的 `BasicScheduler.steps`（主干按 8 步蒸馏训的，8 步就是它的快档）。

分辨率别找像素输入框：`ResolutionSelectorLive` 由「宽高比 + 百万像素 + 倍数」算出来，`16:9 / 0.4 MP / 32` → 864×480（480p），`4:3 / 0.75 MP / 32` → 1024×768。要改就改 MP。

### Niko 路线的实测硬事实

**1. 它的拼接就是裸 concat，不需要拼接节点。** `MotionContextTrim` 在**生成时**就把头上下文裁掉了：124 帧生成 → 首段出 124 帧、续段各出 **102 帧（124−22）**，片间没有一帧重叠。所以本技能上文「拼接必须走 `H3_续_拼接_API.json`」只适用于 H3Continuous 那条链（它存完整 latent、拼接时才按 handover 元数据裁）；**两套结构不能混用同一套拼接规则**。

**2. `Chain` 的循环在前端，但可以手动推进，不必人点。** 逐段提交时改两个值即可：

```python
LoadLatent.clip_index = k - 1     # 读上一段
SaveLatent.clip_index = k         # 写本段
```

落盘名 = `filename_prefix` + `_%05d.safetensors`（`h3_context/clip` → `output/h3_context/clip_00001.safetensors`），每段跑完按字节数校验是否真落盘，比只看 `status=success` 可靠。首段 `clip_index=0` 表示「不读文件」，不是错误。

**3. 输出节点不同，不落盘的那个要换掉。** `VideoOasisPreview` 是「预览优先、按需保存」（源码注释 `Saves on demand`）——它编到临时文件，只在你界面点保存时才写盘。**走 API 提交时它一个文件都不产出**，跑完只有 latent。要无头出片就在 `Trim` 后面另接 `VHS_VideoCombine`（`images` + `audio`，`video/h264-mp4`）。

**4. 锚真的生效看它自己的自检日志**，不看「跑完了」：

```
h3_motion_context: ComfyUI H3 layout checks passed, anchors and pinned audio will land where intended
video from latent, video/head, 22 frames -> 7 cond blocks at indices 0..18, 124 frame clip at 864x480, trim 22, audio 18 frames -> 30 latent steps
```

第二行的 `22 frames -> 7 cond blocks` / `trim 22` 就是 latent 切片与音频向后锚实际作用的证据。没有这两行却出了片，说明锚没参与，接缝数据不可信。

**实测基线（4070 Ti）**：864×480 / 124 帧 / 8 步 / refiner 开 → 每段 **2.0–2.5 分钟**，三段共 7 分钟；三个 latent 字节数完全一致（5,807,448）——**每段交接后 latent 结构不膨胀**，这是「不吃资源地无限延长」成立的前提，跑完顺手核一下这几个数字是否相同。

**精修（refiner / 二采）可以推迟到续接验收之后，但只能逐段补，不能全片一次补。** 推迟成立是因为它不喂回续接（下一段只读一采 latent + handover）；不能全片补是因为模型的帧窗口是 `17k+5`（约 5–15 秒），把 N 段拼成一个长 latent 就越界，而且显存与耗时随长度线性涨，直接违背「不吃资源地无限延长」。包的 `Refiner Pass` 参数（前 N 帧 hold + 混合 + 尾部 sigmas）也都是以单段为单位设计的。

实用顺序：**第一轮关 `use_refine` → 跑 6–8 段验接缝 → 接缝过关再逐段开 refiner 重跑再拼。** 算力总量不变，省的是在废片上做精修。

**5. 续段出片帧数 = 段长 − `context_length`，trim 是自动跟的。** `MotionContextTrim.trim_frames` 接的是 `MiniMaxH3MotionContext` 的第 2 个输出，**不要手填**：改 `context_length` 它自己同步。124 帧段长下实测 `context 22 → 出 102 帧`、`context 39 → 出 85 帧`。用户问「拼出多长」就先按这个算：`首段帧数 + (N−1) × (段长 − context_length)`。

**6. 首段被 `RefineBlend` 特殊对待——「只有第一条缝跳」的头号嫌疑，但已实测排除。** 日志会明写：

```
refine blend: first clip, nothing pinned, so the whole clip is taken from the refined latent; audio from the original
```

首段没有可锚定的前序，整段取自**精修后的** latent；后续段是「原 latent + 精修 blend」混合。两条路径出来的运动质感不一致，看起来正是首缝易裂的原因。

**实测结论：不是它。** 关掉 `use_refine`（其他一切不动）后首缝 1.68× → **1.64×**，二缝仍是 1.00×，等于没变。**别再为这条假设跑一轮验证**——要省时间就直接关 refiner（每段省一半），但不要把「关了就接得上」当成预期。

**首缝跳的真实形态是「构图重新起算」，不是错位、也不是重复帧**：主体尺度变大（镜头更近）、手臂位置换、白袍飘向反了、屏内位置偏移。判据——把 B 首帧在 A 全片里做最近邻搜索，**最近点就落在 A 末帧**（实测差 8.53，全片最小）说明对齐是对的、内容重排了；若最近点落在 A 的中间某帧，才是裁多/裁少的错位。

**7. 加大 `context_length` 不是接缝跳的解法（已证伪，别再试）。** 22 → 39（0.9 s → 1.625 s 前序动作）实测接缝仍是 1.31× / 1.38×，与 22 档的 1.40× / 1.33× 无实质差别，第二条缝的接缝后动量反而飙到 1.50×。**「上下文太短所以接不上」不是默认假设**，先按硬事实 6 查首段路径差异。

**8. 它的节点默认没有 title，界面里只显示类名。** 用户按 “Trim” 找不到 `MiniMaxH3MotionContextTrim`，问「视频里说的 trim 节点为什么没看到」。拷进界面前给这几个加中文 title：`MotionContextTrim`（裁头上下文）、`MotionContext`（latent 切片 + 音频向后锚）、`Chain`（段数）、`SaveLatent` / `LoadLatent`、`RefineBlend` / `JoinMatch` / `SigmasTail`。

**出片效率走「两段采样」，用户已决定整体接受**：低分辨率少步数定构图与动作 → 只放大画面 latent → 高分辨率半步数精修；音频 latent 不重采样，音画天然同步。**省约 37% 只在原生 20 步档成立**——换 turbo 4 步后两采反而比单采贵 42%（见「两采 + latent 不可组合」一节的 MP·步 账），那时别再拆两采。`MinimaxH3LatentUpscaler3D` 与 `MiniMaxH3ToneCompensate` **不是 ComfyUI 核心节点**（升核心拿不到：0.43.0 的 `comfy_extras/nodes_minimax_h3.py` 只有 9 个类）——前者来自 `LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler`，后者原包已删，用 Hand-Tie 的 `tone.py` 按原类名补注册（见下文坑 8）。

**上游引入 `NestedTensor` 后，旧插件会在放大这一步硬崩，而采样早已跑完。** 症状：进度条走完全部步数、`Prompt executed in 561.98 seconds` 看似成功，但 `output` 下一个新文件都没有；日志尾是

```
[ERROR] !!! Exception during processing !!! 'NestedTensor' object has no attribute 'dim'
File ...\Comfyui_Minimax_h3_latent_Upscaler\nodes\minimax_h3_latent_upscaler_3d.py
    was_4d = (src.dim() == 4)
```

原因：音视频 latent 现在是 `comfy.nested_tensor.NestedTensor`（`tensors` 列表 = video + audio 分量），而放大器只吃普通 tensor。

**但这不是插件的 bug，正确修法是补两个拆合节点 —— 不要去改插件。** 模板里本来就有它们，手拼 API 时最容易整条漏掉：

```
采样 SamplerCustomAdvanced
  → LTXVSeparateAVLatent          ← 拆：video_latent / audio_latent
     ├─ video → MinimaxH3LatentUpscaler3D
     └─ audio ─────────────┐
  → LTXVConcatAVLatent            ← 合：video(放大后) + audio(原样)
  → 二采 SamplerCustomAdvanced
```

`LTXVSeparateAVLatent` 输入 `av_latent`、输出 `[video_latent, audio_latent]`；`LTXVConcatAVLatent` 输入 `video_latent` + `audio_latent`、输出 `latent`。模板 `2采续_首段_UI.json` 里它们就是节点 15 / 17。

**拆包的输入必须取 `SamplerCustomAdvanced` 的 `denoised_output`（slot 1），不能取 `output`（slot 0）。** 采样器返回的 `samples` 已被展平、不再是 `NestedTensor`（`nodes_custom_sampler.py` 里 slot 0 直接塞 `samples`，slot 1 才走 `unpack_latents` 重新打包成嵌套）。`LTXVSeparateAVLatent` 内部是 `av_latent["samples"].unbind()`——对普通 tensor 调用 `unbind()` **不报错**，但沿 dim 0（时间轴）切成前后两半，两半各自送进 VAE 解码就是**规整的 16×16 像素彩色方块**，任务照样 `success`、规格全对。

判据：**方块尺寸 = 1 个 latent 像素（本机 16px）就是「轴向切错」，随机彩色噪点是「类型完全不对」**（后者是漏拆包）。两者都静默，只能靠抽帧看。

**改插件能消除报错，但产出的 latent 数值是错的**：实测改完后任务显示 `success`、时长/帧数/音轨全对、规格全对，**画面却是彩色碎片噪点**——比报错更难查，因为它看起来像成功了。

**注意：补上拆合节点并不保证一定正常。** 拆合齐全、链路与模板逐节点一致，仍可能出彩色碎片。按下面顺序排除，每步成本都远低于重跑一整轮：

1. **拆合节点在不在**（漏了必崩或必出噪点）。
2. **放大器本身被验证过没有——先证伪「模板里有它、所以它能跑」。** 模板里有这个节点 ≠ 它参与过执行 ≠ 它的输出被验证过。核法两条：① 在模板 JSON 里搜 `Upscal` / `SeparateAV` / `ConcatAV`，确认节点真的在图上（实战里主力模板整条链**根本没有放大器**，却一直被我当成「模板用同一个放大器跑得好」的依据）；② 翻历史产物分辨率——若过往成片都是**一采尺寸**而不是放大后的尺寸，说明放大器从未真正产出过；反之出现过放大后的尺寸（如 `1440×768`、`1152×672`）就说明放大器在该路线上成立过，此时「放大器坏了」这个假设要立刻让位给「这条路线缺了某个配套节点」。
3. **只看放大器输出**：`一采 → Separate → 放大器 → Concat → VAEDecode`，跳过二采直接解码。出彩色碎片 ⇒ 放大器（或其参数）是元凶，二采只是忠实画出坏 latent；出正常画面（哪怕糊）⇒ 问题在二采。
4. 放大器嫌疑排除后再做单变量对照换 DiT。**只换 DiT 不能证明放大器可用**——换回与模板一致的主干后同样出碎片，这条已实测排除。
5. **别把「一采的参考视频」当放大器崩的嫌疑人。** 二采的 conditioning 来自它自己那个生成节点（只接 `ref_images`），一采的 `ref_videos` 不进二采；一采 latent 能正常解码成合法画面，它就是合法的 24 通道 H3 latent。判据：先打印二采节点的实际输入清单，确认它没接 `ref_videos`，再把放大器嫌疑留住——把「参考视频污染了 latent 分布」写成修法，会去跑一整轮无视频对照，而那一轮的结论必然是「这不本来就没问题吗」。
6. **放大器参数有没有「三方不一致」。** 同一条链上这个倍率会同时出现在三个地方，而且经常不一样：驱动脚本里硬编码（如 `1.5`）、参数文档里抄同一个数、**模板的 `widgets_values` 里根本没有它**——`mode` 是 `COMFY_DYNAMICCOMBO_V3`，子参数名是 `scale`（API 里写 `mode.scale`），节点默认 **2.0**，模板省略这一项就等于吃 2.0。于是「文档说 1.5、模板实际 2.0、你按文档提交 1.5」，三方各说各话。核法：`object_info/<类名>` 读 `mode` 的 `options[].inputs.required.scale.default` → 再看模板 `widgets_values` 的长度和顺序里有没有它 → 最后比对脚本常量。**改它的时候一次只动这一个**：把 `scale` 连同 `precision`（fp16→fp32）、`enable_temporal_chunking`（True→False）、`force_unload` 一起换掉，等于同时推翻模板的另外三个设定，跑崩了分不清是哪个造成的。
7. **放大以后 conditioning 有没有跟着放大——ref2va 崩在这里。** `ref2va` / `ImageToVideo` 的 conditioning 里带 `minimax_refs` / `minimax_keyframes` 视觉 latent，画布变大后这些 token 的尺度与 RoPE 行布局就错了，二采必然出彩色碎片（任务仍 success）。V14 系用弱通道 `qwen_reference_N`，不进 `minimax_refs`，所以同一套放大在它身上正常——**「同一个放大器在 A 路线好、B 路线崩」是 conditioning 内容不同，不是放大器坏了。** 修法是加 `MiniMaxH3ConditioningUpscale`（`rockerBOO/h3-latent-upscaler`），无参考时它是 safe no-op、可常驻不旁路。同时核 latent 整数：`latent宽高 × scale` 必须都是整数，否则 `align=32` 会把奇数硬抬成偶数、实际倍率变形，症状与 conditioning 问题完全一样。细节见 `references/ref2va-native-reference.md`。

**第 3 步是几十秒级的，不是十分钟。** 一采参数一字不改时 ComfyUI 命中执行缓存，只重跑放大器 + 解码那一段；同理只改二采参数时一采整体复用，一轮从十几分钟降到几分钟。排障阶段把「让一采命中缓存」当默认手法：动第二段的参数，别碰第一段。

**`ref2va` 的 `width`/`height` 同时决定它内部建的空 latent 与 conditioning 的尺寸编码**，所以二采这两项要跟放大器实际输出（一采 × 倍率，再按 `align` 向上取整）对齐，不能沿用一采尺寸。这条已实测排除为修法（对齐后仍出碎片），但仍要填对——尺寸自洽是前提，不是解法。

判据：**手拼 API 时只要链里有 `MinimaxH3LatentUpscaler3D`，前后就必须有 `LTXVSeparateAVLatent` / `LTXVConcatAVLatent`**；「采样全跑完但没产物（或出彩色噪点）」先看日志最后一条 ERROR 与出片抽帧，不要归因参数或显存。修完必须重启服务重加载插件，并用 `object_info/<类名>` 确认节点仍在注册表里。

**同类风险：第三方节点写于旧 ComfyUI 版本时，任何 `.dim()` / 裸 tensor 假设都可能在升级后炸。** 换 ComfyUI 版本后跑一轮短段（5 秒）就能把这类问题提前暴露，不要直接上长任务。

完整解析（两套教程工作流的参数、两段采样收益算法、提示词注入三条路、依赖归属与取件路线、未验证清单、**两采+latent 并存的节点能力矩阵与索引坑**）见 `references/loop-architecture.md`。

## 作者的 `2采五段加速流`：本机已可运行

依赖已齐，不要再套用「本机缺 LatentUpscaler3D / ToneCompensate」的旧结论。**配置从原文件读，不要凭名字猜**：

| 项 | 值 | 出处 |
|---|---|---|
| 段数 | **5 段** | 含 `MiniMaxH3ReferenceToVideo` 的子图实例 = 一采；不含的 = 二采/放大辅助 |
| 每段 | 10 s → **243 帧** | `PrimitiveFloat=10` 经 `ComfyMathExpression` 补到 `17k+5` 网格 |
| 总时长 | 5×243 = **1215 帧 ≈ 50.6 s** | 段间不裁重叠 |
| 一采 | 16:9 / 0.5 MP / 64 倍数，**6 步** | `ResolutionSelector=[16:9,0.5,64]`、`shared_first_steps=6` |
| 二采 | latent 放大 **1.5×**，**3 步** | `easy float=1.5`、`shared_total_steps=9`、`SplitSigmas=6` |
| 采样器 | `euler` + scheduler `beta` | 子图内 `KSamplerSelect` |
| 收口 | `ImageBatchMulti(5)` + `AudioConcat×4` → 一个 `VHS_VideoCombine` | 同段各存一份，废一段只重跑那段 |

**空参考槽关掉，不要拿同一张图填满所有位。** `ref_images` 是 `COMFY_AUTOGROW_V3` **可选**输入，空槽不报错；作者自己就留了 `mode=4` + 值 `None` 的 LoadImage 当范例。只有两张资产图就把其余图位关掉——同一个文件填 7 个槽等于占满 7 个参考位、稀释权重，用户会当场指出。

**「接线在」不等于「接的是那张图」：逐槽核对实际文件名。** 实测一套模板 9 个 `LoadImage` 全指向同一张 `ref_a.png`，于是**启用的两个槽都是三视图、表情参考从来没进去过**，连跑十几轮无人发现，最后是用户看画面点破的。判据：转换后从 API 图里把每个 `LoadImage` 的 `image` 值逐个列出来，与「这个槽该放哪张图」的表对照；**相邻两个槽出现同一文件名就是错的**。`mode=4` 只说明该槽不生效，不证明别的槽指对了文件；界面上看到两个 LoadImage 节点也不代表它们吃的是两张图。

**子图 UI 格式的工作流不能直接走 `/prompt`，但不用手写展开器。** 让它在界面里跑一次（跑挂也行），服务端会把**展开后的完整 API 图**存进历史，直接取回：

```python
h = json.load(urlopen("http://127.0.0.1:8188/history?max_items=1"))
graph = list(h.values())[0]["prompt"][2]   # {node_id: {class_type, inputs, _meta}}
```

`prompt` 是 5 元组 `[number, prompt_id, graph, extra, output_ids]`；`graph` 才是节点字典（错取 `prompt[1]` 会得到一个字符串，`len()` 也能算出个数来骗人）。拿到它之后改参数、重提、只跑变更分支全在自己手里，**不用再让用户点按钮**。

**正在跑的任务也能抓，不必等它结束。** `GET /queue` 的 `queue_running[0]` 同样是 5 元组：`[1]` 是 prompt_id、`[2]` 是完整 API 图。用户在别的前端（ComfyArt 画布、ComfyUI 界面）手点一个任务并让你「看看它怎么跑的」时，直接读这一项就能拿到全部节点与参数——比读插件源码快，也不打断他的操作。要比对「他的接法 vs 我们的接法」，这是最快的取证方式：逐节点列 `class_type` + `inputs`，差异一次就能列全。

**旁路节点在 API 图里要按「透传」删：** 先把它下游所有引用它的输入改指它自己的上游，再 `del graph[nid]`；直接删会让下游悬空。

手写展开器要处理 bypass / Reroute / `SetNode`+`GetNode` 变量对与 widget→名称映射（还有 seed 的 `control_after_generate` 额外值），错了白跑一轮长任务——**先取历史里的现成图**。

**界面那一步做不了时（用户不在 / 不愿点），展开器要自己写，规则就这四条：**

| 规则 | 实现 |
|---|---|
| 子图输入/输出边界 | 内部连线 `origin_id == -10`：**用 `inputs[].linkIds` 反查属于哪个输入，不要拿 `origin_slot` 直接索引 inputs 数组**。slot 是全局接口序号，子图里若有占着 `-10` 却没有对应 input 的残留节点（如删了连线仍占位的 `ToneCompensate`），真实 slot 会比数组索引大，从那一格起后面全部错位一格（实测 `clip` 被接到 `LoadImage`，报 `received_type(IMAGE) mismatch input_type(CLIP)`）。`target_id == -20` 同理对应输出。**同一个错位在实例侧也会出现**：`inst_ins[slot]` 同样不能当索引用，否则 `ref_images.ref_image_8`（slot17）会拿到 `ref_videos.ref_video_0` 的连线来源——类型检查不报错，跑起来是图片槽喂了视频 |
| 实例 widget 覆盖内部 widget | 子图实例的 `widgets_values` 是按接口自动生成的占位列表，**未接的项是 `None`**。拿 `None` 去覆盖内部节点自己的 widget 值等于清空参数（实测 `VHS_LoadVideo.video` / `skip_first_frames` 直接消失，转换出来只剩几个占位字符串）。判据：`is not None` 才覆盖 |
| `GetNode` / `SetNode` | 纯 UI 传递节点，不进 API。**指向子图输入的连线必须先穿透**：GetNode 的 `widgets_values[0]` 是变量名 → 找同名 SetNode → 取它的上游；不穿透会留下悬空引用，提交报 `KeyError: <节点id>`。子图实例的输出口要落到 `"<实例id>:<内部节点id>"` |
| 引用类型 | **节点 id 一律写字符串**：`["621", 0]`。写整数 `[621, 0]` 校验阶段报 `KeyError`，信息只说缺节点，看不出是类型问题 |
| 实例输入接哪根线 | 先按接口名在实例的 `inputs` 里找**同名项**，再读它的 `link`（父图连线 id）。**同样不能用 slot 号索引**（理由见上一格）；子图定义里的 `inputs` 通常没有 `link`，拿它查会全空 |
| widget 名字 | 按 `/object_info` 的 required+optional 顺序取非 LINK 类型的；**`"COMBO"` 字符串也算 widget**（V3 节点这么声明，只判 `isinstance(list)` 会漏掉 `aspect_ratio` / `ref_image_size`） |
| 旁路（`mode=4`） | 不建节点，把下游引用改指它的上游（按类型匹配那个输入） |

`Note` / `MarkdownNote` / `Reroute` 跳过；提交前按 `/object_info` 做一遍必填预检（缺了就补 `default`），把错误留在本地而不是让服务端白跑。现成脚本：`scripts/ui2api.py <工作流.json> [--submit]`。

移植别人工作流的完整清单（依赖对差、版本签名漂移、输入资产、差异台账写法）见 `references/porting-foreign-workflow.md`。

## 参数参考值（4070 Ti，608×352）

下表是**验证过的参考配置，不是必须照抄的默认值**。用户按需求给出的段数、时长、分辨率优先于本表。

⚠️ **参数权威来源**：`tools/chain.py` 的 `NORMAL_STEPS` / `TURBO_SHOTS` 行为，以及 `projects/*/02_镜头/*/manifest.json` 里已验收的留档。`docs/默认任务流程.md` 的「参数从哪来」表只说明每个参数该从需求读，不写死数值；`docs/流程规格.md` 规定每段 ≤192 帧。

| 项 | 成熟基线 | 说明 |
|---|---|---|
| 分辨率 / 帧率 | 608×352 / 24 fps | |
| **每段帧数** | **192 帧（`8.duration=8.0`）** | 动作有足够时间展开 |
| **采样步数** | **20 步（`12.steps=20`）** | 凡有身体互动的镜头 |
| 快速试验段 | 124 帧（`duration=5.1667`）+ 8 步 turbo | **只用来验通链路，别拿它判断画质** |
| 单段上限 | 362 帧 = 15.08 秒（训练范围 124–362） | |
| `context_frames` | 22（默认） | |
| `manual_landing_tail_frames` | 34（默认） | |

**续接链的快档是 8 步 turbo，不是 4 步**；4 步属于 R2V / Multiframe 档，降到这里最先崩的是接触关系。一旦用短段快档试出「效果一般」，先怀疑参数档位，别急着改工作流结构。

**续段会比自己设的 `duration` 长**：实测 `duration=5.1667` 出 158 帧（6.58 秒），多 34 帧。规划总时长按续段 +34 帧算。

逐镜头的档位、帧数、段数与实测耗时对照见 `references/parameter-baseline.md`。

## 提示词

`run_api.py --prompt-from-md <md>::<段名>` 要求每段提示词包在 ` ```text ` 代码块里，直接写正文会报「没有 text 提示词块」。



### 续段必须写 airlock，否则接缝必然硬切

**接缝能不能接上，第一变量是提示词有没有 airlock，不是段长、不是 latent、不是首尾帧。** 单变量对照（同一套链路、只改第二三段提示词开头）：

| 写法 | 接缝帧差（全片中位比） | 观感 |
|---|---|---|
| 第二段开头直接要求「继续雕同一块木头」 | **61.0（×16）** | 硬切：冷光变暖光、镜头推近、道具出画 |
| airlock（先保持构图 ~2 秒 → 只许微动 → 再推进） | **2.97（×0.8）** | 看不出接缝，锐度无凹陷 |

airlock 三段式，按顺序写：

1. **声明继承**：`The video opens exactly on the inherited closing frame and holds it` + 逐项点名要一致的东西（同样的手、同样的构图、同样的光、同样的道具）。
2. **只许微动**：`For the first beat nothing changes except tiny real motion — a breath, a slight shift of weight, the fabric drifting`。
3. **再推进动作**：从第二句之后才写本段要发生什么。

机制：**模型倾向于把矛盾合并，而不是二选一**。开头就要求它「继续做一件与继承画面不同的动作」，它会重掷构图来满足新指令；先让它锁定继承画面、再在同一构图上推进，才谈得上连续。

判据：**续段提示词里搜「继续 / continue / 接着做」这类直接推进的句子出现在开头，就是没写 airlock。** 这三句对 latent 续接、ref2va 换人、`AddGuide` 像素锚三条路线同样有效——它管的是模型的构图决策，不是某一套节点。

**音频连续性的第一变量是 `non_diegetic_music`，不是段尾句式。** 完整判据与 A/B 数据见下文「音频连续性」一节，这里只留写法要点。

`AddGuide.audio` 在作者这套图里**全部是 `None`（没接）**——链上没有任何音频锚点，每段声音全靠提示词撑住。

- **`non_diegetic_music` 写 `N/A`**（作者就是这么写的）。写氛围垫乐等于让每段各带一个起音，接缝处必断。
- **给足具体环境声**：风、水、剑鸣、布料。不写 `silent` / `no vocals`——那是命令它保持安静，人声自然没空间靠的是环境声足够具体，不是靠压。
- **段尾落一个具体小音效**（推水、袖子甩、剑尖挑水、光点触水）。这条只影响听感细节，改它不解决接缝跳变，别把它当修法。
- 每段 `retention_analysis` 复述上一段末帧的姿态。
- **不要用「闭环 / 回到起点 / 重新开始」表达「段间不断」**。写 `the revolution is a closed loop that begins again without ever stopping` 这类句子，模型会照字面把动作做成周期循环（实测 1.5 秒一圈，第 106 帧又回到第 70 帧的姿态，用户直接看出来）。要连续就写**单向推进**：`never turning back`、新的树干不断从画面远端进来、已走过的位置不再回到视野、相机只往一个方向漂而不回摆。检查判据：提示词里搜 `loop` / `begins again` / `back to the start`，出现就改。
- **身份必须靠点名 `<Picture N>`，只写文字描述不管用。** 参考图的权重取决于提示词有没有引用它：只写「white hair, golden eyes, white hanfu」这类纯描述，参考图退化成弱提示，出来是一张通用脸（用户一眼判「不像」）；写成 `<Subject 1> is the woman in <Picture 1>, preserving her …` 才把主体绑到图上。V1 `reference_image` 走的正是 `minimax_ref_items` 入口，提示词里不点名等于这张图白接。判据：提示词里必须出现 `<Picture 1>`，且 `subject_definitions` 第一句是「是图 N 里的那个人」。
- **画风要锁，就单独写一段 `art_style:`，点名对照哪张图并枚举具体特征。** 只写「same art style as the reference」太模糊，模型会给自己最保守的答案。可用形状：`Match the rendering of <Picture 3> exactly and keep it for the whole shot.` + 线描粗细（是否粗描边）、上色方式（平涂色块 vs 过渡渐变）、饱和度与主色、硬阴影有无、材质表现（发丝细线 / 半透纱），再加排除项（`no cel-shading` / `no photoreal` / `no 3D or CGI look`）。**前提是对照的那张图真的在参考槽里**——否则这一段只是在描述模型看不到的图。

- **「不像」的排查顺序**：先查提示词有没有点名 `<Picture 1>`；再查每段是否都重新喂了原图；最后才怀疑权重和步数。同一张资产图、同一个 hybrid 主干、同样 euler+beta 6+3 步的两条链，唯一差在提示词是否点名参考图——按这个顺序排除能一次定位，不必先跑对照。

## 效果变差时：先复现基线，再谈归因

`projects/木工坊短片/02_镜头/*/manifest.json` 是验过参数的基线档案，档位、帧数、段数、切法、实测耗时、验收数值都写在里面。**改任何东西之前先读它，把当时的完整参数复述一遍再跑。**

**一次只动一个变量**：先用成熟参数 + 新功能（如参考图）跑一版；退化就说明是新功能的问题，不退化才轮到调其他。步数、段长、参考图一起改，出了问题分不清是谁。

**「对照」的前提是找对了变量——两边取值相同的参数不是变量。** 拿一个已知能跑的模板做基线，逐项比对自己这条链时，先把**两边一样的项全部划掉**，再从剩下的差异里找原因。实测踩过：崩了之后去怀疑放大器的 `align=32`（非整数倍放大），而模板用的也是 `align=32`、跑得好好的——真正不同的只有 DiT 一个。

**用户用对照法给结论时（「原来没问题、换了才有问题」），他的判断优先于我推导的机制。** 对照实验本身就是最硬的证据；我基于源码或文档推出来的「通用件应该兼容」只是假设，而实测反例已经把它推翻了。正确动作是：顺着他的变量去验（只把那一项换回去跑一发），不是继续论证我的假设。

**修一个小毛病时不要换掉一条已验证的链路。** 用户会直接问「换节点会不会影响成功率，我们现在除了亮度以外其他效果都已经验证过了」。判据是**这个问题能不能在后期无条件修**：

| 问题 | 能后期修吗 | 该怎么动 |
|---|---|---|
| 亮度/色调偏差、接缝跳变、配乐 | 能（校色、裁帧、换音轨） | **不动生成链**，改模板里的补偿节点或做后期 |
| 动作幅度、动作跟随度、身份一致性 | **不能** | 才值得动生成侧 |

`HandTieClips` 这类链节点看起来「功能更全」，但它会一并换掉模型链、LoRA、加速节点、尺寸算法和参考接线——**每一样都是已经验证过的**。拿「亮度不够好」去换这些，风险远大于收益。同理：**先修已落的 bug（空转的节点、接错的类型），再谈换架构**；bug 修完往往问题就没了。

**同一份「看起来该通用」的第三方权重，不要拿文档承诺当可用证据。** 放大器 README 写「works directly on 24-channel latents」、按通道数看确实通用，但训练样本几乎全来自主流主干；换个训练路径不同的主干就可能出彩色碎片而不是报错。判据只有一条：**在与目标主干配对的模板上跑过，才算配套。**

**改提示词做对照时，所有段必须一起改。** 只换第 1 段、第 2/3 段留旧版，跑出来的图既不是 A 也不是 B，量出来的数说明不了任何事。同理结论要从**成片**量（接缝与段尾都在缝上），单段数据只能说明生成侧。

**别拿一次观察当因果。** 一个现象看到一次就写进流程/技能，下一轮 A/B 大概率被推翻，而且被推翻的那条已经在指导后续动作。至少凑齐「同图、同参数、只差一个变量」的两版再下结论；凑不齐就说【待复核】。

**验完没解决的改动立刻回滚，别留在图上。** 为验证一个假设把 `context_length` 22 改 39、验完发现没用却不改回来，下一轮所有数据都带着一个「已被证伪但仍生效」的变量，用户会当场问「默认不是 22 么，为什么是 39」。判据：**一轮实验结束先问「这一轮改的那个变量，现在该是哪个值」**，回到基线再开下一轮。

**结论还没定下来时写笔记，不要改规则。** 规则文件（参数表、AGENTS、`rules.py`）是长期约束，一条还没验完的假设写进去，下个会话会当定论执行。正确做法：在 `docs\参考\` 下开一份笔记，按「已验证事实（带任务 ID / 文件路径可复查）／硬约束／推论／待验证（按信息量排序，标出每项成本）／已排除的错误假设」分段——最后一节最有用，它防止下个会话重复排查同一条。规则等笔记里那几项都定了再动，**改动只改一处（`rules.py` / AGENTS 单条），不要顺手把同一结论抄进多个文件。**

**不要为验证一个猜测就开一轮长任务。** 一轮 3 段链是 7–8 分钟 GPU 时间；先找零成本证据——已有的 latent 张量、包自己的自检日志、`/history` 里的展开图、上一轮留下的产物。够不着再跑，且跑之前把「这一轮要证伪/证实哪一句」讲出来：说不清就说明还不到跑的时候。用户会对「光靠猜就在这儿给我乱跑」直接发火，这种火不是靠事后解释能消的。

**用户因方案错了发火时，不要用「马上再提交一发」代替回应。** 那会被读成「装样子」——他真正在问的是「你搞清楚错在哪了吗」。正确动作：先停（队列里还在跑的就先问要不要停），用一段话把自己的理解复述出来给他确认，确认完再动手。连续两三次在他发火时立刻跑新片，比跑错本身更消耗信任。

- **目标是多段成片时，验证就端到端跑**（段1 → 段2 → 拼接），不要用单段反复试探。单段 `success` 只证明节点能执行、latent 能落盘，**证明不了接缝**；而用户要的是缝。拿单段结果去汇报「跑通了」会被当成在跑无关的东西。不确定时先问自己：用户验收的那条片子是哪一步产出的？就从那一步往前串。
- **两段都出了片以后，先把拼好的成片给他看，再去查根因。** 有产物可拼时继续做机制分析，用户会直接打断：「你倒是先拼接给我看看到底有没有问题啊」。他判断好坏靠看成片，不靠听归因；拼接 + 换原音轨只要半分钟，比任何分析都先给出他关心的答案。顺序是：**出片 → 拼 → 量接缝与亮度 → 才谈要不要修**。

## 汇报：结论先行，用效果语言

用户问「这个工作流有什么优化」「能不能做」时，答案是**一句能不能 + 一句为什么**，不是节点清单。

- **先给判决**：能做 / 不能做 / 能做但有一个缺口。听到「能做」他才会继续问细节。
- **用观众看到听到的东西说**：「衔接处有一帧画面突然变了」「声音断了」「一镜到底」；不要用 `overlap_frames`、`previous_value`、`MatchType` 这类词。
- **节点名、参数表、源码位置留在 `references/`**；正文只说它带来什么效果、代价是什么。
- 用户说「听不懂」= 立刻换成效果语言并压到最短，**不要在同一层再补一遍机制**。第二次仍讲机制，等于没听见。
- **跑完立刻把产物剪切到项目目录并给绝对路径**（`projects\<片子>\...`），再附一行规格：分辨率 / 帧数 / 时长 / 接缝倍率。只说「跑完了」或只报 `output\` 里的路径，用户会当场要你拷出来；`output\` 按约定不留文件。
- **用 `tools/pull.py` 剪切，不要手打 `cp`**：`py tools/pull.py --pid <id> --to "projects/<片子>" --tag <版本>` 会从 history 读该次运行的产物清单、**move** 到项目目录、然后列一遍目标目录确认；缺文件直接返回非零。手打 `cp` 留副本、漏文件，还会出现「报告里报了文件名、磁盘上其实没有」。
- **报文件名之前先 `ls` 一次。** 说「已复制到 X」而文件不在，比不复制更糟——用户会去打开，然后发现是空的。
- **对照实验成批跑时，开工前一次确认就够，中间不要逐档回来问。** 用户会说「连续跑 8 秒两段、10 秒两段、12 秒两段，中间不需要向我确认」。做法：写一个顺序执行的脚本，每档自动改时长（`PrimitiveFloat` 的 `widgets_values` 与 `widgets_values_named` 两份都改）→ 清旧 latent → 跑 → 拼接 → 按「版本_档位_段数.mp4」复制进项目目录，同时挂一个 10 秒采样的性能监控（CSV + 跑完自动汇总），跑完一次性汇报；只在档位卡住或产物缺失时才中途开口。
- **中间结果的落盘文件名要带 PID 或时间戳。** 顺序脚本里每一档写同一份 `run_xxx.json`，一旦有一个实例挂了、过几分钟又把自己那份旧数据写回去，汇总出来的表就是错的，而且看不出错在哪。要么按档位分文件（`run_8s.json` / `run_10s.json`），要么文件名带进程号，跑完再合并。
- **长任务不要用 `sleep` 自旋轮询。** 用户会直接说「你不要老 sleep，等很久啊」。正确做法：`background=true` + `notify_on_complete`，然后只在收到通知或被问时查一次；要报进度就读一次日志尾部。也别短间隔反复读同一行——进度条每步才刷新一次，30 秒内读到同一行是正常的，据此判断「卡住了」会误报。
- **能自己提交就别让用户点。** 拿到 API 图之后报错自己读日志、自己改图、自己重提；让用户反复手点再回报错，等于把排查成本转给他。
- **「点 Run」不是可以摆给用户的选项。** 浏览器自动化不可用、预览面板点不动，都不是把执行推回去的理由——那条链路的替代就是 `ui2api.py` 展开 + 子图提交 + 手动推进 `clip_index`（见上文展开器四条规则）。把「你自己按一下吧」写进方案卡会被当成偷懒：“你自己操作啊，叫我干蛋”。真需要他点的只有一件：**看到进度**；那就在开工前一句说清「界面看不到高亮」，不是开工后找他代劳。
- **循环由前端按钮推进的链，可以自己动手推进，不必让用户点。** `MiniMaxH3MotionContextChain` 把「推进到下一段 → 再排队」交给界面脚本，一次 API 提交只跑一段——但那个「推进」就是个编号自增：逐段提交时把 `LoadLatent.clip_index = k−1`、`SaveLatent.clip_index = k` 手动写好，等于自己当了那个前端。**唯一必须人点的是「看到进度」**，不是「能不能跑」。所以默认接活，只提前说清「界面里看不到进度高亮（API 展开后的节点 id 是 `536:509` 这种，对不上界面的 `536`），跑完我把产物和数值给你」。
- **交单段时必须自己先声明「这条没有接缝，判断不了续接」。** 首段或单段成片只证明画质和节点能跑；用户看到好效果会以为衔接已经验证过，翻过来才发现「原来根本没有接缝」。先说不利结论，比被点破强。
- **改完参数/结构先贴结构与代价，等点头再提交。** H3 一轮 5–15 分钟，改完立刻开跑、跑完才发现方向错，浪费的不只是时间——用户会直接说「改完别急着开始」。正确顺序：把要改的节点/参数列成表 + 这一轮要验哪一句 + 预计耗时，等他确认；他点头后才动。
- **排障阶段每一个「新动作」都要先问：新提交、装插件、重启服务、跑一轮对照，全算。** 只读排查（读 JSON、`object_info`、`/history`、产物规格）可以自己连续做，不必每一步报备；但用户一说「停」，就连只读排查一起停——那句不再是技术讨论，是在叫停你自作主张的节奏。停下后只报三件事：队列里还挂着什么、哪些改动已经落盘且未回滚、待他决策的项；**不要顺手再补一个「顺便查一下」。** 停完顺手放显存（不占 GPU 也不影响任何已落盘内容）：

```bash
curl -s --noproxy '*' -X POST -H "Content-Type: application/json" \
  -d '{"unload_models": true, "free_memory": true}' http://127.0.0.1:8188/free
```

跑完用 `/system_stats` 读 `vram_free` 确认（实测从 1.4/12.9 GB 回落到空闲 11.5 GB）。
- **需要重启才生效的改动（启动参数、插件补丁）会杀死正在跑的任务——先问，不要自己停。** 一轮长任务可能已经跑了十几分钟，重启就全丢，用户会直接说「你别中断任务啊，现在又得重跑」。例外只有一个：**任务本身已经崩了**（日志尾是 ERROR、队列 `run=0`），那种情况下重启不损失任何东西，可以直接做并说明原因。

## 加不加 latent：本地未验证，“latent 更差”这个结论不成立

判据来自用户：加它太麻烦就不加，能明显更好才加，**前提是不许破坏原有结构**。

旧结论（“latent 不加”）建立在两条不够硬的依据上，别再当成定论引用：

- 那次 V1 链是**没调过参**跑的（`alignment_mode` / `context_frames` / `manual_landing_tail_frames` 全是默认值），用户判「衔接有点差」「音频有断档」是真实观感，但**不能归因给“latent 不如像素锚”**——变量没对住。
- 第三方单变量实测（见上节）方向相反：latent 交接在五个接缝上全胜、漂移少 33%。两份结论冲突，说明**本地缺一次干净 A/B**，不说明哪边对。

仍然成立的一条：给 `AddGuide` 加 latent 等于**改结构**（`AddGuide` / `ToneCompensate` 都吃图像），与“不破坏原结构”的前提冲突。所以默认仍走图像锚，但理由从「latent 更差」改成「图像锚更省改动」。

真要判，跑「同 prompt、同参数、同参考图，只差交接方式」的两版，**端到端看接缝、不看单段**，并用 dB 口径（锚保真 / 接缝相对运动 / 相对漂移）而不是只看帧差倍率——帧差低既可以是接得顺，也可以是根本没动。

## 验收（measure.py，必须 `py` 跑）

本机 `python` 无 cv2，`measure.py` 要 `py`：

```bash
py tools/measure.py seam <前段.mp4> <后段.mp4>
py tools/measure.py audio <前段.mp4> <后段.mp4>
py tools/measure.py motion <片.mp4>
```

`motion` 给活跃像素面积（峰值/均值/P10/P90），这是分辨「画质真好还是只是参数不对」最快的数：同一提示词下 20 步峰值 29.24% / 均值 11.37%，15 步峰值 15.09% / 均值 7.64%。

`measure.py tail` 在 mp4 上报「头长度异常 8104636986402275328」——safetensors 头解析被用在 mp4 上，脚本自身 bug，与片子无关；motion / seam / audio 不受影响。

音频包络（逐段/成片的 RMS 曲线、首尾秒均值、接缝前后跳变）用 `scripts/audio_env.py`，它自己找 ffmpeg 并输出可比的表：

```bash
py <技能目录>/scripts/audio_env.py 成片.mp4 段1.mp4 段2.mp4 --seam 5.15,10.30
```

**ffmpeg 是原生程序，喂绝对路径要写 `C:/…`**；MSYS 的 `/c/…` 它会报 `No such file or directory`。省事的做法是 `cd` 到工作目录、输出名写相对路径。

门槛：接缝帧差比 ≤ 2.0、音频比 0.8–1.25。

**但数值过了不等于观感对**：用户对「接缝跳一下」的判断优先于门槛值。它过了但看着跳，问题在生成侧（重叠区后半段是模型自由发挥的），不在拼接侧。

## 动作在停，但帧差看不出来：光流要另量一次

**帧差小既可以是「接得顺」，也可以是「根本没动」**——接缝两侧两帧几乎相同时，帧差同样很低。实测一条成片接缝帧差 0.17×（远低于 ≤2.0 门槛），用户仍说「动作有停顿」；换光流一量，接缝后 2 帧平均位移只有全片中位的 1–3%，就是完全静止。所以签收前两个数都要看：`measure.py motion` 的活跃像素面积回答「动得起来吗」，光流回答「每一帧动得匀不匀」。

**两个方向都要会读——「接缝帧差高」不一定是坏。** 同一题材两种交接方式的实测对照（864×480、124 帧、接缝后取 3 帧）：

| 交接方式 | 接缝帧差 | 接缝后 3 帧动量 | 实际观感 |
|---|---|---|---|
| 像素锚（`AddGuide`） | **0.17×** | 0.25 / 0.29 / 0.31× | 帧差极低但卡住：段首复述上段末帧，假无缝 |
| latent 续接 | **1.33–1.40×** | 0.90 / 0.96 / 0.85× | 有一次小跳，但动作继续走 |

判据：**接缝后动量接近 1× 才是「接着走」；掉到 0.2–0.3× 就是重复帧伪无缝。** 帧差本身只能回答「跳不跳」，不能回答「动不动」——只看帧差会把重复帧当成完美接缝。

### 接缝必须逐缝对量，不能跟全片中位比

**全局中位是个陷阱**：同一成片里各段的帧内运动能量本来就不一样（实测相邻两段分别为 5.51 与 9.72），拿「接缝帧差 ÷ 全片中位」去判，会得到两个看起来差不多、实际一好一坏的数字（同片读出 1.31× 与 1.38×，而真实情况是一条缝 1.68× 真跳、另一条 1.00× 完全正常）。

正确做法：**每条缝各自拿「前段自身末两帧差」当 1.0 基准**，再比 `d(A末帧, B首帧)`：

| `d(A末, B首) / d(A末-1, A末)` | 判定 | 处理 |
|---|---|---|
| **≪ 1**（< 0.5） | B 首帧基本复述 A 末帧 = 重复帧 | 该段多裁 1–3 帧（音频同量） |
| **≈ 1**（0.8–1.25） | 正常接续 | 不动 |
| **≫ 1**（> 1.3） | 真跳，画面内容变了 | 不是拼接问题，去生成侧查（见下条） |

一条命令出表：`py <技能目录>/scripts/seam_pair.py 段1.mp4 段2.mp4 段3.mp4`（同时打印 B 首帧→第2/3帧，判断是「跳一下就好」还是「整段错位」）。

### 全片重复帧：先量占比与间隔，再跟「已知好的片」对照

接缝分析看不出「整片每隔几帧重复一帧」——它只在缝上取数。全片 judder 要单独量：逐帧算灰度均差，取中位，把 `< 中位×0.25` 的相邻帧记成低差帧，看**占比**与**间隔分布**。

| 片（同模型、同题材） | 帧数 | 低差帧占比 | 间隔 |
|---|---|---|---|
| 10 秒档 | 243 | **0%** | — |
| 5 秒档 | 124 | **26–33%** | 几乎全是 3 |

判据：**低差帧 > 10% 且间隔恒定 = 填帧，不是接缝问题**；换拼接节点、加 crossfade 都无效。用户说「明显跳帧」时先跑这个数，别只在缝上下结论。

**必须拿同一模型的已知好片当对照。** 单看一条片子的帧差中位判断不了正不正常——「243 帧零重复」与「124 帧 28% 重复」只有并排才看得出差异；没有基线就不下结论。

**先分「latent 里就有」还是「解码才出现」**：直接读存盘的 latent，用 `safe_open` 取 `video` 张量（形状 `(24, T, H, W)`）、沿 T 算相邻步均差。实测两条链 latent 都是 0/36 低差步 = 干净，而解码出的 mp4 有 28% 重复帧 ⇒ 重复产生在解码；H3 拼接节点用的是同一套 VAE 解码，**救不了**，别为它再跑一轮拼接验证。

**根因已定案：是解码器，不是段长。** 同一份 latent（`safe_open` 取 `video` 张量 `(24,37,H,W)`，时间步 0/36 低差 = 干净）分别用两套视频 VAE 解码：`minimax_h3_video_vae_int8_convrot` → 低差帧 **26–33%、间隔恒为 3**；换 `minimax_h3_video_vae_fp16.safetensors` → **1%**。所以「每 3 帧重复」是 int8 VAE 把 T=37 展开成 124 帧时的填充，与帧数档位无关——**别再为它去试 192 帧**，直接换 fp16 解码器（4.85 GB，12 GB 卡跑 1440×768 有余量）。代价是解码变慢、多占 2.2 GB；收益是一次性消掉 28% 重复帧。换解码器不动生成内容（只在输出端，不回灌模型），所以它修不了动作循环——那类问题回提示词查。

**判屏内位移别用画面亮度质心。** 夜景里月亮/高光比人亮得多，质心会死死停在 0.49–0.50，于是肉眼明显的位置突变被量成「没变」。要判主体在画面里的位置，用主体掩码（前景分割/肤色/运动掩码），或者干脆抽帧自己看——这类「构图整体换了一次」的问题，统计量通常抓不到。

### 判「画面崩坏」之前，必须放到能分辨细节的尺寸看

多帧并排缩略图（每帧 150–200 px 宽）**不足以判「糊了 / 崩了 / 形变异常」**。实测一次误判：半透明白丝汉服的宽袖加及腰白发，在 155×291 的格子里糊成一片白，被判成「头发失控遮挡人物」；放到 560 宽单帧立刻看清——人物完整、面部清晰、能看到金色瞳孔，白色是袖子和裙摆的飘动。

规则：**先用缩略图定位「哪一段可疑」，再用 ≥512 宽的单帧确认。** 白袍、长发、浅色背景、夜景高反差这几种情况，缩略图尤其不可靠。判崩坏的门槛是「人物轮廓断开 / 肢体数量不对 / 面部结构消失」，不是「某区域一片白」。

**这类误判要在用户质疑时立刻复核，不要辩护。** 用户一句「我没看到你说的问题，是不是人被袖子挡住你识别错了」就是信号——先放大重看，看清了就直说「你说得对，是我看错了」，再给修正后的结论。

**包自带的 join 判据不能当接缝合格的证据。** `MiniMaxH3JoinMatch` 的日志（`the join moves 0.1134 against 0.1174 inside the clip (1.0x, under 1.5x) ... left alone`）拿的是**同一段内部的运动量**当参照，它会对着一条人眼明显跳的接缝报「1.0×，无需处理」。它可以说明「它没动手」，不能说明「这条缝没问题」——**用户说跳就是跳，先按上表逐缝量，别拿它的结论反驳他。**

### 接缝跳的三种形态：内容重排 / 亮度台阶 / 错位

「跳」不是一种问题，混在一起查会一路试错。三步分型，全部零采样或只用既有产物：

| 形态 | 判据 | 处理 |
|---|---|---|
| 内容重排（构图重新起算） | B 首帧在 A 全片做最近邻，**最近点正好落在 A 末帧** | 对齐是对的（不是错位）；去生成侧查 |
| 亮度/对比台阶 | 帧均值的接缝台阶 > 段内相邻帧波动 | `JoinMatch` 该管的就是它；先量再谈调参 |
| 错位（裁多/裁少） | 最近点落在 A 的中间某帧 | 按落点反推该裁几帧 |

**把帧差换算成「折合帧数」再判**：同一段内取 `d(A末, A末−1)` / `d(A末, A末−2)` / `d(A末, A末−3)` 当 1/2/3 帧基准，接缝值落在哪个区间就是推进了几帧。实测接缝 9.57 落在「2 帧 8.11」与「3 帧 9.94」之间 = 推进约 2.8 帧，本该只推进 1 帧。

**亮度台阶要单独量，它会被帧差吞掉**：逐帧算灰度均值与标准差，看接缝前后各 4 帧。实测一例——接缝 1 亮度 `+2.74`（约 +9%）、对比度 `+2.77`，而段内亮度波动只有 ±1.77，于是 8.53 的帧差里约 2.7 是纯亮度阶跃贡献的；接缝 2 的对比度台阶只有 −0.32，观感就正常。**`JoinMatch` 只削超过段内波动 1.5 倍的台阶**（`min_excess` 默认 1.5），9% 的亮度阶跃它判「1.0× … left alone」不动手——要它管就把 `tuning` 改 `manual`、`min_excess` 降到 1.0、`strength` 1.5；不改就明确接受这个台阶。

### 先在 latent 张量里验，再决定要不要花一次渲染

续接段的 latent 是普通 `safetensors`（键 `video` / `audio`，`video` 形状 `(1,24,T,30,54)`，`T = 5k+2`），**零 GPU 就能回答「钉住区对不对、该裁几帧、有没有内部 spike」**：

```bash
D:/.../python_embeded/python.exe <技能目录>/scripts/latent_align.py \
    output/h3_context/clip_00001.safetensors output/h3_context/clip_00002.safetensors --pin-tokens 12
```

两个实测结论，都改变了后续动作：

- **钉住区核对**：B 的前 12 个 token 严格对上 A 的最后 12 个（39 帧 = 12 token），距离 0.05–0.14；**错开一个 token 就变 0.34–0.47（差 4–7 倍）**。一次就能判死「trim 39 对不对」，不必靠掉帧观感倒推，也不必为它跑一轮。
- **内部 spike**：钉住区边界（第 11→12 token）处的相邻距离与全片均值持平（0.36 vs 均值 0.39），说明**断裂不在 latent 里**——那就别再调上下文长度，去像素侧找（亮度台阶 / 编码）。

**别试图用标准节点解码这份 latent**：`MiniMaxH3MotionContextLoadLatent` 的输出是 **list**（`video` / `audio` 分开），`VAEDecode` 报 `'list' object has no attribute 'is_nested'`、`LTXVSeparateAVLatent` 报 `unbind`。要出帧只能走它自己的节点链，或者干脆重跑一段把 `trim_frames` 设 0。

```bash
py <技能目录>/scripts/motion_flow.py 成片.mp4 --seams 124,248
```

判据：近静止帧 = 光流 < 20% 全片中位；健康值 < 5%。脚本同时输出相邻近静止帧的**间隔分布**——间隔恒定（比如全是 6）就说明是周期性重复帧，不是叙事上的慢动作。

**但这套统计只能判「这段整体运动弱」，判不了「哪一帧是重复的」。** 同一段素材三种测法互相矛盾：自相关 lag6 在一条 768×448 段上是 +0.78 尖峰、在同内容 1440×768 段上只有 +0.27；光流全局阈值（<20% 中位）判后者 15% 静止帧，光流局部比值（<25% 邻近中位）在同一段判 **0 个**。局部比值抓不到，说明那些低帧是连片慢动作、不是孤立重复。**用户会自己逐帧看片并推翻统计结论——这类问题以人眼为准，不要拿数字当定论。**

机制在源码里：`comfy/ldm/minimax/model.py` 的 `FRAME_PER_TOKEN = (1, 4, 4, 4, 4)`——5 个 token 覆盖 17 帧，这就是帧数必须落在 `17k+5` 网格的来历。`AddGuide` 把锚图编码成 latent 钉在 `frame_idx`（默认 0），解码时紧邻几帧被这个被钉死的 token 拖住，所以段首必然慢启动。改 `frame_idx=1/2/3` 无效（仍在首个 token 附近），改 4 会让段首失去锚而跳帧——**图像锚方案躲不掉；要生成时就没有多余帧，只能换 latent 续接，代价是漂移**。

两个已知成因，都跟提示词无关：

| 现象 | 机制 | 处理 |
|---|---|---|
| 全片每 6 帧一帧几乎不动（实测 21%）| 时间维压缩留下的重复帧；24 fps 里只有约 20 个不同姿态 | 每段丢 `mod(n,6)==0`，帧率降到 20 |
| 每段开头 **3 帧**几乎等于上一段末帧 | `AddGuide` 把锁帧钉在 `frame_idx=0`，开头几帧在复述锁帧 | 每段掐掉开头 3 帧 |

- **丢帧按段算，不按成片算**：接缝后帧号相位变了，`mod(n,6)` 对不准。成片上丢 21%→13%，单段分别丢再拼 21%→4%，再掐 3 帧降到 2%。
- **24→20 是算术**：`24 × 5/6 = 20`；硬留 24 fps 会让片子短 2.6 秒、动作快 20%、音画全错。
- **音频必须同步裁**，不能 `-c:a copy`（错位约 200 ms、结尾被切）；`atrim` 对齐掐掉的帧后音画差 18–22 ms。
- **锁帧保持几帧要逐像素量**：光流看着静止 2 帧就会少算一帧，恰好剩下一帧卡顿。逐像素比更可靠——锚帧保持的那几帧与上一段末帧的差只有 2.2–3.4，而段内正常相邻帧差是 11–17。实测 6 个接缝为 3/0/3/2/3/3 帧，**不恒定，写死 3 帧**（多掐 0.05 秒无感，少掐就留卡顿）。
- 图内根治不改结构：段输出接 `GetImageRangeFromBatch(start_index=3)` + `TrimAudioDuration`，两个节点作者图里都有。
- 成品实测：305 帧 @20fps / 15.25 秒 / 近静止 2% / 接缝后 3 帧 1.12× 与 0.60×。

完整诊断命令、ffmpeg 滤镜串与索引基准坑见 `references/motion-stutter-and-retiming.md`。

**索引基准必须先对齐**：诊断脚本报的是 1 基帧号，ffmpeg 的 `n` 是 0 基输出帧号。把 1 基的第 7/13/19 帧直接写成 `mod(n,6)==1` 会丢错一整轮，片子看着毫无变化、还以为是方法没用——先按 `(1基帧号 − 1) % 周期` 反推再写表达式，改完重跑一次诊断确认百分比真的降了。

**先拿作者自己的渲染当基准**（路径在 `VHS_VideoCombine` 的 `widgets_values.videopreview.params.cos_url`），但他那条是 1440×832 的对话戏、光流中位只有 0.38，慢到「真不动」和「动得极小」在数据上分不开——只能说测不出来。**用户后来逐帧看片确认「他这条其实也有」，所以这是 H3 的固有行为，不是本地用法问题。**实测把他那档分辨率照抄过来（0.5 MP 一采 + 二采放大 1.5 → 1440×768）后，近静止 21%→15%、**6 帧周期照旧**，所以重复帧不是分辨率造成的，必须事后丢；分辨率只影响清晰度。但**二采放大仍别改 1.0 省时间**，像素量会掉到三分之一，要省先在段数、步数上省。

## 排查：帧差对比的两个坑

1. **别用 `int()` 截断**：`int(np.abs(a-b).mean())` 会把 0.00824 截成 0，让两帧「完全相同」的假象骗过自己。一律 `float(...)`。
2. **别用冒号切 shell 变量**：`for p in "$PATH_A:x"` 会被 `D:` 的冒号切断，`src` 变成 `D`，ffmpeg 报 `Error opening input file D`。用 `|` 分隔或直接写两条命令。

ffmpeg 9.x 已移除 `-vsync`，抽帧用 `-fps_mode passthrough`。

## 这套链不能接到画布上跑

ComfyArt 画布的自定义工作流**只替换「首尾帧」那一种模式**（源码 `src/customMarkers.ts` 里写死）；参考图模式、运动、唇形、故事板都是内置图。凡需要 ref2va 原生参考 + `AddGuide` + 循环 + 色调补偿的链，**画布跑不了**。

这不是「麻烦」，是要改 ComfyArt 源码并长期维护一个 fork。不要向用户承诺「接到画布点一下就行」。

可行分工：画布只当**资产库与看板**（参考图、产物、提示词摆上去、能看能改），执行交给 agent + 脚本，产物再放回画布展示。

## 装包补模型：踩过的坑（每条都是硬规则）

**1. 下载顺序：ModelScope 直连 → 单文件镜像仓 → 最后才 HF+代理。**
官方权重全在 `modelscope.cn/models/Comfy-Org/MiniMax-H3`（`diffusion_models/`、`vae/`、`text_encoders/`、`loras/`）。实测同一时段 ModelScope 直连 36–40 MB/s、HF 走代理 0.2 MB/s，差 200 倍。
**第三方文件（turbo LoRA / 风格 LoRA / 放大权重 / hybrid 主干）常被人按文件名单独开仓**：`modelscope.cn/models/alex191/<完整文件名>/resolve/master/<完整文件名>`。用 HEAD 批量探一遍就能找到，比在 HF 上捱快得多。
**在 HF 上卡到 0.x MB/s 时不要优化 curl 参数，换源。** 具体 API、探测脚本与尺寸对账方式见 `references/model-sourcing.md`。

**2. 健康检查必须比对状态码，不能 `curl -s URL >/dev/null && echo ok`。**
curl 不加 `-f` 时 **HTTP 502 也返回 exit 0**，据此误报「服务就绪」，实际 8188 上什么都没有。一律 `code=$(curl ... -w "%{http_code}" -o /dev/null)` 再判 `= "200"`。

**3. 本机端口一律加 `--noproxy '*'`。**
同一 shell 会话里 export 过 `http_proxy` 后会残留，此后 `curl 127.0.0.1:8188` 被代理接管，返回 **502 / 0 字节**，看起来像 ComfyUI 崩了/换了个假服务。查端口前先 `echo $http_proxy`，或干脆每条本机 curl 都带 `--noproxy '*'`。

**4. codeload 先查 `default_branch`，别硬写 main。**
`main`/`master` 混用直接 404（曾因此误判 4 个包「装不上」：`scottmudge/ComfyUI_MinimaxH3HybridLoader` 与 `goohai/Goohaitools-comfyui` 是 master，`ZhiHui6/zhihui_nodes_comfyui` 走 301）。先 `curl api.github.com/repos/<r>` 读 `default_branch` 再拼 URL。

**5. 被 kill 过的下载整包重下，不要续传。**
并行 curl 被强杀后文件比远端多出 1,130,496 字节（错位写坏），`-C -` 只会把错位固定死。判据：实际字节 ≠ 远端 `x-linked-size` 就 `rm` 重来；大文件再用 safetensors 头（前 8 字节小端 = JSON 头长度）校验。

**6. 长任务先量 1 步真实耗时再外推。**
估「3 跳约 30 分钟」，实测 91 秒/步 × 14 步 ≈ 21 分钟/跳。凭感觉估会让人等一个错的数字。

**7. 用户说「以 X 为准」之后，不许再推自己的方案，也不许用「等价物」替他重构。**
导入别人的工作流，缺什么就补什么：装它引用的节点包、下它写明的模型、按它自己的步数跑。**不许**把自己的主干模型换进去、改它的步数、删它的节点、把缺的节点类型换成本机有的近亲——那是重构，不是移植，用户会当场说「不要绕，不要用你的想法重构」。
正确顺序是**先 1:1 落地（逐字节复制、一个参数不动，`cmp` 验一遍），跑得起来之后再改**；每处改动先讲清、经他点头。解释另一条为什么更好属于没听见：**方案分歧要么在开工前一次讲清，要么就闭嘴执行他指定的那条。**

**但「1:1」只约束结构，不约束内容。** 示例图自带的参考图（`character.png` 之类）和提示词是**作者的内容**，照原样跑出来的片子与用户手上的资产无关，是一次废跑——用户会当场判定「无效的测试跑了干嘛」。开跑前必须换三样：

| 项 | 要换成 |
|---|---|
| 参考图 | 用户**当前项目**的资产；多参考包把每个槽都接上（只接第一槽就浪费了多参考能力）或明确留空 |
| 提示词 | 用户**最近一版**要求写的内容（不是最早那版、更不是示例内置的），照它自己的结构格式重写 |
| 段数 | 至少 3 段。单段不产生任何接缝，用它判定「续接成不成」等于没测 |

判据：换完之后问一句「这条片子用的图、写的内容、跑了几段，都是用户刚说的那个吗」——三个都对才提交。参数（分辨率/步数/时长）可以照样板，内容不行。

**8. 原包被删 ≠ 需要自己重写实现。**
先在同一生态的其它包里找同源代码：`rkfg/ComfyUI-MiniMaxH3-Tone-Compensate` 已从 GitHub 删除（404，搜索结果索引仍在），但 `ComfyUI-Hand-Tie-Clips/tone.py` 文件头明写「ported from rkfg/... (MIT)」，接口 `source/target + mode/overlap/lut_bins` 与作者节点一致 → 按原类名补注册即等价，工作流一个字不用改。**先找移植版，找不到再谈重写。**

**9. 重启后查 `IMPORT FAILED`，端口通不等于节点齐。**
11 个包里 `kaytool`（缺 pynvml）、`zhihui_nodes_comfyui`（缺 cryptography）导入失败，端口照样 200。依赖装进 `python_embeded` 后再重启复验。
**工作流引用的每一个类型都要对 `object_info`，纯装饰节点也算。** 无连线的计时器/预览节点缺失时照样弹「缺少节点类型」挡住载入。它的包导入失败时，从日志里读包名和缺的模块（`soundfile`、`pynvml` 这类），装进 `python_embeded` 后重启；当次不想重启就把那一个节点从**测试副本**里删掉（原版留着等依赖修好），别让一个装饰节点卡住整轮验证。

**10. 重启服务只有两步：杀掉旧实例 + 跑现成启动器。**
`启动ComfyUI托盘.vbs` 已经是正确入口（它写死了 `.venv\Scripts\pythonw.exe` + `tray_app.py`，中文文件名用 GBK 编码）。不要临时改成 `Start-Process pythonw`、`cmd /c start`、裸起 `main.py` —— 每种都是一条没人维护的新启动路径，还留抢端口的孤儿。
杀进程按名字过滤，但**必须叠加进程名白名单**，否则查询命令自己的命令行里就含关键字，会把自己杀掉：`Where-Object { $_.Name -like 'python*' -and $_.CommandLine -like '*tray_app*' }`。
判断是否起了：`launcher/logs/launcher.log` 里要有 `starting comfyui: …` 和 `service running pid=` 两行；**没有这两行就是没走到启动**。
**进程数不等于实例数**：venv 建在 Store Python 上时 `.venv\Scripts\pythonw.exe` 会派生一个 `pythonw3.11.exe` 子进程，数出来是 2 个而逻辑上只有 1 个托盘。判重复看 `ParentProcessId`，不要数个数。
pythonw 失败时零输出：先用带控制台的 `.venv/Scripts/python.exe launcher/tray_app.py` 跑一次拿 traceback。

**11. `minimax_h3_hybrid_fl2va_ref2va_b25-49-int8` 不是新模型。**
`fl2va` 与 `ref2va` 有 **>97% 权重逐位相同或余弦 ≥0.9997**（932 tensor / 50 block / 形状字节全一致），差异只在每层 `adaln_proj.linear.*`（把文本／音频／视频／参考图几路模态标签路由进残差流的投影）+ `final_layer.adaln_proj` + 输出头。
`b25-49` = **fl2va 打底，只把 blocks 25–49 的 `adaln_proj` 换成 ref2va 的**（loader 文档给的推荐折中值），要覆盖的只有 **50 个 tensor / 41.5 MB**。出处 `scottmudge/ComfyUI_MinimaxH3HybridLoader` 的 `minimax_h3_analysis.md`。
=> 与其下 20 GB，可以本地拷一份 fl2va 再覆盖那 50 个 tensor，文件名取作者工作流要的那个，工作流不用改。
**验真别用字节比对**：本机两个是 `int8_convrot`（权重做过旋转）、hybrid 是 `int8`，逐字节比会「处处不同」并误判成冒牌。改用逐 tensor 余弦看归属：方向可信（实测 0–24 偏 fl2va、25–49 偏 ref2va，分界正好在 24/25），但绝对值会被旋转压到 0.05–0.6，**能判方向、判不了强度**。

**12. 新式 `io.Combo` 的选项在 `[1]["options"]`，不在 `[0]`。**
`object_info` 里这种输入返回的是 `["COMBO", {"tooltip":..., "options":[...]}]`，而老式是 `[["a","b"], {...}]`。按老式解析会拿到字符串 `"COMBO"` 并当成「选项为空」，据此误判模型没被识别，甚至白重启一次服务。判模型在不在，先打印原始 JSON 看一眼形状，别套记忆里的旧结构。

**13. 模型文件只要存在，界面就不报缺失——哪怕只下了 30%。**
ComfyUI 的「缺失模型」只看文件名在不在目录里，不看字节数。所以「界面不报错了」不等于能跑；半截文件照样能通过检查，一跑就在加载阶段炸。
判可跑的唯一依据是**尺寸对账**：拿源头的原始字节数（仓库 API 的 `Files[].Size` 或响应头 `x-linked-size`）与本地 `os.path.getsize()` 比，相等再用 safetensors 头验一次结构。**期望值不要由取整后的可读值反推**——按「19.53 GiB」反算会造出一个不存在的 416,400 字节缺口，然后反复「补」一个永远补不上的数。

**14. 错版工作流导入时，COMBO 显示名过期会让整串 widget 错位一格。**
`BlockSparseAttention` 存的是旧版下拉显示名 `"Sol-Attn (adaptive tau)"`，本机只认 key `sol-attn`，于是动态分支解析失败、后面所有值按静态槽位读：`start_percent` 拿到 tau 的 1.3、`min_tokens` 拿到空串、`extra_tokens` 拿到 12288、`sink_conditioning` 拿到 256。服务端报错只能看出最后一个（`Failed to convert ... min_tokens`），**必须看完整的四条才能定位到“错位一格”**。
同版本另一个坑：`tau` 在本机是 `sol-attn` 分支的**动态子参数，不占 `widgets_values` 槽位**（8 槽），而作者旧版里它占第 2 位（9 槽）。判据：服务端报哪个参数拿到了它的前一位的值，就能反推出本机是几槽。
**能先旁路就旁路**：这类纯优化节点（稀疏注意力 / 缓存 / TE 加速）先 `mode=4` 把片子跑通，值按本机槽位留对，之后再开——为了一个可选优化节点反复让用户手点重跑不值得。

**15. 不要把问题推给作者的工作流，先读 tooltip / 源码。**
接线形状看着像错的，很可能是有意设计。实测 `MiniMaxH3AddGuide.image` 的 tooltip 明写「多帧批次按 **clip** 锚定，裁到模型合法长度 5/22/39…（17k+5）；少于 5 帧才只用第一张」，所以作者把整段 `VAEDecode` 直接接进 `image` 是**故意用整段画面锚**，不是「漏了取末帧」——按接线形状下的结论被用户当场质问「你确定是作者的问题不是你的问题」。
判据：**能在 `object_info` 的 tooltip 或节点源码里找到依据才下结论；找不到就只说「这条接线我还没看懂」，不归因。**

**16. 优化节点被旁路后，它下游的取帧/取音节点会变成死支并可能引入依赖环。**
把某段的 `AddGuide.image` 改接到「上一段末帧」时，若那个 `GetImageRangeFromBatch` 的源在**该段自身的下游**，提交会报 `dependency_cycle` 并把沿途节点全列出来。先把环上每个节点的上下游画出来再改接线；该段的二采分支往往不能拿它自己的解码输出当锚。

**17. 下载脚本里 `--noproxy` 的参数必须用数组传，不能写成 `$extra` 再展开。**
`extra="--noproxy *"` 然后 `curl $extra` 时，`*` 会被 glob 展开成当前目录全部文件名：`--noproxy` 吃掉第一个当参数，其余全被当成 URL 去解析（报 `Could not resolve host: <你某个素材的文件名>`，`curl` 返回 6/23 且一个字节都没下）。改 `local -a A=(...); A+=(--noproxy '*'); curl "${A[@]}"`。
**同源的一条：`curl.exe` 是原生程序，不认 MSYS 的 `/m/...`。** `-o /m/comfyui/...` 报「系统找不到指定的路径」，而同一条命令里的 `mkdir` / `stat`（MSYS 工具）全部正常，看起来像「目录不存在」。给 curl 的入参一律写 `M:/`、`D:/` 盘符形式。

## 多段图：锚帧节点一个都不能旁路

大型多段工作流（作者的「二采五段加速流」这类）用一串 `GetImageRangeFromBatch(-1, 1)` 把「上一段末帧」送给下一段：

```
段1末帧 → 段2 一采 + 段2 二采
段2末帧 → 段3 一采 + 段3 二采
…每个锚节点两个下游：一采的 AddGuide 和二采的 AddGuide
```

**旁路一个锚节点 ≠ 删掉它**：ComfyUI 的旁路会把同类型输入原样透传，所以 `GetImageRangeFromBatch` 被旁路时，下游 `AddGuide.image` 接到的是**整段 124 帧的 IMAGE**，不是单帧。`AddGuide` 对多帧输入的语义是“把整段当 clip 锚”（tooltip 原文：*Multi-frame batches are anchored as a clip, cropped to 5/22/39… frames*），于是锚失效 → 接缝直接崩（实测帧差从 0.43× 飙到 13.17×）。

判据：减少段数时，**只关掉「不属于保留段」的锚节点**。段 1..N 的锚链是链式的——关第 N+1 段的链，不能动第 N 段的锚。

**段号不要按节点 id 相邻猜。** 作者的 SetNode 变量名里直接写了段号（`low_sigmas_0_段3`），用「变量名 → 源 → 消费者」反推才准；按实例 id 相邻推把「一采 616 → 二采 615」当成两段，直接把段 3 的锚当成了段 4 的锚。
追踪脚本思路：`SetNode.widgets_values[0]` 是变量名，它的输入连线给出源，同名 `GetNode` 的输出去向给出消费者。

**锚节点归属于「它从哪取末帧」，不是「它喂给谁」。** 一个锚节点同时喂两段（一采 + 二采），按下游数会数出两个答案。看它的 `images` 输入接的是哪个子图实例：接段2 二采的那个锚就是「段2→段3」的锚，减到 3 段时**必须保留**；接段4 二采的才是可以关的。

**拿作者原图的 mode 当基线逐个核，别凭语义猜。** 这套图四个锚（取段1/2/3/4 末帧）在原作者那里**全部 `mode=0`**。改段数时先列一张「锚 → 取谁 → 喂谁 → 原图 mode」的表，只关真正无下游的那几个；关多了接缝崩，关少了只是空转。

**给锚节点写 `title`**（`锚1 段1末帧→段2` 这样）。默认全是「Get Image or Mask Range From Batch…」，和用户在界面上对话时会各数各的格子，反复对不上——实测量错两次，都是把相邻的锚当成同一个。

**磁盘上改了 `mode`，不等于界面和实际提交生效。** 界面持有的是载入时的副本，不会自动刷新；我提交的长任务走的又是从 history 取回的 API 图（早期状态）。三份状态可以同时不一致。判据：**要说「已改回启用」就同时说「需要重新打开工作流」**；要确认这一轮实际跑的是哪张图，看 `GET /history/<pid>` 里的 `prompt[2]`，别看磁盘文件。

## 段首总有 2–3 帧不动的真正原因：`17k+5` 的时间维结构

```python
# comfy/ldm/minimax/model.py:30
FRAME_PER_TOKEN = (1, 4, 4, 4, 4)   # 5 个 token 盖 17 帧；只有第 0 个 token 是 1 帧
FRAME_RESCALE   = 5.0 / 3.0
```

`17k+5` 帧数网格就是这条结构来的（5 token × 平均 3.4 帧 = 17）。

`AddGuide(frame_idx=0)` 把图钉在第 0 个像素帧（token 0，只盖 1 帧）；但 token 1 盖第 1–4 帧，它是从被钉死的 token 0 往外推的，前几帧推不动。实测 6 个接缝：多数 **3 帧**、个别 2 帧；这几帧与锚帧的逐像素差稳定在 2.2–3.4（正常相邻帧差 11–17），第 4 帧起跳到 5–15。

**在像素锚方案里消不掉**：`frame_idx` 改 1/2/3 仍在第一个 token 附近；改 4 则段首无锚无上下文会跳；锚 5/22/39 帧片段更糟。要做到“生成时就没有多余帧”只能传 `previous_latent` 的 `H3ContinuousStart/Continue`，代价是没有像素锚、会漂。

判据：换分辨率（768 还是 1440）、换题材、换段长，这个数字都不变——它就是“锚帧 + 4 帧一 token”的结构代价。要清掉只能后期每段掐 3 帧（音频同量裁切）。

### latent 交接的长度是算出来的，不是拍的

同一条 `1/4/4/4/4` 结构还决定了一件事：**latent 尾片只能从 token 边界切**。合法交接长度是 `17m+5` 帧（→ `5m+2` latent 步），所以尾片永远起自 token `5(k−m)`——5 的倍数，即周期位置 0。从别处切，尾片第一个 token 会声称盖 4 帧、而新编码只盖 1 帧，**整个锚偏 3 帧**。

这解释了为什么 `39 帧`（=1.625 s）在三个互相独立的实现里反复出现（loopforge0 的 handoff、Herrgotts 的 `context_frames=39`、Latent-Relay 的尾片）——是算出来的合法值，不是拍的。

### latent 交接 vs 像素锚：第三方单变量实测

有人在 12 GB 卡上把同一条六镜头（6×4 s，480×864，4 步 turbo）渲染两次，只差交接方式：

| 指标 | 像素交接 | latent 交接 |
|---|---|---|
| 锚点保真（每接缝 dB） | 22.0 / 19.4 / 17.1 / 17.3 / 17.6 | **22.7 / 21.9 / 18.4 / 19.0 / 19.0** |
| 均值 | 18.7 dB | **20.2 dB（五个接缝全胜）** |
| 接缝相对局部运动 | −1.82 dB | **−0.40 dB** |
| 相对第 1 段的 latent 漂移 | 2.049 | **1.366（−33%）** |
| 每段耗时 | 5 min 06 s | 同 |

要点：**漂移不是越传越烂**——latent 交接比像素交接少漂三分之一。原因是像素交接要「解码 mp4 → 读回 → 再 VAE 编码」，那是二次有损；latent 尾片是原始采样状态，锚点天生精确。

现成实现可直接拿来比基线：`loopforge0/ComfyUI-H3-Continuous`（MIT，无 pip 依赖，需 ComfyUI ≥0.34）。它自带 `workflows/h3_continuous.json`（UI 格式，一键 Run）+ 四个测量脚本 `tools/check_joins.py`、`latent_drift.py`、`face_drift.py`、`bench_chain.py`——**用它当验收口径**（锚保真 dB / 接缝相对运动 dB / 相对漂移），比光流阈值那套有可比性。它的默认是 `ref2va` 权重 + 每段同一张参考图 + `res_multistep` + 20 步；要快档就把 `BasicScheduler.steps` 降下来，**但换 LoRA 就不能再拿它的 dB 数字当对照**——那是特定 LoRA + 特定步数测出来的。

## 评估别人的工作流：先确认他的演示跑了几段

拿到“效果很好”的演示片，第一件事是数帧数对不对得上格点：

- `362 帧 @24fps = 15.08 秒` → 362 = 17×21+5，**单段**，零接缝。
- 那就不能用它证明“他的拼接没问题”——它根本没拼过。单段里也不存在 `AddGuide` 锚帧，所以段首 3 帧停帧不会出现。

实案例：作者演示片是 1440×832 单段 VFX 运镜，他自己的 5 段工作流拼接后同样会有段首停帧。用户先认定“人家的工作流肯定没问题、是我用法不对”，实测后他自己看片也承认“仔细看其实也是有的”。**先验证演示的形态，再接受“人家更好”的前提。**

**作者标注的缺陷等于设计约束，不能用“我们暂时没遇到”打发。** 他写在节点注释里的话（“裁掉多余的一秒会时长不够”“提示词里的严格时间会造成匹配不上”）说明他**试过这条路并退回**——那不是避坑提示，是他踩过之后留下的边界。碰到这种注释，逐条落成设计约束再动手：重复帧必须裁、生成帧数要按 N+K 反算、提示词时间轴要覆盖含前导段的全部帧。调试工作流时尤其如此——我们不是在出片，是在把这条路走通，暂时没撞上的问题不代表不存在。

## 音频连续性：`non_diegetic_music` 必须是 `N/A`

**接缝处音频断层的主因是音乐，不是段尾写法，也不是段长。** 单变量 A/B（同图、同 5 秒、提示词其余部分不动）：

| `non_diegetic_music` | 段尾 → 下段头 RMS | 跳变 |
|---|---|---|
| 写一段氛围垫乐（`sustained string drone…`） | 0.0023 → 0.1135 | **49×** |
| 作者的 `N/A` | 0.005 → 0.004 | **0.8×** |

机制：每段独立采样，带音乐会各自生成一个**明确的起音**，于是每段开头“啪”一下顶起来、段尾随乐句收掉，段间必然断开。改 `N/A` 后每段只剩环境声，接缝自然连上。作者六段结构的最后一行就是 `non_diegetic_music: N/A`，照抄。

**已排除的两个猜测，不要再当修法写进流程**：段尾写 `still` 不是原因（改成可听小动作后跳变 56×→49×，基本不变）；段长也不是（换 10 秒段照样掉尾）。这两条改了都没用。

**音频链本身不锚定**：作者 8 个 `AddGuide` 的 `audio` 输入全是 `None`，段间音频由 `AudioConcat(mode='after')` 直拼。`AddGuide.audio` 支持把上段尾音钉在本段开头（tooltip：*Soundtrack to anchor starting at the same frame index*），但那是改结构；先把 `N/A` 做对，仍不满意再谈。

### 音频要真延续，锚窗口必须向后 —— 这是提示词改不出来的

`AddGuide` 的音频锚是**从某一帧向前**走的（`Soundtrack to anchor starting at the same frame index`）。要接住的是一段**已经播完**的声音，方向正好相反：钉住的窗口必须**结束在接缝处、往回覆盖已播过的那几秒**。

> 这才是「模型继续你的曲子」和「模型写一段听起来像的」之间的差别；**在有节拍的东西上一听就出来。**

所以音频接缝的顺序是：先量（`scripts/audio_env.py`）→ 是**起音顶起来**就先把 `non_diegetic_music` 改 `N/A`（省事、已验证）→ 仍断就说明需要真正的向后锚窗口，那已不是提示词层能解决的，要换 `AddGuide.audio` 或走 latent 续接（AV latent 一起带）。**别在这条链上继续改段尾句式或段长** —— 那两条已被单变量 A/B 排除。

量法：`scripts/audio_env.py` 逐段/成片的 RMS 包络与接缝跳变（见「验收」）。

## API 提交的陷阱：节点校验失败会被静默丢弃

**先查提交响应里的 `node_errors`，再去等结果。** `/prompt` 即使整条链被判无效也照样返回 `prompt_id`，只是多带一个非空的 `node_errors`；此时实测只执行了图里那个无依赖的文本节点——**0.01 秒返回 success、一个产物都不产出**，看起来像「跑得很快」。判据：

```python
r = post("/prompt", {"prompt": graph})
if r.get("node_errors"):
    raise SystemExit(f"节点校验失败：{r['node_errors']}")
```

三次「success 但没产物」都是这么来的。把这个检查写进提交函数，比事后翻日志快一个量级。

**最常见的触发源是文件类输入指向不存在的文件。** 从别人机器搬来的图里 `LoadImage.image` 是那台机器的 UUID 文件名（`9C355D58-….PNG`），本机没有 → 该节点 `custom_validation_failed` → 响应里的 `dependent_outputs` 会把整条下游都列出来作废。**移植一张图之后，先把每一个 `LoadImage` / 载入类 widget 逐项换成用户现有素材，再谈跑。**

用 `/prompt` 提交 API 图时，**某个节点参数缺项/越界 → 该节点和它的下游一起被丢弃，但整条 prompt 仍返回 `success`**（日志写 `Failed to validate prompt for output N: … Output will be ignored`，因为另一个输出节点如 VHS 跑完了）。

判据：**看 `history[pid]['outputs']` 里出现了哪些节点 id**。出片 ≠ 你要的节点执行了。

典型事故：`H3ContinuousAnalyzeHandoverV14` 少 10 个必填项 → 它下游的 `H3ContinuousSaveLatent` 一起不执行 → `output/h3_latent2/` 根本没建 → 下一段无物可接，链断在第一段，而人只看到一条 5 秒短片。

铁律：**必填 widget 一律从 `/object_info/<class>` 的 `default` 补全，不手抄旧工作流的参数**。旧图是旧节点版本的快照，参数会少；`AnalyzeHandoverV14` 在老图里 9 个参数，现版要 19 个。

写生成器时把“目录 → fill(class, overrides, linked)”做成固定形状：遍历 schema 的 required+optional，linked 优先、overrides 次之、否则吃 default。这样节点升级不再炸。

## API 图别指望转成 UI 图

写通用 api→ui 转换器不划算：UI 的 widget 顺序由 `object_info.input_order` + 动态 combo 子参数（如 `MinimaxH3LatentUpscaler3D` 的 `mode.scale`）决定，靠 schema 猜必错位（实测 15 处：`lora_name`/`strength_model` 直接颠倒，Upscaler 的 `mode/align/force_unload/device` 整体错一格）。

要在界面里跑，就**拿作者那份 UI 格式图做底，只换入口节点与接续节点**，其余节点一个不碰，widget 顺序天然正确。写完手写 UI 图用现成的 `tools/ui2api.py` 反向转一次做往返校验，比“看起来对”可靠。

另外：**界面里显示的是用户自己打开的那份文件，API 提交不会替换它**。脚本跑长任务时用户盯着界面会觉得“还在跑老模板”——要主动说明这一点，或直接把改成 UI 版的图交给他按运行。

### 把图放进界面：列表只在页面加载时拉一次

把 JSON 拷进 `ComfyUI/user/default/workflows/` 之后，**用户那边的列表可能仍然看不到它**——前端的工作流列表是页面加载时拉一遍的，不轮询。所以：

1. 先自证服务器已认到，再让用户查界面（否则会以为是文件没放对）：
   `curl -s --noproxy '*' "http://127.0.0.1:8188/userdata?dir=workflows&recurse=true&split=false"`
2. 让用户 **Ctrl+F5 强刷**，或直接给直链 `http://127.0.0.1:8188/?workflow=<文件名不带扩展名>`。
3. **命名要便于找**：避免文件名里带多个点（`X-v0.7_原版.json` 这类既难念也难搜），加 `00_` 前缀让它排在列表最前。用户说“我没看到”时，改名 + 给直链比解释机制有用。

拷进去之后打开会是一堆红节点——新装的包不重启不会进 `object_info`。**这属于已知状态，先讲清再让他打开**，否则红节点会被当成“你装错了”。

## 两采 + latent 续接：只有**续段**不能叠加（首段可以）

**准确说法：`H3ContinuousContinue` 不能吃放大后的 latent；`H3ContinuousStart` 可以。** 别把这条写成「latent 续接一律不能放大」——首段放大二采是跑通过的（960×512 一采 → ×1.5 → 1440×768 出片，243 帧成功）。

| 段 | 用的节点 | 放大二采 | 原因 |
|---|---|---|---|
| 第 1 段 | `H3ContinuousStart` | **成功** | 不接 `previous_latent`，conditioning 里没有按分辨率算好的锚行 |
| 第 2..N 段 | `H3ContinuousContinue` | **崩** | 它要吃上一段 latent，锚行索引在建 conditioning 时就按 base 网格写死 |

续段有两道坎，第二道才是致命的：

| 坎 | 现象 | 修得掉吗 |
|---|---|---|
| latent 分辨率不同 | 存了二采（×1.5）的 latent 去接 base 分辨率的生成 → 报 `direct latent continuation requires identical resolution` | 能：续接改用一采 latent |
| conditioning 里的锚行索引绑死 base 分辨率 | 改完上一条仍在**采样器内部**崩：`value tensor of shape [6720, 96] cannot be broadcast to indexing result of shape [15120, 96]` | **不能**，除非改插件源码，而改完锚的语义就变了 |

拆数：`6720 = 480 token/帧 × 14 帧`（base 32×60 网格），`15120 = 1080 × 14`（放大后 48×90 网格），比值 2.25 = 1.5²，正好是放大倍数。

机制：`H3ContinuousContinue` 在建 conditioning 时就把锚行索引按当时的 latent 尺寸算好写进张量；放大后 token 数变多，索引落不上新张量 → `calc_cond_batch` 广播失败。而 `AddGuide` 的锚是**采样时按当前 latent 尺寸现算**的，所以作者的放大二采能跑通（1440×768 实测通过）。**这也解释了 loopforge0 和 Niko 的包为什么都不做放大**——Niko 的 `Refiner Pass` 是同分辨率一步混合，锚始终有效。

**判据：两个 `SamplerCustomAdvanced` 的 `guider` 指向同一个节点，就等于共用同一份 conditioning，也就共用同一份分辨率约束。** 一采/二采接同一个 `BasicGuider` 时，放大 latent 就等于把二采推出这份 conditioning 的适用范围。所以「一采出片、二采只出片、续接只用一采 latent」也救不了它——崩在二采自己的采样里，与续接无关。要并存只能给二采另配一份不带锚的 conditioning（纯文本 + 参考图），那二采就退化成普通的放大低步精修，仍不如单采划算。

### 顺带算清：两采在 turbo 档下是负收益

单位 MP·步（面积 × 步数，同卡同模型近似线性）：

| 方案 | 一采 | 二采 | 合计 |
|---|---:|---:|---:|
| 两采 6+3（作者配置） | 2.95 | 3.32 | 6.27 |
| **单采 4 步 @1440×768** | — | — | **4.42** |
| 单采 4 步 @1152×640 | — | — | 2.95 |

两采的用途是给**非 turbo 模型**省钱（20 步全跑 0.5 MP 太贵）。换成 turbo 4 步后，低分辨率那半边的费用优势消失，还多付一次放大 + 二采的固定开销——**比直接高分辨率单采贵 42%**。所以走 latent 续接就单采，不要为了「沿用作者结构」把两采一并搬过来。

唯一要实测的是显存：1440×768 全程高分辨率，12 GB 卡扛不扛得住得跑一次才知道，扛不住退 1152×640。

### 二采即使不出错也会削动作幅度：动作片要走单采直出

`MinimaxH3LatentUpscaler3D` 放大 1.5× 之后只给 3 步精修（二采 `noise` 接的是 `DisableNoise`，无噪声重绘），**放大时被平滑掉的运动幅度补不回来**。实测同一条源片：一采 512×960 双臂高举、手臂完全伸展；二采 768×1440 轨迹跟得住，但每个动作都做小一圈——抬手更低、伸展更短，看起来正是「软绵绵」。

判据：**逐时刻并排抽帧比幅度，不比构图。** 两张的构图和姿态序列可以完全一致，差的是抬手高度、伸展长度这类极值；这种情况用活跃像素面积也判不出来（它回答「动得起来吗」，不回答「动到位了吗」）。

动作保真优先时**不做二采，一采直接跑目标分辨率**：没有那个「看着更清晰、动起来更软」的中间层，出片就是模型自己的运动，改参数也是单层归因。代价按 MP 算，实测 512×960（0.46 MP）6 步 **80 s/步**、同一步数到 768×1440（1.11 MP）约 **120 s/步**。

**排查「动作软」时先让一采和二采各挂一个输出节点。** 只出二采时，“软绵绵”根本无法区分是生成侧本身软、还是二采削的——实测用户自己抽一采的帧看，才发现「一采的力量感是对的」，前面关于 LoRA / 加速节点的归因全部作废。加法：`子图.denoised_output → LTXVSeparateAVLatent → VAEDecode / VAEDecodeAudio → 第二个 VHS_VideoCombine`，两个前缀分 `pass1_<尺寸>` / `pass2_<尺寸>`。一采多一次解码约 40–60 秒，换来的是一次就能定位到环节。

**删 `SplitSigmas` 改成 `steps` 直接设，结果会变。** 两种写法不是等价变换：`BasicScheduler(steps=9) + SplitSigmas(6)` 取的是九步曲线的前 6 步，`BasicScheduler(steps=6)` 直接给的是六步全程的曲线。实测同一份输入两者 PSNR **27.57 dB**（明显不同，不是编码噪声），动作细节有偏移。要复现某个成功案例就照它自己的写法抄（`c4d1bff3` 是 `steps=6` 直接、没有 `SplitSigmas`）；改之前先确认目标是不是这条曲线，否则画面差异会被误判成别的原因。

### 加速节点在这个规模几乎不提速，却要付质量

同一段 512×960 / 6 步实测：全套加速（`EasyCache` + `BlockSparseAttention` 稀疏 0.2 + `comfy kitchen` INT8 注意力后端 + `SageAttentionPatch`）**80.2 s/步**；裸 UNET、零加速 **77.0 s/步**。四个手段合计只快 **3.9%**。

所以「为了速度保留加速节点」在这个规模上不成立——瓶颈在模型前向本身。要动就先核两件事：① 这几个节点是不是真在链上（作者模板里 `TESpeedMiniMaxH3` 就是孤立节点，没接进主链，改它不产生任何效果）；② 各自吃的是速度还是质量（`EasyCache` 跳步、稀疏注意力、INT8、Sage 四条都同时吃质量；`ReservedVRAMSetter`、`ModelAttentionBackend` 只碰显存与后端选择；三个 LoRA 与 `SigmaShift` 纯吃质量、一点不提速）。

### 优先级：2 采是性能优化，排最后

用户定的顺序是 **① 循环（不吃资源地无限延长）→ ② 接续（画面/动量不断）→ ③ 参考（身份不漂）→ ④ 2 采加速**。四条里前三条决定成片成不成立，2 采只决定快慢，而且画质本身已经不差。

**不要为了沿用作者的两采结构去动主干。** 判断该不该碰 2 采时问一句：这条路走不通，片子还能不能出？能，就别碰。已经验证过的替代路线（单采 4 步 + latent 续接）比修两采便宜一个量级。

## 分辨率档位：12 GB 卡上的实测边界

| 档位 | 基础 | 二采 | 一采每步 | 首段 | 续段 | 显存空闲 |
|---|---|---|---|---|---|---|
| **0.5 MP（舒适）** | 960×512 | 1440×768（1.05 MP） | 13 s | 251 s | 393 s | ~7 GB |
| 1.0 MP | 1344×768 | 2016×1152（2.21 MP） | **42.8 s** | 13.3 分 | **21.8 / 22.2 分** | **1.1 GB** |

**超线性是空间维度平方的正常结果，不是异常**：耗时 ≈ `86.7 + 18.80 × T_latent × S²`（`S` = 每帧空间 token 数 = 宽/32 × 高/32）。1.0 MP 把 S 从 480 提到 1008，S² 涨 4.4 倍——公式预测 795 s，实测就是 795 s。**分辨率在空间上是平方计费的，帧数只是线性**，所以加段长便宜、提分辨率极贵。完整公式、三点校验与段长/档位对照见 `references/performance-model.md`。

### 两个预算共同指向 10 秒

显存侧（每步总 token）：

```
总 token = T_latent × S      T_latent = (帧数−5)/17×5+2      S = 宽/32 × 高/32
```

| 配置 | 总 token | 二采每步 |
|---|---|---|
| 243 帧 @1440×768 | 77,760 | 65 s（快）|
| 124 帧 @2016×1152（2K）| 83,916 | 309 s（慢）|
| 362 帧 @1440×768 | 115,560 | 313 s 首段 / 478–534 s 续段（慢）|

阈值落在 `(77,760, 83,916]` → **每步预算约 78,000 token**。同预算下各分辨率的段长上限：1440×768 → **243 帧（10.1 s）**、1344×768 → 260 帧、1152×672 → 345 帧（14.4 s）、1728×960 → 158 帧、2016×1152 → 107 帧（4.5 s）。**所以 12 秒（294 帧）在 1440×768 上必然超预算，不必实测**——这是把「未测边界」压成「按预算判不可行」的正确用法。

帧数与分辨率可以互换：**时间轴是线性计费、空间是平方计费**，所以「想更长」只能降分辨率（1152×672 能到 14.4 秒，且每成片秒便宜 34%），不能靠堆帧。

内存侧：**卡住的不是物理内存，是「提交」额度。** 提交上限 = 物理 + 页面文件；Windows 在程序申请时先记账，不管有没有真碰那些页，所以「可用物理还剩 9 GB」和「还能不能再要内存」是两回事。实测这台：物理 31.8 GB、页面文件只在 M:（**和模型同一块 NVMe**）且系统会自动缩（见过 25→18 GB，提交上限于是在 60.6 与 51.1 GB 之间浮动）——**跑之前先读当下的 commit limit，不要用几小时前的数**。

| 档位 | 提交峰值 | 页面文件峰值 | 可用物理内存最低 |
|---|---|---|---|
| 192 帧（8 s） | **49.7 / 51.1 GB（97%，顶线不超）** | 3,045 MB | 8.88 GB |
| 243 帧（10 s） | 约 51 / 51（到线） | — | — |
| 362 帧（15 s） | 59.2 / 60.6（当时上限）→ 换出 3.25 GB | 3.3 GB | 4.2 GB |

峰值 ≈ `19.5（主干常驻）+ 激活（5 秒 2 GB / 8 秒 3.2 GB / 10 秒 4 GB / 15 秒 7.5 GB）+ 系统 4–5 GB`。

**用户会直接问「物理内存还空着，为什么去用虚拟内存」。** 按提交额度解释，并说明**关掉页面文件不是「强制用内存」，而是把上限砍到等于物理容量**（32 GB < 需要 49.7 GB → 半路 OOM）。抬高上限只有两条：加内存（上限直接涨、且不再换页）、把页面文件**调大并挪到模型以外的盘**（上限涨，但换页仍在盘上）。选页面文件放哪不看盘速看**隔离**：实测换页流量平时只有几 MB/s、峰值 130 MB/s，SATA 固态（D: 写 408 MB/s）完全够；关键是别和 19.5 GB 的模型读抢同一块 NVMe。

**但「提交顶到上限」不等于「发生换页」，不能拿它预测卡不卡。** 实测 8 秒档全程：已提交在 45.8–49.7 GB 之间摆动（**波动 3.93 GB**），而页面文件始终 3026–3045 MB（**波动 19 MB**）——提交涨了 4 GB，实际一个页都没搬。系统在额度紧张时会**自己扩容页面文件**（同一轮里提交上限从 49.12 涨到 51.14 GB），所以「逼近上限」只是记账满，不是搬运发生。判据只有一个：**任务期间页面文件占用涨了多少**（<100 MB 就等于没换页）；要更硬的证据再采 `\Memory\Pages Input/sec`（硬缺页）与磁盘队列长度。用户会直接指出「你这个只是靠实测」「提交不能说明交换了多少」——先承认提交是间接指标、没有预测力，再给「页面文件波动」这个直接量。冷知识：任务管理器里「分页缓冲池 / 非分页缓冲池」是 Windows 内核自用的池（各 1–2 GB，与模型无关），拿它们判断卡顿必错。

**初始化耗时是平滑增长、没有跳变，别把它当资源墙的证据。** 实测一采初始化 27 s（8 秒档）→ 33 s（10 秒）→ 70 s（15 秒）；二采 1:37 → 2:06 → 5:11～11:17。逐档平缓上升 = 计算量与权重重载量在增加；若真撞上内存/换页墙，会看到某个点突然跳几倍。要报「是不是撞墙」先看曲线形状，再看绝对量。

两条独立约束（78k token、≲26 GB 内存）都落在 **10 秒**——定版段长的依据不是「跑得动」，是两本账都刚好不越界。用户问「控制内存峰值到不用交换的值不就行了」时，按这两张表答，并说明真正该砍的是段长而不是系统页面文件。

**「显存空闲只剩 0.0x GB」不能当换页证据。** ComfyUI 本来就会把显存吃到接近 0，这是常态；拿 `vram_free` 归因会把任何正常运行都判成瓶颈。要证明在搬数据，必须同时采 `\Memory\Pages/sec`、硬页错误、模型盘与系统盘读写——用户会直接点破这条（“显存一定是被占满的，重点是内存和交换次数”）。在拿到那几个数之前，只说「超线性已实测、根因未测」，不要说「因为换页」。

### 后台资产索引器：6 倍降速，先排除它再看参数

ComfyUI 0.41.3 自带一个「资产浏览器」索引线程（ComfyUI 源码的 assets 子包里那个 seeder 模块，由同包的 lifecycle 模块的 `run_asset_startup()` 拉起），启动后会在后台**全量扫 `models` / `input` / `output` 并逐文件算哈希**（`ScanPhase.FULL` = 文件扫描 + ENRICH）。它跟生成毫无关系，但我们不用那个浏览器，所以纯属白烧 IO，而且**完没警告**：只是每步偷偷变慢。

实测：同一条 124 帧任务，seeder 一启动，一采每步从百秒级升到 **508 s/步**（相邻两步 233 s → 508 s，日志里 `Seeder start` 那行就是分界点）；`output` 堆到 710 MB / 131 文件、`input` 195 MB / 87 文件时最明显。

**修法一：启动参数加 `--disable-assets`（根治）**。改 `launcher/tray_app.py` 的 `args` 列表，与 `--disable-pinned-memory` 并列，两条都不能丢。验证两层：

```bash
# 1) 进程参数里真有这条
powershell -NoProfile -Command "Get-CimInstance Win32_Process | ? {$_.Name -like 'python*' -and $_.CommandLine -like '*main.py*'} | Select-Object -ExpandProperty CommandLine"
# 2) 资产 API 被判死（不是 404，是这个）
curl -s --noproxy '*' http://127.0.0.1:8188/api/assets   # → {"error":{"code":"SERVICE_DISABLED"...}}
```

**判「seeder 到底还在不在跑」必须只看最后一次服务启动之后的日志**：重启前旧进程的 `Seeder start` 行会一直黏在日志尾部，按「最近 N 行里有没有 Seeder」去判必错（实测把旧行的 `roots=('output',)` 当成了新进程还在扫）。正确做法是先定位最后一条 `Starting server` / `Total VRAM`，只看它之后的片段。

**修法二：清目录（治存量）**。`input` / `output` 只是中转区，堆得越多扫得越久——这也是「产物必须归档进项目」除了整洁之外的性能理由。清理只做移动不做删除，先归位再重启。

效果：`--disable-assets` + 目录从 905 MB 降到 57 MB 之后，同一条 124 帧带参考视频的任务回到 **81 s/步**，全程稳定。

### 慢到不合理时：三层取证，别先改参数

耗时明显超出模型外推（实测 15 秒档首段 34 分 46 秒，公式预测 9.2 分）时，按这个顺序取证据，一轮就能定位到层：

1. **读 `Model Initializing` 耗时。** 进度条把它算进第一步的 `s/it`——把「677 s/步」当成采样步会得出完全错误的结论（那 677 秒里采样接近 0，真实采样是后两步的 478–534 s）。日志里 `0/3 [11:17<?, ?it/s, Model Initialization complete!]` 这一行才是初始化值。
   **算时间构成时：净采样 = 该趟 elapsed − init，后处理 = 总耗时 − 一采 elapsed − 二采 elapsed。** 直接把各步 `s/it` 相加会把 init 重复计入，算出**负数或虚高**的后处理（本次把 2 分钟读成 12 分钟，并据此错判「后处理是瓶颈」）。实测后处理只有 **0.21–0.46 秒/帧**（全程恒定），不是瓶颈；真正随帧数超线性涨的是二采净采样与二采初始化。
2. **量提交内存与页面文件位置。** 物理内存够不等于能装下：实测 32 GB 机器、提交 56.5 GB 只剩 0.8 GB、ComfyUI 单进程私有 24.8 GB，而页面文件就落在**模型所在的那块 NVMe** 上 → 每次重新加载 19.5 GB 都与页面文件抢同一块盘。命令见 `references/performance-model.md`。
3. **归因前先做相关性。** 把每个 prompt 当时的参数值与该次耗时对齐看趋势，再去查机制。反例（实测）：显存预留自动模式给出 10.73 / 7.53 / 4.36 GB 三档，对应初始化 17–24 s 与 569–677 s——**预留越大反而越快**，直接证伪「预留值导致慢」。没有相关性就换假设，不要在错的旋钮上改一轮再跑。
4. **拿日志时序把「一直如此」与「最近才变」分开。** 把同一指标（初始化耗时、每步耗时）在日志里的历史值按出现顺序排出来：一采初始化从 7–24 秒逐次涨到 70–81 秒，说明是对局内累积的东西（内存/缓存）在恶化，不是某个参数写错。反之如果某个值从第一天起就不对，才回去查配置。「之前怎么没这个情况」是用户一定会问的问题，没有时序对照就答不了。

**`force_unload` 只搬放大模型自己（0.6 GB），不是主干。** 源码就一行 `model.to("cpu")`，那个 `model` 是 `load_model(model_name…)` 载入的放大权重。19.5 GB 主干是被 ComfyUI 自己为放大腾地方挤走的——所以**关掉它省不了那 5～11 分钟**（实测尺寸对过：放大权重 0.6 GB）。别先把这条写成修法再跑一轮。真正压内存的是主干常驻 + 激活值，见下文两个预算。它的 tooltip 原话是「重复跑这个节点就关掉它」。模板里没有存这两个布尔时，旧版 8 槽布局会让 `enable_temporal_chunking` / `force_unload` 吃到 `'cuda'` / `'fp16'`（非空即真）——**卸载是参数错位意外打开的**，按当前 `INPUT_TYPES` 重排成 7 槽。

**显存预留别用自动模式**：`ReservedVRAMSetter` 的 auto 是 `reserved = 当前已用 + 你填的数`，把 ComfyUI 自己的占用当成「别人的」再让一遍，算出 4–11 GB；门槛 = `0.8 + 预留`，12 GB 卡永远达不到 → 每步重新装卸。改手动固定 0.6 GB（= ComfyUI 在 Windows 的默认预留）。该节点存两份参数（`widgets_values` 与 `widgets_values_named`），转换器读后者，**只改界面那份不生效**。

取证命令、阈值表与两类参数漂移的修法：`references/performance-model.md`。

3 段 @1.0 MP 实测 57 分钟（13.3 + 21.8 + 22.2），成片 294 帧 / 12.25 s / 2016×1152，相邻重复帧 0%、偏移 17/22/39 零重复对、两处接缝 1.06× 与 1.44×（均落在邻域内）。**所以高分辨率不会破坏连续性，限制只来自显存与时间。**

**别拿拉普拉斯方差判「细节有没有变多」**：同一批取帧实测 1.0 MP 为 76/148、0.5 MP 为 154/294，数值反而更低——同一内容摊在更多像素上时该指标天然偏低，据此判「更糊」是错的。公平对照必须**同提示词、同 seed、只改分辨率**跑同内容，否则构图不同（如飞天 vs 奔跑）连裁切区域都对不上，比不出任何东西。

## 长链返工：只重做中间某一段

跑完 10 段要改第 4 段，三条路代价差一个量级（逐项参数、待落地改动、风险见 `视频生成\docs\单段返工_首尾约束方案.md`）：

| 路径 | 做法 | 代价 | 接缝 |
|---|---|---|---|
| **A 首尾约束重抽（首选）** | `previous_latent = 第 3 段结果`（锁头）+ `last_frame = 原第 4 段末帧`（锁尾），只跑第 4 段 | 8–10 分 | 头基本不变、尾贴帧对齐 |
| B 全链重跑 | `--resume-from 4` | 从第 4 段跑到末段（10 段约 70 分以上） | 完全正确 |
| C 只换该段 + crossfade | 重跑第 4 段再拼 | ~10 分 | 第 4→5 段内容跳变，属修问题不属解决问题 |

**A 的硬边界：尾端只有 `last_frame`（单张 IMAGE），没有「目标 latent」入口。** `H3ContinuousContinue` 必填 `previous_latent`，可选 `handover` / `last_frame` / `reference_image`（`/object_info` 实测）。所以「拿第 5 段开头的 latent 当终点」做不到——只能抽第 5 段首帧喂 `last_frame`，而且第 5 段自己仍从旧 latent 起步，尾端运动与音频会重新对一次。另外 `last_frame` 在当前续段模板里**没接线**，要返工得先加 `LoadImage → Continue.last_frame` 和挑帧参数。

**返工前必须先归档 latent。** `tools/dual_chain.py` 每次开跑会清 `output/h3dual/A|B`；长链跑完不归档，`clipA_00003` 就没了，A 路直接不可用。开工前把该批 latent 复制到独立目录（`output/h3dual/<批次>/`），或先给脚本加 `--latent-dir`。

**「参数是 0」不等于「功能没开」——按枚举值判。** 别人的工作流里 `pin_head=0` / `pin_tail=0` 看着像没做首尾保留，实际返工走的是另一个枚举 `redo_mode`（`重画` = 保留本段头尾区间、只重抽中间；`完整重拍` = 整段重来），保留区大小由 `redo_anchor`（如 `等间隔`）决定。判据：**grep 功能名和枚举值，不要只读布尔参数**；两者在同一份文件里并存，按出现次数看作者主用哪条。

**和 BanZhang 那类实现的真实差距**：它能做到「头尾像素硬保留、只重抽中间」，我们的 `previous_latent`（软头）+ `last_frame`（软尾）是近似，达不到像素级保真。别向用户承诺「和它一样」；先用 A 路跑一段对比原段，差多少直接给他看。

## 参考文件

- **长链返工**：`视频生成\docs\单段返工_首尾约束方案.md` —— 三条路径的完整参数、`last_frame` 接线待办、latent 归档方案、与 `redo_mode=重画` 的差异与风险。
- **成功案例（可直接照抄的完整参数快照 + 验收数值 + 复现命令）**：`视频生成\docs\成功案例_双链latent续接_2段_20261028.md`。要复现或对外说明「这条路线成立」时先读它，别凭记忆重述参数。
- `references/performance-model.md` —— 耗时公式（`86.7 + 18.80·T·S²`，三点校验误差 <2%）、分辨率与帧数的代价不对称、段长经济账、1.0 MP 实测、省解码与输出缓存。估算时间/选段长/判档位前先读它。
- `references/ui-graph-surgery.md` —— 直接改别人的 UI 图：按画布坐标把多段串流图裁成单段模板、子图内部换节点 / 把内部结果暴露到顶层、`widgets_values_named` 优先级、动态子参数硬映射，以及**双链（一采链 + 二采链各自续接 latent）——已实测两段跑通，四份 latent 成对落盘**。
- `references/action-transfer-control.md` —— 动作迁移/换人换场景：`ref_videos` 与 Fun ControlNet 两条路线的判据、参考口上限（≤3 段、总计 ≤15 s、标签 `<Video k>`）、`model_patches` 权重路径与 ModelScope 列文件 API、身份脸的像素账、舞蹈提示词的拍点写法。

## 相关

入口路由见 `video-pipeline`；参考图/提示词规范见 `short-drama-video-prompts`。
