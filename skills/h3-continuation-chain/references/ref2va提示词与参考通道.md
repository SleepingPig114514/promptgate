# ref2va 提示词与参考通道

> 被问「1 采/2 采/3 采/原生二采有什么区别、各接几张参考、默认用哪个模板」时，先读同目录的 `ref2va采数与模板对照.md`；本文只管提示词写法与通道行为。
> 报「越跑越慢 / 最后几步特别慢」时读同目录 `性能诊断_权重搬运.md`（判据：利用率 100% 但功耗远低于额定 ⇒ 在等权重搬运）。

## 一、官方依据在哪

| 文件 | 内容 |
|---|---|
| `custom_nodes\ComfyUI-H3-Continuous\docs\how-it-works.md` | 锚 vs ref_videos 的取舍、handoff 帧数、锚片段无标签、漂移实测 |
| `custom_nodes\ComfyUI-H3-Continuous\prompts\` | 27 条真实渲染用的完整提示词（六段格式，逐字保存） |
| MiniMax 官方 `docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md` | **Ref2VA（全参考）六段改写格式** |
| MiniMax 官方 `docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md` | 只覆盖 T2VA / I2VA / FL2VA / L2VA，**没有视频参考** |

**别把 how-it-works 的结论套错任务**：它讲的 "ref_videos does not work well" 是指**把上一段接下去（continuation）**，不是"拿别人的视频当动作参考（motion transfer）"。两件事的提示词写法不同，引用前先看它上下文在讨论哪种任务。

## 二、Ref2VA 六段格式（官方）

```
subject_definitions:     每份参考是什么、对应哪个 <Subject N> / <Picture N>
summary:                 一行：任务类型、目标视频、主要参考关系
retention_analysis:      每份参考保留到什么程度（逐项列出）
detailed_description:    按播放顺序写画面、动作、镜头、声音、对白
overall_soundscape:      环境音与物理音
non_diegetic_music:      只有观众能听到的配乐，无则 N/A
```

`retention_analysis` 的档位用 `fully_preserved` / `partially_preserved` / `fully_copy` / `partially_copy` / `reference` / `weak_reference`，写法是 `<Subject N>: <档位> - 具体保留什么`。

工作区自己那套三段（`subject_definitions` / `retention_analysis` / `summary`）是**经验总结**，只对图片参考有实测支撑（删掉 `retention_analysis` → 背景退回模型默认）；对**视频参考的动作跟随没有验证过**。别把它当成模型硬要求去推结论。

### 标签归属铁律（动作参考最常写错的一处）

**动作属于 `<Subject N>`，不属于 `<Video N>`。** 官方 2.3 节：`<Video N>` 只表示**整片级关系**（剪辑源、延续起点、镜头运动 / 节奏 / 时间结构）；「人、物、景、**动作**、效果」从参考视频取用时仍归 `<Subject N>`，`<Video N>` 不代替 subject 标签。

官方正例：

```
<Subject 1> is the woman whose appearance comes from <Picture 1> and whose walking motion comes from <Video 1>.
```

写成 `<Video 1> is the source footage: the dance performance, its choreography...` 就是把动作挂错标签——模型只当它是结构参考，不逐帧复刻。症状很有辨识度：接缝、身份、背景全对，**段内动作自由发挥**。

`<Picture N>` 单列的条件：图本身充当某镜的首帧 / 关键帧 / 末帧 / 构图锚时才单列；只用来定义角色、场景、服装、风格时，写进对应 `<Subject N>` 的定义（`whose appearance comes from <Picture 1>`），不另起一行。

`summary` 以任务类型方括号前缀开头：`[reference generation]`（参考只提供生成指导，不当具体帧、不当被剪辑 / 延续的源片）/ `[keyframe completion]` / `[video editing]` / `[video continuation]` / `[audio reuse]` / `[audio reference]`，多项用 ` + ` 连接。

## 三、通道行为（决定能不能精确跟动作）

`ref_videos` 是**参考条件**不是像素拷贝：

> the model is trained to continue from it, but it reconstructs a plausible continuation rather than copying pixels. The framing and the light carry over; the head pose pops.

实测表现：参考片动作变化明显（抬手、转身、换姿）→ 跟随得住；参考片是持续不变的姿态 → 模型自己加动作，看起来「乱跳」「换镜头」。

**但「动作自由发挥」不等于没救。** 同一套接线、同一参考、同一 seed，只把动作从 `<Video 1>` 挪进 `<Subject 1>` 的属性，段内动作立刻从「放下→平展→垂下」变回全程跟随。**提示词标签归属是可控变量，而且是排查动作问题时最便宜的一步（见 §六第一步）。**

通道本身的限制表现为「渐变」而非「跳变」：参考动作幅度大时跟得住，持续静态姿态时更容易自行发挥。把标签修对之后仍明显发散，才考虑换 keyframe 锚 + latent 直切（`H3ContinuousStitchSavedChainV14`）。

### 三之一、场景被「重绘」不是接错线：ref 图是外观条件，不是背景底板

用户报「给了场景图，结果场景被重新画了」时，先分清两件事：图没喂进去（接线/文件名错）与图喂进去了但模型不看它（通道语义 + 压缩比）。四步排查，成本从低到高：

| # | 查什么 | 命令 / 判据 |
|---|---|---|
| 1 | 文件是否真那张 | 对 `ComfyUI/input/` 下的图算 sha256 与尺寸，与源图比（画布导出的名字是哈希，图可能已被同名覆盖） |
| 2 | `ref_image_size` 是哪个值 | `match`＝各参考缩到与生成画面相同像素面积（**只缩不放**）；`max`＝参考管线 2048 短边为上限（identity 更准，但每步都带参考 token，可慢数倍） |
| 3 | 压缩比多少 | 参考像素 ÷ 生成像素。生成 2 MP 时 8.35 MP 的场景图被压到 2 MP（−75% 像素），砖缝/杯架/木纹基本糊掉 |
| 4 | 提示词白描密度 | 场景元素逐条列了十几项＝把重画剧本交给模型，文字压过缩小的图 |

**机制**：ref2va 的图走的是外观/身份条件，模型仍从零画整帧，「像不像」能约，「必须是这张」约不了。所以场景必然被重绘，差别只在于重绘得像不像。

修法按代价排：①`ref_image_size` 改 `max`（提保真，代价是 ref token 涨、每步更慢）；②减参考张数（7 视图拼版换 1 张单视图，省下的额度给场景图）；③提生成分辨率（落差变小，但同时更慢）；④删场景白描清单。**先单变量对照（短时长如 39 帧）再动正式参数。**

同类现象：拼版缩到 2 MP 后每格只剩几百像素，人物细节也会被「补」——所以「人物也不像了」与「场景也被重绘了」往往是同一个原因，不要分开归因。

### 服装结构决定「哪些动作有载体」

换服装等于换可动元素清单。源片是比基尼 / 短打时，腿是可见的运动主力（跨步、开合）；换成及地长袍后，**腿在画面里不存在**，动作能量只能往上半身挤，宽袖再把手臂幅度削一层——

典型症状是「动作变软」但幅度不小：该向外展开的变成在身前收拢，该左右分张的变成双手交叠。提示词很难救这类偏差，因为模型没有可动元素去承载那个动作。属性只能换素材，不能靠文字补。

判据：**同一段源片换短装跑一遍**，看腿是否跟着跨开。用长袍素材问「腿有没有跨开」，在画面上永远得不到答案——该建对照就建对照，不要对着遮住的部位推结论。

另一类同源问题：**左右手镜像错**。源片右臂横举可能生成为左臂。要锁得写死 `its right arm` / `its left hand`，不能只写 `arm` / `hand`。

把「动作变软」归因前先分两层：动作方向 / 幅度错 → 服装结构与标签归属；动作变得圆润 / 尖峰被挫平 → 二采低 sigma 的平滑。两者常常同时发生，但修法相反（前者换素材或改标签，后者调二采）。

## 四、锚片段没有标签

`AddGuide` 的 image（上一段末若干帧）**不进 tokenizer，没有 `<Video>` / `<Audio>` 编号**。提示词里写 `<Video 1>` 指向它 = unresolved reference，片段会崩。

正确写法是散文：

> The target video opens on an exact replay of the closing 1.6 seconds of the preceding segment of the same unbroken take and carries straight on from it…

`<Video N>` 只对应 `ref_videos.ref_video_N`（2–15 s，最多 3 个）。

**加载参考视频用 `VHS_LoadVideoPath`，不用 `VHS_LoadVideo`。** 前者 `video` 是 STRING（吃绝对路径，可直接指工程目录或 `output` 里的文件），后者是下拉列表（只扫 `ComfyUI\input\`）。两者输出口完全一致（`IMAGE / frame_count / AUDIO / VHS_VIDEOINFO`），替换时只改 `class_type` 与 `video`。用 Path 版可以免掉「把切片和上段成片复制进 input」这一步——`604` 读上一段成片时尤其明显，成片在 `output` 里，下拉版根本看不到。

**参考视频切片必须留音轨（`-c:a copy`），不要 `-an`。** 两个独立机制都要它：

1. `VHS_LoadVideoPath` 会尝试从参考视频提取音频，**无音轨的切片每次执行都抛** `CalledProcessError … -f f32le -`。有兜底不会中断出片，但日志里会留真 Traceback——正好掩盖后来的真错误，也让任何「日志里不许有 Traceback」的门 2 断言永远判不过。排查时容易把这条旧账当成当前故障。
2. 成片要「用原片音轨」时，24 fps 转换版若被 `-an` 削掉就无从取用，拼接阶段才暴露（`Stream map '' matches no streams`）。

转码（→24 fps）与切片两处都要留，只在一处留等于没留。**中文绝对路径还会额外炸一层**：ffprobe/ffmpeg 收到含中文的绝对路径报 `Illegal byte sequence`，反斜杠绝对路径报 `No such file`。凡把路径交给 ffprobe/ffmpeg，先在脚本里 `os.path.relpath(abspath(p), getcwd())` 转相对；不在 cwd 之下转不了时提前打印警告，不要让它在子进程里变成一句看不懂的编码错误。

**UI 目录的工作流文件名不带 `.json`**（`user\default\workflows\ref2va_续段_验证`，无扩展名）。按 `.json` 去同步会判断文件不存在而静默跳过，`check_templates.py` 随后报 md5 不一致。

## 五、两条时间约束

- **续段前 1.6 s（39 帧）是固定重放**，不能有新动作。把某个节拍写在「第 1 秒」会落在已钉住的帧里，永远不会发生。
- **锚长按段长配**，官方给的比例是段的 ~20%：8 s 段用 39 帧，4 s 段用 **22 帧（0.917 s）**。短段沿用 39 帧会占掉三成，接缝明显退化。

## 六、排查顺序（动作不对时）

**按「成本从低到高」排，不按「嫌疑从大到小」排。**

1. **先看提示词标签归属**（30 秒，读模板 `263` 文本即可）：动作写在 `<Subject N>` 的属性里，还是挂在 `<Video N>` 上？挂错就是主因，不必再往下查。
2. **验锚**：段 N 前 22 帧是否等于段 N−1 末 22 帧（抽帧比对，两图应几乎相同）。
3. **验锚的取值**：段 N−1 末帧姿态 vs 源片对应帧姿态，是否一致。
4. **验参考输入**：切片/原视频 + skip + cap 是否取到正确窗口（抽帧算平均像素差，重编码损失约 1–3）。
5. **看接缝**：段首帧 vs 上段末帧像素差应远小于「生成帧 vs 源片帧」（换人换景时后者天然 50 左右，不能用来判断动作）。

第 2–5 项全对、标签也对，只有段内动作发散，才算通道限制。**不要反过来**：先花几小时验锚、验参考、换加载方式，最后才想起看提示词——这几步在本机都验过是对的，动作问题却出在第 1 步。

## 七、接缝颜色：ToneCompensate 该调哪个旋钮

接缝两侧**不是同一帧**：拼接保留段 N 的全部 L 帧，段 N+1 从第 22 帧起接，所以接缝是「段 N 第 L−1 帧 → 段 N+1 第 22 帧」。后者是新生成内容，颜色天然有差。

**22 帧锚锁的是输入，不是输出。** 实测段 N+1 第 21 帧 vs 段 N 第 L−1 帧：ΔL 0.06（亮度几乎完全一致）、**ΔS 1.43**（饱和度系统性偏高）。原因是锚走「像素往返」——段 N 的解码帧写成 mp4 → 读回 → `AddGuide` VAE 编码成 latent → 生成 → 再解码，一次锚定要过三次 VAE。亮度是低频信息扛得住，饱和度是色彩细节被抹掉。官方 `docs/how-it-works.md` 原话：`AddGuide` 是 `VAE-encoding pixels`，作者实测锚定保真 **18.7 dB（pixel 往返）vs 20.2 dB（latent 直切）**，漂移少 33%。

所以接缝掉色有两个层次：**调 `ToneCompensate.mode` 是事后把颜色拉回来（治标）；根治是不走像素往返**——直接从上一段 latent 切出那 22 帧（`handoff_mode=latent`，或 `ComfyUI-H3-Motion-Context` 的 latent 切片，或改走 Hybrid 的 `StitchSavedChainV14`）。用户问「锚定的帧明明一样为什么还会跳」时，答案就在这里：一样的是喂进去的像素，不一样的是解码出来的色彩。

量化方法（比目测可靠，静止画面里 ΔS≈1.6 就肉眼可见，因为周围帧差只有 0.3）：

```python
hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
L.append(frame.mean()); S.append(hsv[:, :, 1].mean()); V.append(hsv[:, :, 2].mean())
# 判据：接缝处 |ΔS| 与 |ΔL| 对比全片中位；再看前后帧是否静止（静止则同样幅度更显眼）
```

### 七之一、累积漂移：不是「越接越烂」，是「首段是异类」

单接缝 ΔS 只是局部。要判整片有没有漂，把**每段整段**的平均 L / S 拉出趋势看（本机 5 段实测，源片同窗口 L=124.95 / S=106.01）：

| 段 | 亮度 L | 饱和 S | 相对首段 |
|---|---:|---:|---|
| 段1 | 147.45 | 52.66 | 基准 |
| 段2 | 133.26 | 65.80 | ΔL −14.2 / ΔS +13.1 |
| 段3 | 123.31 | 75.40 | ΔL −24.1 / ΔS +22.7 |
| 段4 | 118.49 | 79.16 | ΔL −29.0 / ΔS +26.5 |
| 段5 | 121.75 | 73.77 | ΔL −25.7 / ΔS +21.1 |

三个判读，和「越接越烂」的直觉相反：

1. **方向是向源片收敛。** 源片 L=124.95，段 3 之后基本贴在 ±7 以内。真正偏离的是**首段**（+22.5）：首段没有前段可继承，呈出的是模型自己的风格，最亮最淡。
2. **视觉上最显眼的跳变在段1→段2**，因为那是从「自由风格」切进「被参考拉着走」，一次跳 ΔL −14 / ΔS +13，后面的段间反而平缓。
3. **速率约每段 −10 L / +8 S**，但不单调——换提示词后段 5 回升 3 个点，说明提示词能影响色彩。

**所以别把「段间对不上」一律归因于累积漂移。** 先量首段与源片的距离：首段偏得多，问题是首段本身没受同一约束。要么接受那 3 秒差异，要么拼接时统一**向源片**归一——不要向段 1 归一，段 1 自己就偏。

**帧锚在结构上注定传递误差**：每段锚取自上一段成片，段 N 的偏差成为段 N+1 的起点。这不是调 `mode` 能消掉的——`ToneCompensate` 只压接缝，不改「锚的是谁」。

### 七之二、避开 VAE 往返的两条路（不止 latent 一条）

`AddGuide` 只吃像素，所以锚必然过 VAE。但「像素从哪来」有三种，成本差很多：

| 路线 | 做法 | VAE 往返 |
|---|---|---|
| 落盘往返（本机现用） | 段 N 解码 → 写 mp4 → 段 N+1 读回 → VAE 编码 | **每段 1 次，有损** |
| **内存传帧** | 段 N 解码 → `GetImageRangeFromBatch` 直接接段 N+1 的 `AddGuide.image` | **0 次** |
| latent 直切 | 段 N 的 latent 切尾帧直接钉下一段 | 0 次（`handoff_mode=latent`） |

内存传帧是**原版 `workflows\外部原版\无限长视频流.json` 的做法**，值得抄：

```
段N-1 → VAEDecode → GetImageRangeFromBatch(-22, 22)   ← 取末 22 帧
                              ├→ 段N 的 AddGuide.image
                              └→ 段N 的 ToneCompensate.source
```

原版是 `(-1, 1)`（单帧锚 + `ToneCompensate overlap=1`）、五段串一条工作流、`ref_videos` 全空（纯图文参考）。抄它的**帧传递方式**，不抄它的单帧锚——动作迁移要 22 帧。

代价：帧在内存传 = 必须把 N 段串进**一条工作流**，于是丢掉现方案的两个优点——任意段数（脚本参数）和单段失败可断点续跑（`--resume`）。收益是一次执行只付一次 34–40 s 模型初始化，7 段省约 3.4 分钟。

`MiniMaxH3ToneCompensate` 只有三个有效旋钮：

| 参数 | 实际作用 | 调它的后果 |
|---|---|---|
| `mode` | `frame_shift`＝逐帧平移（把每帧的光对齐上一段）；`gain_bias` / `lut`＝匹配**整体色调**；`anchor` 在本节点等同 `frame_shift`；`off` 关闭 | 只压亮度、不动色调时 `frame_shift` 不够；差在饱和度上要换 `gain_bias` 或 `lut` |
| `overlap` | 两段在接缝共享的帧数，22 与链路默认一致 | 改它等于改锚长，**不是颜色强度**；22 已是配好的值 |
| `lut_bins` | **只对 `lut` 模式有效**，LUT 精度 16–512 | 在 `frame_shift` 模式下完全不起作用，调它无效 |

结论：「加强补偿」的正解是**换 `mode` 到 `lut` / `gain_bias`**，不是调 `lut_bins` 或 `overlap`。代价是该节点只在续段生效，改模式要重跑段 2 起全部，首段不受影响——所以决定前先确认整片是否还要重跑。

## 八、写提示词的取舍（用户要求）

> 可直接复制使用的成品（角色+动作双锁，已实测）在 `templates/ref2va提示词_六段_双锁.md`，附「删哪段会坏什么」对照表。

**以参考为准，不以提示词为准。** 身份、服饰、背景、动作都已经在参考里，提示词不要复述细节——写外貌会和图打架，写逐秒动作会和视频打架，模型在冲突时选保守答案，两边都不听。

提示词只做三件事：声明每份参考是什么、声明保留到什么程度、说明冲突时以谁为准。

**一套模板全段通用**：多段续接时不为每段单独写提示词——`<Video 1>` 接的切片由脚本换，文字部分保持同一份。逐段定制既抬高成本，也把「段间风格 / 动作漂移」变成无法归因的变量。只有确认「这份参考本身信号弱、需要文字兜底」时才动文字，并在文档里标成兜底而非默认。

**强命令句 > 描述句**：同一个意思，命令式对模型的约束更强。可复用的两条：`Altering the motion is forbidden`（禁止改动动作）、`Reproduce 100%… adding, removing, advancing or delaying any limb movement is forbidden`（禁止新增/删减/提前/延迟）。另加**排除性描述**（「图仅作外观参考，不当作首帧」「只继承光向与运镜，不继承视频里的场景与人物」），避免模型把参考里不需要的部分一起搬过来。

**排他词只能修饰属性，不能修饰参考。** `sole` / `only` / `primary` 一旦落在参考本身上（把 `<Video 1>` 写成「唯一主参考 / sole primary reference」），其他参考会被整体压掉——实测角色图彻底失效，源片里的人被整套搬过来，而且补三处排除条款也救不回。要强调动作，写「动作只跟 `<Video 1>`」，不要写「`<Video 1>` 是唯一参考」：限定词放在属性上，优先级冲突才不会倒向来源文件。

**排除性描述必须点名「人」，只写「场景」不够。** 只声明「不继承 `<Video 1>` 里的场景」，模型会把参考视频里的**人物**一起搬进来。症状极有辨识度：段首 1–3 帧还是自己的角色，之后整套换成源片角色——`<Video 1>` 被写成「唯一主参考」时尤其容易。

**但散落的排除条款补不回来**——实测把下面三处全写上，角色仍然在第 24 帧左右被换掉：

| 位置 | 写法 |
|---|---|
| `<Subject N>` | the performer visible in `<Video N>` is never used for appearance — `<Subject N>` is the only person in the target video |
| `<Video N>` | its performer's face, hair, skin, costume and build must not be carried over — only the movement transfers to `<Subject N>` |
| 强制约束 | the person appearing in `<Video N>` must never replace `<Subject N>`; identity comes only from `<Picture N>` |

结论：**能守住角色的只有六段格式里 `retention_analysis` 那段保留清单**，散在定义里的排除句（哪怕三处）没有同等效力。想把提示词砍成精简结构时，别指望用排除条款换掉 `retention_analysis`。

**两版实测（同接线、同参考、同 seed，只换提示词）：**

| 版本 | 动作跟随 | 角色保持 |
|---|---|---|
| 官方六段（`retention_analysis` 逐条声明身份来源） | ✅ | ✅ |
| 精简结构 + 强命令句（动作挂 `<Video 1>`，无 `retention_analysis`） | ✅ | ❌ 段首 3 帧后变源片角色 |

结论：**强命令句负责「动作跟住」，`retention_analysis` 里逐条声明身份来源负责「人物不被换掉」**，两者管不同维度，不能互相替代。精简结构无法顶替 `retention_analysis`——要同时保住动作和角色，用官方六段，把「不继承源片人物」写进 `retention_analysis` 的 `<Subject 1>` 那一行，而不是散落成排除句。

### 八之一、指向 vs 写死：景别、构图、可见性该指向 `<Video 1>`

六段格式里 `<Subject N>` / `<Picture N>` / `<Video N>` 是**素材指向标签**，不是修辞。凡是「由参考视频决定」的量——景别、构图、机位、可见范围、动作节奏——写**指向**，不要写死具体值：

```
Shot size, framing, camera distance and camera movement match <Video 1> exactly;
nothing about the framing is invented or changed.
```

写死（`Fixed frontal mid-shot, cropped above the ankles` / `the head occupies roughly one sixth of the frame height` / `the bottom edge cuts at mid-calf`）的代价是双重的：换一条片子必须重写，而且和同段落里「镜头跟 `<Video 1>`」那句总声明打架——两条指令冲突时模型选保守答案。

**但写死不等于错，它是有用的兜底。** `The feet are never visible in any frame` 是实测有效的一条：参考图是全身三视图、源片只取到中景时，模型会照参考图的全身先验拉远露脚。判据是「拿掉这条、换任何素材还成立吗」——不成立就是兜底条款，可以留，但标成兜底，别混进格式骨架当通用规则。

**第二判据：模型能自己从参考里看出来的，连指向都不必写。** 与「兜底条款」是两个方向——前者问「删了会不会坏」，这条问「不说模型知不知道」。写多了不是中性，而是引入先验冲突：

| 内容 | 能自己推吗 | 处置 |
|---|---|---|
| **身份名词**（`a dancer` / `a young woman`） | 能。动作来自 `<Video 1>`、外观来自 `<Picture 1>`，两者一合就知道是什么角色。实测删掉后人物照样对 | **省**。写它还会导入职业先验（舞蹈服、练功房、道具），与参考图的汉服打架 |
| 地点类型（`lakeside`） | 半能 | 留——它是 `<Subject 2> is the … environment in <Picture 2>` 句式骨架的一部分，不算额外信息 |
| 姿态排除（`standing pose … never carried into`） | 三视图站姿 vs 源片舞姿，一般不混 | 可省，但省了要单独验一轮 |
| 底色隔离（`background of <Picture 1> is never reproduced`） | 白底经 `match` 缩放不占画面 | 可省，同上 |
| 文字 / 水印隔离 | **不能省**——源片带播放器 UI 时是真需求 | 留 |

**同一件事说了两遍就是纯负担**：`retention_analysis` 里的 `Shot size, framing and camera distance match <Video 1> exactly` 与 `detailed_description` 里的五维版本重复，且维度更少（3 个 vs 5 个），删掉前者、留后者。判据：保留覆盖维度最全的那一处，不要两处各留一半。

**改这些之前先确认手上没有未验收的改动**。精简 3 句省不下多少（151 词 → 120 词），但每删一句都要重验一轮；优先跑一版原样基线，再决定删哪句。

**别把「专用」当成跑不通的原因。** 13 段全成功的那一版提示词是全专用的（白发金瞳、月夜湖面、固定中景、脚不可见）。专用不影响跑通；通用化是「下一部片子少改几个字」的优化，不是「当前出不了结果」的修复。用户质疑通用性时先摆这个事实，再谈要不要拆模板与实例两层。

**外部工作流的格式可以学，写法不要照抄。** 拿别人的提示词对照时只取格式要素（触发词、段落顺序、档位词），改段落归属和标签会同时动多个变量，出问题分不清是 LoRA 还是格式。

### 八之二、段落归属：位置错了写法再好也没用

改格式前先按段落打印标签分布，比通读全文快且不漏：

```python
SECS = ["motion_transfer:","subject_definitions:","summary:","retention_analysis:",
        "detailed_description:","overall_soundscape:","non_diegetic_music:"]
# 逐段切分后统计 <Subject 1> / <Picture 1> / <Video 1> 各出现几次
```

三条位置判据：

| 内容 | 应在 |
|---|---|
| `<Video N>` 给什么 / 不给什么（动作归它，外观与背景不归它） | `retention_analysis`，档位 `attribute_transfer` |
| `<Video N>` 只出现在 `subject_definitions` | **位置错**——那是角色介绍段，模型不把它当保留声明 |
| 「编舞 / 手位 / 机位逐帧保留」 | 归 `<Video N>` 条目，不要塞进 `<Subject 1>` 的 `fully_preserved` |

`retention_analysis` 缺 `<Video N>` 条目时，「只取动作」这件事**没有被正式声明**；散在 `subject_definitions` 里的否定句（`never inherited`）没有同等效力。

`<Picture N>` 与 `<Subject N>` 的编号按**接入顺序**定：`images.image_0` 是 `<Picture 1>`、`image_1` 是 `<Picture 2>`。写提示词前先查这张表，人物图与场景图接反是最容易犯又最难发现的一种错：

```python
for k, v in api["801"]["inputs"].items():
    if k.startswith("images") and isinstance(v, list):
        print(k, api[v[0]]["inputs"].get("image"))
```

### 八之三、airlock 插入锚点必须是完整句

续段 airlock 靠字符串替换插进 `detailed_description`。锚点若以逗号结尾：

```
锚点: "detailed_description:\n[Shot 1] Fixed frontal mid-shot,"          ← 错
结果: mid-shot, The target video opens ... opening. cropped above the ankles.   ← 残句
```

后半句被甩成残句，而这个错误**不报错**，会一路带着跑很多轮。锚点用完整句（含句号），并加断言让它在失效时立刻炸出来：

```python
anchor = "Fixed frontal mid-shot, cropped above the ankles."
if anchor not in base:
    raise SystemExit(f"续段 airlock 锚点不存在，检查 {name} 的 detailed_description")
```

改完提示词后跑一次首段/续段双取，确认插入点前后读得通，别只看长度变了。

**锚点写在提交脚本里，不在提示词里——改写提示词会让它静默失效。** 机位句从写死改成指向（`follow <Video 1> exactly`）之后，原来的 `Fixed frontal mid-shot, cropped above the ankles.` 整句消失，脚本在续段提交时直接 `SystemExit`，而首段照跑，问题只在续段暴露。改提示词与改脚本锚点必须同批做，锚点取新版本里仍然唯一的完整句（例如 `is placed in frame as in <Video 1>.`），改完打印首段/续段各一次插入点上下文确认读得通。

**回退锚点要限定段内搜索，且取整段不取单句。** 原锚点消失后改用正则回退，有两个静默出错的坑：

1. **`[Shot 1]` 在 `retention_analysis` 里也出现**（`<Subject 1> (appears in [Shot 1])`）。全局 `re.search(r"\[Shot 1\]…")` 会命中那一处，airlock 被插进保留声明里——提示词照样能提交，语义全错。
2. **只匹配一句会把构图描述拆开。** `[Shot 1] Fixed frontal mid-shot, cropped above the ankles.` 与紧跟的 `The feet are never visible in any frame…` 是一段整体，airlock 插在两句之间读不通。

正确做法：先切出 `detailed_description:` 之后的部分再搜，正则取前两句（构图描述整段）：

```python
mark = "detailed_description:"
pos = base.find(mark)
head, dd = base[:pos], base[pos:]
m = re.search(r"\[Shot 1\][^.]*\.[^.]*\.", dd) or re.search(r"\[Shot 1\][^.]*\.", dd)
anchor = m.group(0)
return head + dd.replace(anchor, anchor + airlock, 1)
```

验证三条：airlock 在 `detailed_description` 段内、前一句以句号收尾、`retention_analysis` 段里搜不到 airlock 文本。

### 八之四、外观维度分三档：硬核 / 建议 / 条件项

拿三份提示词对照（外部模板的要求清单、外部实例、本机实测通过版），外观描述分三档：

| 档 | 维度 | 依据 |
|---|---|---|
| **硬核**（不写就丢） | 眼睛颜色、发型/发色/发长、衣物逐件、鞋 | 三份全部写了 |
| **建议补** | 渲染风格、性别/物种、体型比例、配饰 | 两份外部工作流都写，本机版本四项目前全缺 |
| **条件项** | 年龄感、肤色、非人特征（耳/角/尾）、纹身/疤痕/妆容 | 模板要求，但三份实例一次都没填过 |

**纯指向不能替代这些内容。** 「外观同 `<Picture 1>`」三份都没采用；本机实测弱指向（`whose appearance comes from <Picture 1>` 而无任何具体词）时角色被源片整体覆盖，`white` / `dress` / `hanfu` / `golden` 在提示词里出现 0 次。渲染风格缺失还有独立症状：2D 参考图生成出写实画面。

**占位符的作用是教怎么写，不是替代内容。** 模板里【】要列**维度清单**（该描述哪些项），不是空壳（只写「【外观】」）。这一条决定模板有没有用。

### 八之五、背景来源与动作时序：两块可以通用化的地方

**背景来源用四级判定**（外部模板的做法，可直接套）：①用户指定 → ②纯场景图 → ③角色图中的真实场景 → ④兜底用源片场景。写进模板比每次现场想省事，也让「背景从哪来」有唯一答案。本机 ref2va 是固定接 `<Picture 2>`，换接法时按这个顺序判。

**动作：标签归属已经对了，缺的是时序。** 本机版本只写 `beat for beat` / `performs exactly the movement`，靠的是标签指向；外部模板会额外写播放顺序（先 → 接着 → 最后）。

| 写法 | 效果 | 代价 |
|---|---|---|
| 只写「完全复刻」（本机现用） | 动作跟得住，不描述顺序 | 零成本 |
| 额外写时序（先/接着/最后） | 模型拿到可执行顺序而不只是愿望 | **必须先读源片**，每片不同，无法模板化 |

所以动作这块能通用化的只有「归属句式 + 约束强度」（`Reproduce 100%…`），时序永远得按片写。

### 八之六、四项完整性审计：人物 / 场景 / 动作 / 机位

提示词不是「六段都写了」就算完整。按**语义四项**逐项问「这一项的规则是什么」——只能抄出一句具体写法、说不出规则，就是缺口，换片就得现场编。

| 项 | 规则覆盖什么 | 检查点 |
|---|---|---|
| 人物 | 外观维度清单（§八之四）+ 指向句式 + `fully_preserved` + 排除源片演员 | 硬核四项（眼睛 / 发型 / 衣物 / 鞋）是否都在 |
| 场景 | 四级来源判定（§八之五）+ `fully_preserved` + 纯色背景不算场景 | 场景走 **`<Subject N>`**（`<Subject 2> is the … environment in <Picture 2>`），**不是** `<Picture N>` 独立条目；通道词是 `fully_preserved`。**没有 `environment_transfer` 这个词**，见 §九 |
| 动作 | 挂 `<Subject N>` + 100% 复刻 + 禁止增删提前延迟 | 归属与约束强度 |
| **机位** | **目前没有独立规则（空档）** | 见下 |

**机位的空档是真实的，两处「貌似覆盖」都不算规则：**

1. 人物段尾的 `framing, camera and pose come from <Video 1> alone` —— 本意是**剥夺 `<Picture 1>` 的构图话语权**，不是机位填写规则；
2. `detailed_description` 起手那句 `Fixed frontal mid-shot, cropped above the ankles` —— 一次性取值，换片必重写，且与第 1 句「机位跟 `<Video 1>`」**直接冲突**，两条指令打架时模型选保守答案。

机位规则至少要回答四问，缺一条就只能现场编：

| 问 | 现状 |
|---|---|
| 景别从哪来（指向还是写死） | 半有，且两句话互相矛盾 |
| 机位高度（平视 / 俯 / 仰）怎么写 | 无 |
| 镜头运动（固定 / 推拉 / 手持）怎么写 | 无 |
| 构图量化（人物占画面比例）写不写、写多少 | 部分有：**身体内部比例**（头身比）见 §八之七；画幅占比仍跟 `<Video N>` |

**动作还缺一类：表情与视线。** 现有覆盖是 `choreography / hand positions / body orientation / timing`，不含 `head turns / gaze / expressions / mouth movement`。外部模板的 STEP 5 明确要求写这几项；不写就交给模型自由发挥。无对白、无道具接触的素材不会暴露这个缺口，换有情绪推进的片子就缺。

**审计方法**：四项各写一行「这一项的规则是什么」。写得出规则、且与同段其他句子不冲突，才算覆盖。

### 八之七、人物比例：锁「内部比例」不锁「画幅占比」

镜头晃动/推拉大的源片，后半段常出现头身比失调（人越晃越变形）。骨架里的 `build` 只管「这人是什么体型」，
管不到「画出来时比例不走样」——两个层，缺一句就是缺口（呼应 §八之六「构图量化」那一行）。

**用词必须把两件事拆开，否则会误伤镜头运动：**

| 概念 | 英文 | 该不该锁 | 例子 |
|---|---|---|---|
| 身体内部比例 | `head-to-body proportion` / `limb lengths` | **锁** | 头变大、腿变短、手臂拉长 |
| 画幅占比 / 大小 | `size in frame` / `scale` | **不锁** | 推镜、变焦、广角近大远小 |

写成 `proportion in frame` 会把推镜一起封掉——那是构图项，本来该跟 `<Video N>`。

**位置跟「触发源」走，不跟被约束的对象走。** 这句防的是「镜头运动引起的变形」，触发源是镜头，
所以挂在 `<Video N> (motion, timing and camera)` 那条 `frame for frame` 声明之后，形成「镜头照抄 →
但人形不随镜头走」的对照。放进 `<Subject N>` 的外观段是错位：那段讲的是「这人是谁」。

**措辞用陈述式 `keeps`，不要 `must not`。** 扩散模型对正向状态描述响应好于否定禁止；`must not deform`
还会与同段的 `Reproduce 100%` 对撞——模型为保比例去改动作，动作就丢了。`however the camera moves` 这类
附带条件词优先换成 `no matter how`：`however` 在中文读者脑里先被解成「然而」而不是「无论」。

**例外条款（原片刻意夸张时）必须锚在可对照项上，且按「可能发生多次」写：**

| 写法 | 控制力 |
|---|---|
| `unless <Video N> stretches the figure for effect` | 接近零。`for effect` 要模型自判，任何走样都能套进来 |
| `except where <Video N> itself shows a changed proportion in the matching pose; there the change is copied from <Video N> …` | 中上，但**只接一处**：`the change` 与 `the matching pose` 都是单数，源片有多处夸张时后半句接不住 |
| `except where <Video N> itself shows a changed proportion at the same moment; such changes are copied from <Video N> and the rest of the appearance stays unchanged` | **推荐**。`at the same moment` 按帧对应，有几处就管几处；`such changes` 复数指代整类；结尾不复述外观来源 |

**结尾不要重复引 `<Picture N>`。** 外观来源在 `retention_analysis` 的 `<Subject N>` 行已经写死（`identity, face, hair, skin, costume and build come from <Picture N>`），比例句末尾再说「其他部位照 `<Picture N>`」等于把已覆盖的规则又引一遍：句子更长、同一张图的注意力被拉两次、实际约束力不增加。写 `the rest of the appearance stays unchanged`，靠那一行接住即可。

**兜底句不新开段落、不加 `must not`、不写成一节。** 夹在既有句群里当陈述句（`The performer keeps …`），位置紧跟它要对照的那句（`camera movement are reproduced frame for frame.` 之后）。单独成段会把权重抬高，从兜底变成强调。

**加了 `except` 就要承认兜底变软**：模型知道有例外，模糊情形更倾向判成例外。真人复刻（无刻意夸张）
不必带；动画/夸张源片才带。这是「一份通用骨架」为通用性付的代价，**别在同一句上反复加码**——
那句压不住时该动的是输入侧（缩短段长、稳化源片），继续写更硬的约束会与 100% 复刻对撞。

**验证靠帧，不靠读句**：取同一动作阶段的前后两帧，量「头高 ÷ 全身高」的像素比，
差 ≤5% 算压住，>10% 说明这句不管用。

### 八之八、外部风格块：只提炼 1–2 句进风格位，其余分流

用户/外部常给一整段多行画风描述（`【风格】【节奏】【物理感】【摄影处理】【镜头与大背景】【一致性】【禁止】`）。**整段粘到提示词末尾是错的**：风格句的合法位置是 `[Shot 1]` **之前**的 1–2 句、且必须指向参考图；粘在末尾既不在位，又会与正文机位句正面冲突（实测：末尾「摄影机跟随动作运动」+ 正文 `camera locked off`，模型两头都不听，成品既没跟随也没锁死）。

| 块里的条目 | 去处 |
|---|---|
| 画法 / 材质 / 物理感 / 合成质感 | 提炼成 **1 句**风格句：`The target video keeps the rendering style of <Picture N>: …`，放 `[Shot 1]` 之前 |
| 光照与色调 | 同段第 2 句 `Lighting … follows <Picture N>`。**只有没有场景图时才写具体色温 / 明暗 / 光源**——有图还写就是用文字压图 |
| 机位 / 运镜 / 景别 | 归 `detailed_description` 的 6 维度（composition、camera movement），**风格句里不得重复**；与正文冲突时以正文为准 |
| 帧数配额、一拍几、作画张数 | **分路线**：**2D 动画路线必须写**，固定成风格句第 2 句开头（见 §八之九）；真人 / 实拍 / 3D 渲染路线仍属制作规格 → 不写进提示词，要控节奏就用动作描述本身写 |
| 【禁止】类（字幕 / 文字 / 水印 / 居中放大） | 并进 `retention_analysis` 对应条目；末尾另起「不要…」段无效 |

判据：成品里风格句只有 1–2 句、在 `[Shot 1]` 之前、指向 `<Picture N>`；同一件事（运镜）全篇只出现一次；非 2D 路线提示词里没有帧数 / 张数，2D 路线的 `on threes` / `on twos` 恰好出现 1 次且在风格句第 2 句。

**块里写「二维动画」不等于要加「背景保写实」的例外句。** 参考图本身就是画风依据时，风格块与参考图同向，再补例外只制造第二套画风指令——被问「为什么背景不写实」时先看参考图是哪种画法，不要拿块里的词去推翻参考。

**这一条是规则缺口，不只是执行失误**：规则文档若只写了「风格句怎么写」而没写「外来多行块怎么并入」，下一个人会照原文整段粘。补规则时把上表一起写进模板文档，再重跑提示词，不要只在对话里口头纠正。

### 八之九、2D 动画：限帧与画法必须写进风格句（本机规则，优先级高于上一表那行）

上一表把「帧数配额」归为制作规格。**2D 动画是例外**：限帧节奏要显式写进提示词，否则模型按 24 fps 连续连续帧出，动作幅度与停顿完全不是电视动画的演技节奏。规则唯一出处是工作区 `视频生成/docs/风格片段_2D动画作画.md`，本文只记执行口径。

**风格段：照抄工作区定稿 A/B 两段，不要现编。** 唯一出处是 `视频生成/docs/风格片段_2D动画作画.md` 的「2D 模板（定稿）」节，那里是 A 风格段、B 作画规则段的逐字文本 + 4 条机检判据。本文只记执行口径与已撤词条。

**A 风格段**（`detailed_description` 开头、`[Shot 1]` 之前）：

```
Japanese TV anime style, key-animation aesthetic, limited animation drawn on threes (eight drawings per second, each held for three frames): the motion advances in stepped, skipping frames; poses do not flow continuously; the picture visibly jumps from drawing to drawing; hand-drawn low-frame-rate texture; no smooth flowing motion; keep the frame-skipping feel of the drawing process. Cel flat colouring with hard-edged shadow blocks; wobbling and broken lines left uncorrected. No CG in-between interpolation and no frame blending anywhere in the shot.
```

**B 作画规则段**（紧接 A 之后，要点：运动由画决定、禁自动惯性/过冲/回弹、头发布料不许独立物理解算、全片保持同一张画）：见定稿文件逐字版。

**已撤词条（写进去会致脏，别再抄）**

| 词 | 症状 |
|---|---|
| `fine film grain` | 平涂区出现噪点，压成灰糊 |
| `chromatic fringe` | 边缘出现彩色镶边 |
| `line weight varying from thin interior lines to a firm silhouette edge` | 同一形体线宽乱变，发丝挤成梳齿/条带 |
| `soft bloom on the highlights` | 亮部发雾、色块变浑 |

对照组：撤掉这四条、改写成 `one clean outline per shape with interior lines only where the reference shows them` 后，发丝条带与脏色消失。**新条目先单段跑小样再入词**，一次只加一条。

| 节奏档 | 英文（逐字，不许改写数字） | 适用 |
|---|---|---|
| 一拍三 | `drawn on threes, eight drawings per second, each drawing held for three frames` | 日常演技 / 走路 / 对话（默认） |
| 一拍二 | `drawn on twos, twelve drawings per second, each drawing held for two frames` | 快速旋转 / 奔跑 / 打斗局部提速 |

**「写了拍三」与「真限帧」是两件事，结论互相矛盾时要并列记录，不许只留一边。** 帧差实测表明写入节奏句后周期 2 的顿感反而被抹平（组均值极差比 1.65 → 0.35），而目视又判该版风格更对；两个判据测的不是同一件事（帧间重复 vs 观感上的作画感）。要定论只能同镜头、同 seed、只删该句的单变量对照。

**风格 LoRA 与模板冲突时一次只动一个。** 训练在「干净单线 + 平涂」上的风格 LoRA，与 A 段里 `wobbling and broken lines left uncorrected` 方向相反；先降 strength 或先删那句，别两边同时改。

**越界的条目不进风格句，按处理位置分流**：拖影 / smear 帧、头发布料延迟跟随 → `[Shot 1]` 动作描述里跟着具体动作写；禁止项（居中放大 / 字幕 / 文字 / 水印）→ `retention_analysis` 的排除句；运镜 → camera movement 维度，风格句不重复。

**可机器审计的判据**：①`on threes`（或 `on twos`）恰好 1 次，且位于 `detailed_description` 第 2 句、`[Shot 1]` 之前；②`smear frame` 只出现在 `[Shot 1]`，不在风格句；③结尾没有「不要…」堆疊段；④首段与续段用同一份提示词时这两句逐字一致，不为续段改写节奏句。

**效果边界（必预告知，否则会被当成无效）**：提示词里写 `on threes` 只是语义暗示，模型输出的仍是 24 fps 连续帧，**不会真的每 3 帧重复一张**。要精确限帧只能在后期做：每 3 帧取 1 帧、再各复制 3 份回 24 fps（等于 8 张/秒）。写进提示词的预期收益是让动作幅度 / 停顿更像电视动画，不是获得真限帧。

### 八之十、改稿前先核对「这份附件是不是任务当前定版」

用户贴一段提示词说「这是我们现在的提示词」时，**它可能不是任务的那一版**（历史草稿、另一种机位、试拍分支）。直接照附件改并交付，会在用户比对「我要的是固定镜头」时被当成改错。

改稿第一步不是读附件，是**在实例文档里定位当前定版并比对两个不可混淆的变量：机位与地点**：

```bash
grep -n "camera\|CAMERA\|track\|locked off\|Static camera" <实例文档>
grep -n "street\|cafe\|city\|indoor" <实例文档>
```

附件与实例在这两项上不一致 → **先问，不要默认哪个是对的**，并列出两边差异（地点、机位、动作顺序）让用户选。两边其实是两条并行路线（如单图版 / 双图版）时，问清楚要改哪一份，只改被点名的那份，另一份保持原样并在回报里说清「哪份没动」。

### 八之十一、多面板拼版的文字禁令要写到字符层面

只写 `no panel captions` 管不住拼版上印的**中文标签**（特写·正面 / 全身·背面 这类）。带标签的 character sheet 当 `<Picture N>` 时，`retention_analysis` 里必须显式写：

```
no panel captions, no Chinese characters and no text of any kind from the sheet are ever drawn in frame
```

同一段里把「白底 / 分格 / 分格白边 / 标签 / 非首帧 / 不定景别」一起列齐；**中文标签禁令单独一条**，不要合进 `panel captions` 里。判据：提示词里搜 `Chinese characters` ≥ 1，且与 `no panel captions` 不在同一分句内。

## 九、三方来源各管一摊：官方定结构，实测定强度，社区定措辞

**别把它写成「官方优先、社区只作补充」。** 这个框架本身会误导——官方指南给的是格式与标签语义，它**从不规定措辞强度**，也从未说过强约束句不许写。把「官方没有示例」读成「官方禁止」，下一步就是把跑通过的句子当冗余删掉。

| 来源 | 管什么 | 不管什么 |
|---|---|---|
| **官方提示词指南** `huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md`（raw 直取拿全文） | 六段顺序、`<Subject N>` / `<Picture N>` / `<Video N>` 语义、四个关系标记、6 个维度、风格句位置、任务类型标签 | **措辞强度、句子该写多重** |
| ComfyUI 官方教程 | 补充：多面板参考表、声音两段、帧数网格这类实操细节 | 同上 |
| **本机实测（跑通过的全量段）** | 哪句话真能压住模型、删了会坏什么 | 格式是否官方 |
| 社区工作流 / 外部原版 | 措辞范式：`replacement performer`、`100% 复刻`、`forbidden`、`is not the first frame` | 合规性 |
| 权威度判据 | **结构听官方，强度听实测，措辞参考社区**。冲突时先保结构、再保强度 | — |

**一次代价高昂的教训**：为「合规精简」删掉九句强约束（换人声明、非首帧、构图归属、姿态排除、100% 复刻、禁止增删），只保留官方结构 → 人物变回源片演员、动作不逐帧复刻、机位跟参考图走不跟源片、参考图被当起手帧导致「上半身像下半身不像」。**症状可以逐条追回被删的那一句话，没有例外。** 改提示词时先列一张「哪些句子承载约束」的清单，删任何一条都要说得出它由哪条实测证据支撑。

**社区那几条确实已废弃的要在文档里标出**（`environment_transfer` 这类自造通道词），不标注下一个人会再抄一遍——但这是**词表**层面的废弃，不是「社区写法一律降级」。社区那份文档里同时也有实测有效的经验（动作挂 `<Subject N>`、排除条款位置、禁排他词、airlock），不能整份否掉。

### 官方硬性项（社区文档普遍没写）

| 项 | 官方要求 | 我们曾漏在哪 |
|---|---|---|
| `detailed_description` 篇幅 | **350–500 词** | 149 词，只有下限的四成，官方视为「压缩成参考关系清单」 |
| 风格句位置 | `[Shot 1]` **之前** 1–2 句 | 直接进 `[Shot 1]`，没有风格声明 |
| 6 个维度 | composition / subject appearance **and position** / environment **and lighting** / actions / camera movement / current sound | 缺位置、环境光照、声音三项 |
| 参考表条目 | 多面板图（三视图）**必须有独立 `<Picture N>`**，并能在镜头里指向具体面板 | 只在 `<Subject N>` 里提一句「外观来自 `<Picture 1>`」，三面板当整张图用 |
| 关系标记 | 官方表里是 `fully_preserved` / `partially_preserved` / `attribute_transfer` / `weak_reference` | 用了不存在的 `environment_transfer` |
| 场景标签 | 场景是 `<Subject N>`，`fully_preserved` | 写成 `<Picture N>` + 不存在的通道词 |

### 粒度：只写「有什么东西」，不写「什么色调」

落笔先分两堆，**不是所有字段都值得填满**：

| 堆 | 内容 | 写法 |
|---|---|---|
| **必须自己写** | 人物外观（6 项）、场景元素（地点 / 大形 / 中景 / 细节） | 逐项写，每项至少一个修饰语，带方位 |
| **必须指向** | 动作、机位、主体位置、渲染风格、光照、色温 | 指向句（`follows <Video 1> exactly`），不用形容词 |

**判据**：参考图里已经长着的属性一律不写——色温、明暗、氛围、时间、光源类型、肤色、年龄感、体型、渲染风格。写了等于用文字压图，反而降低参考权重。描述一定有遗漏，正确的补法是把权重还给参考，不是用文字补空缺。

**颗粒度不合格的样子**：`white hair`（缺长度质地）、`a white outfit`（没拆件）、`a pavilion`（无方位）、`shoes`（裸名词）。合格：`long pure white hair reaching the waist`、`an ancient stone pavilion behind and to the right`。

### 交付形状：规则 + 实例两份

用户要的不是一份能跑的提示词，是**能反复照着填的规则**加**一份不用读规则就能用的成品**。

| 文件 | 内容 | 判据 |
|---|---|---|
| **规则** | 生成步骤、每段写法、维度清单、每维度「写多细 / 不合格长什么样」、自检清单 | 换任何素材都成立；给得出判据而不只是例子 |
| **实例** | 骨架写死固定句，只有 `【N】` 占位 | **不读规则直接抄也合规**；固定句改动会破坏向性 |

**专用内容只出现在实例的占位说明里，不进规则骨架。** 反过来也成立：规则里禁止出现「白发」「月夜湖面」这类本片词，否则下一次还得先清理。

**「能固定的一律固定，不留给规则生成」是这一层的核心判据。** 用规则去生成「本来就不该变的东西」，等于每次都在造新的句式变体，而模型对句式变体敏感（同一个意思换个从句位置，效果就变）。分层：

| 类型 | 处置 |
|---|---|
| **每片都不同、且必须写内容** | 做成 `【N】` 占位。收敛后只剩 **4 项**：外观特征串、地点类型、场景元素串、场景元素复述（retention 里不带方位再列一遍）。**只有这 4 项**——身份名词模型能从「动作来自 `<Video 1>` + 外观来自 `<Picture 1>`」自己推，写进去反而带入职业先验（舞蹈服、练功房）与参考图打架 |
| **每片都不同、但能指向参考**（画风 → `<Picture 1>`、光照 → `<Picture 2>`、机位 / 主体位置 / 动作 → `<Video 1>`） | **写死成指向句，不是占位**。指向句本身每片都一样（`keeps the rendering style of <Picture 1>` / `Shot size, framing, camera height, camera distance and camera movement follow <Video 1> exactly`），换素材不用改一个字。做成占位等于允许每片重写一遍，而重写就是写死 |
| **每片都一样**（换人声明、非首帧、构图归属、100% 复刻、禁止增删、排除源片演员、排除源片背景、文字隔离、声音 N/A） | **在实例里写死成完整句子，逐字照抄**；规则只解释它为什么这么写，**不提供「重新组织」的许可** |

**三类容易误判成「每片必变」的是画风、光照、构图**——它们看起来跟素材走，但正确的跟法是**指向**而不是重写。写死的代价是双重的：换片必须重写，而且与同段里「跟 `<Video 1>`」的总声明打架，模型冲突时选保守答案（实测表现：写死 `Fixed frontal mid-shot` + 指向 `match <Video 1> exactly` 并存，成片既不是 mid-shot 也不跟源片，直接给全身）。

**规则文档里不要再放一份完整骨架。** 两份骨架必然不同步，而以哪份为准会变成新的歧义源。规则放片段示例并标明「摘自实例」，完整骨架只放实例一处。

**占位编号必须连续，且与说明章节一一对应。** `【3】`–`【8】` 缺 1、2 这种跳号会让「按编号找规则」直接失效。校验（数量随收敛变，由骨架里的实际占位决定）：

```python
skel = re.search(r"```\n(motion_transfer:.*?)```", inst, re.S).group(1)
ph = sorted(set(re.findall(r"【(\d)】", skel)), key=int)
assert ph == [str(i) for i in range(1, len(ph) + 1)]
assert sorted(set(re.findall(r"### 【(\d)】", inst)), key=int) == ph
```

**用「已删掉的，别加回来」清单防止回退。** 实例文档里维护一张表：身份名词、姿态排除、底色隔离、retention 里的重复机位句、写死景别、写死裁切、构图量化、画风描述、光照描述、画面布局、源片元素列举、色温明暗光源、参考表独立条目——每项一句「为什么删」。下一轮改动时先查这张表，比重新推理一遍便宜。

**骨架里不许残留本片词。** 检查骨架区是否还有 `dancer` / `hanfu` / `lakeside` 这类内容——残留意味着下一次换片要先清理，等于占位白做。

**检查规则分两类，不能混**：必详项查「写够了没有」（维度齐不齐、每维有没有修饰语、有没有编造）；固定项查「指清楚了没有」（有没有写明编号、有没有偷偷改成描述）。

**讲规则时不要贴英文原文。** 直接甩英文句式会被判「看不懂」。每条只写用途 + 类型标注（【固定】照抄 / 【填】填内容 / 【判】要判断），英文句式留在实例文件里供复制，讲解层不重复。

### 九之一、让「必须抄骨架」变成机器闸门

把规则写进文档只能靠自觉；交任务时才发现提示词是自己编的就太晚了。在**提交脚本**里做一道骨架校验，每次读提示词都跑：

```python
SKELETON_CHECKS = [
    "is the replacement performer for <Video 1>",
    "Reproduce 100% of the motion and the camera work, beat for beat",
    "it is never the first frame of the target video",
    "it never sets the framing, shot size, camera distance, camera angle or composition",
    # …骨架里的每一句固定句各一行，共 20+ 条
]

FORCE_SKELETON = None   # --force-skeleton <缺失句数>，必须等于实际缺失数才放行

def gate_skeleton(text, name):
    missing = [c for c in SKELETON_CHECKS if c not in text]
    if not missing:
        return
    if FORCE_SKELETON == len(missing):     # 确认过缺失清单才允许跳过
        print(f"[!] --force-skeleton {len(missing)} 已确认，强制提交")
        return
    print(f"[!] 提示词 {name} 缺 {len(missing)} 句骨架约束：")
    for c in missing:
        print(f"      - {c[:80]}")
    print(f"确实要跑残缺版（A/B 对照等），加 --force-skeleton {len(missing)}")
    print("照 docs\\提示词实例_动作迁移.md 的骨架重写，不要自己编。")
    sys.exit(1)
```

调用位置在 `read_prompt()` 开头，用全局标志只跑一次：

```python
global _SKELETON_CHECKED
if not _SKELETON_CHECKED:
    gate_skeleton(base, name)   # 缺句 exit(1)，除非 --force-skeleton 数正对
    _SKELETON_CHECKED = True
```

**为什么必须是脚本而不是文档**：用户在新会话里不一定会读完全部文档；但任何跑片都会经过提交脚本。实测校准：合规骨架 0 报，删掉约束的旧版本报 **14 句缺失**，逐条列出——假阳性低。

**三个配套动作缺一不可**：①**`--prompt` 必须显式传，脚本里不给默认值**；②实例文档里驻留「已删掉的，别加回来」表；③`AGENTS.md` 里把「骨架唯一来源」写成硬规则，并注明看到 `[!]` 警告不许直接跑。

**①为什么不能有默认值**（本条曾写反，实测有害）：默认值指向「当前基线版本」，等于把上一部片的提示词静默带进本次任务——而骨架闸门只查固定句在不在，旧提示词照样全过，**闸门反过来给错误盖了合格章**。正确写法是常量置 `None`，`main()` 里没有 `--prompt` 就 `exit(2)` 并打印「提示词是必填参数（B9），不给默认值，理由：默认值会把上一部片的词静默带进本次」，`read_prompt()` 另加 None 保护。正反例都要验：不传 → 拒绝；传不存在的名字 → 拒绝；传对 → 通过。

**校验句子必须是从骨架逐字拷的连续子串**，不能意译、不能跨句拼接。骨架里一句换行、一个逗号位置变了，校验就会误报，下次就没人信它了。

**骨架加句 = 存量提示词全部失效，要同时记版本账。** 往 `SKELETON_CHECKS` 加一条后，之前跑过的每一份提示词都缺这句，机检立刻报错。这时要分清两件事：①新片用新版——正常；②已出的片是按旧版跑的——文件补到新版后，**磁盘上的提示词已不再等于产出该片的输入**。在项目 `任务计划.md` 的提示词行写明「成片是 N 句版跑出的 / 文件现 M 句 / 复现需去掉哪几句」，否则下次回看会把两版混为一谈，拿新文件去解释旧画面。

**加句要同步全库句数**，漏一处就留下自相矛盾的文档。一次 `grep -rn "N 句"` 全部列出，逐处判断是「现行口径」（改成新数）还是「史实」（如「某版本基线是旧句数」，保留并注明）。

### 只警告不停，等于没有闸门

打印缺失清单后**必须 `sys.exit(1)`**，不能 `return` 后照常提交。只提醒不拦，实际结果是整轮跑完、看片才发现人物与动作都不对——一次白跑四五分钟，而且失败点被埋进产物里。

绕过通道只允许一个，且**要求传入确认值等于实际缺失句数**：

```python
if FORCE_SKELETON is not None:
    if FORCE_SKELETON == n:
        print(f"[!] 已确认 --force-skeleton {n}"); return
    print(f"[X] --force-skeleton {FORCE_SKELETON} 与实际缺失 {n} 句不符，拒绝"); sys.exit(1)
```

**为什么不给一个裸 `--force`**：裸 flag 等于把闸门降级成提示。要求「传对数字」逼使用者先看报错里那个数（`--force-skeleton 14`），也就等于看过缺了哪几句。A/B 对照仍然跑得动，只是必须先承认自己在跑残缺版。四种情况要各验一次：正常版通过 / 残缺版 exit 1 / 传错数字拒绝 / 传对数字放行。

### 「只换人、场景跟源片」是合法分支，闸门要放行但只放行它

这时 `<Picture 2>` 整份不存在，骨架里有 3 句按设计删掉，不能算漏：`No background element visible in <Video 1> is inherited either` / `Lighting follows <Picture 2>` / `The setting is <Subject 2>`。白名单的**启用条件必须绑在「搜不到 `<Picture 2>`」上**，不要无条件放行——否则真漏写也会被吞掉：

```python
if "<Picture 2>" not in text:
    missing = [c for c in missing if c not in NO_SCENE_OPTIONAL]
```

**这个分支实际要动 5 处，少一处就留下指向不存在的图 2**：删 `<Subject 2>` 定义行、删 retention 里 `<Subject 2>` 行、`Lighting follows <Picture 2>` 改 `<Video 1>`、删 `The setting is <Subject 2>`、`summary` 里 `performs the choreography of <Video 1> inside <Subject 2>` 去掉 `inside <Subject 2>`（**这处最容易漏**，它藏在总结段而不是定义段）。改完搜一遍，`<Picture 2>` 与 `<Subject 2>` 计数都必须为 0。

### 第二道闸门：占位内容质量（可脚本化，不要留成「人工核」）

提交闸门查「固定句在不在」，**查不出占位填得好不好**——而占位正是每片不同、最容易糊弄的部分。原结论是「只能人工核」，实测可以脚本化：另起 `tools\check_prompt.py`，17 项，只管占位与结构，与提交闸门各司其职。

| 项 | 判据要点 |
|---|---|
| 占位残留 | 文本里不许再有 `【1】`–`【4】` |
| 六段顺序 | 七个段落标题（含 `motion_transfer:`）按序出现 |
| 外观五维 | 眼/发/衣/鞋/脸各命中一次；配饰只提示不硬判（图上没有就是编造，脚本判不了） |
| 衣物逐件 | 颜色/材质限定语 ≥3 处 |
| 地点 | `is the <X> environment in <Picture 2>` 抓到的必须是单个词 |
| 场景 | 具体名词 ≥3 类 **且** 方位词 ≥3 处 |
| 复述 | retention 那行**不许带方位词**，且名词与场景串覆盖 ≥80% |
| 禁写项 | 光照词命中即错；颜色词放行 |
| 编号接线 | `<Picture N>` / `<Video N>` 必须能在模板 `inputs` 里找到对应 `images.image_k` / `videos.video_k`，且接线里没有提示词没提的多余项 |
| 写死项 | 景别 / 画风 / 机位不许写死（`mid-shot`、`anime`、`eye level`）；`sole`/`only`/`primary` 不许出现 |

**光照词与颜色词的分界要写进判据，否则会误杀。** `moonlit` / `at night` / `warm glow` / `cool tone` / `dim light` / `dark scene` 是光照状态，禁写；而 `dark wet rocks` / `dark stone` 描述的是物体固有颜色，**允许**。判据一句话：「这个词说的是物体本身的色，还是光照状态」。正则按光照状态写（`\bdark\s(?:scene|background|lighting|night|environment)\b`），不要用裸 `\bdark\b`——实测按裸词判会把有效信息删掉。

**词数不进判据。** 官方 350–500 词是针对自由撰写；骨架照抄固定句时 `detailed_description` 恒为 126 词，占位不改这段。只看「六维齐 + 每个占位都有修饰语」。

**脚本必须用反例验一次，否则不知道它到底查不查得动。** 造三份坏稿：①地点写成两个词 + 加 `warm glow` + 复述带方位；②删一句骨架 + 留一个 `【2】`；③把指向句改成写死 `mid-shot` + 塞 `sole primary`。三份都要 exit 1 且报出的正是对应项——只跑正例等于没验证。

### 九之二、占位内容必须逐图读出，不许从上一版继承

固定句是**规则常量**（逐字照抄），占位内容是**素材读数**（每次重读）。这两层最容易混成一件：拿上一版提示词当底稿、只改几个词，就会写进图上根本没有的东西——而固定句一句不缺、机检 0 报、连几十项文本自检也全过。

**判据：写进提示词的每一件东西，必须能在参考图上指出来。** 指不出来就是编造；图上看得见却漏写，模型不一定补（唯一暖光源漏了，整片暖光跟着没）。

四类最爱编造，逐条对图核：

| 类别 | 典型编造 | 图上实况可能是什么 |
|---|---|---|
| **配饰** | 玉佩、银链、耳坠、发冠——「古风角色总该有」 | 全身素净，**一件配饰都没有** |
| **鞋** | `white flat shoes` | 长裙曳地，**根本看不到脚** |
| **发长 / 发梢位置** | `reaching the waist` | 过膝到地面 |
| **方位词** | `behind and to the right` / `on the right` | 建筑在**左**、山**横贯整条地平线**、莲花在**右下角** |

方位词单列一类，因为它不报错、只让画面「大概像」。落笔前看图确认左右上下，不要靠「通常这么摆」推。

**做法**：人物图与场景图分别提问，问法带维度，答案直接落成占位串。

- 人物图问六项：眼睛（颜色+形态）/ 头发（长度+颜色+质地）/ 衣物**逐件**（颜色+材质+花纹）/ 鞋 / 配饰 / 脸型五官。附一句「只描述实际看到的，不要编造图中没有的东西」。
- 场景图问三档 + 方位：大形（天空 / 山 / 地面 / 水面）/ 中景（建筑 / 家具 / 岩石）/ 细节（小物件 / 植物），每类带方位；再问整体色调与光源方向。
- 光源单列（哪一处是唯一暖光源、朝哪照），它决定成片明暗层次，最容易被漏。

**改提示词的入口是素材 + 骨架，不是上一版文件。** 用户的原话：「不要用实例，根据规则生成正确的」——实例的固定句照抄（那是规则），实例的占位内容一个都不继承。改完 diff 一遍，差异应当**只落在占位行**；固定句有任何改动都是错。

## 十、调优变量（本地未验证，动前先做单变量 A/B）

本机有三个 H3 turbo LoRA，任务对口不同：

| LoRA | 用途 |
|---|---|
| `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16` | **参考视频任务专用**（bf16，1.96 GB） |
| `minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16` | 首末帧任务专用 |
| `minimax_h3_turbo_v4_step600_ema_pruned_comfyui` | 通用（fp8 剪枝，619 MB）—— 跑 ref2va 时默认挂的是这个 |

采样器默认 `euler`；社区反馈 `er_sde` 一类 SDE 采样器能减轻字幕 / 水印残留，本地未做对照。参考片长度：社区实测超过约 10 s 后迁移质量明显下降，本地每段 ≤3 s 未触及。

这三项都属于「动作已经跟住之后才谈提升」的变量。做对照时一次只动一个，**固定 seed、提示词、接线**，否则无法归因。

### 动作迁移 LoRA 的接法（`minimax_h3_motion_transfer_v1.0_ref2va`）

| 项 | 判据 |
|---|---|
| 权重构成 | 416 个张量**全部 `diffusion_model.*`**，text encoder 权重 0 |
| 节点选择 | 只能 `LoraLoaderModelOnly`——没有 text encoder 权重，普通 `LoraLoader` 会多走一遍 CLIP，可能静默不生效 |
| 接线 | 插在 `UNETLoader` 与 MODEL 消费方之间，**所有消费方都要改接**；漏一处的症状是该节点仍吃未打 LoRA 的 UNET，且不报错 |
| 改动范围 | 复制存档点模板做副本，只动副本；存档点保持可回滚 |

```
UNETLoader → LoraLoaderModelOnly(lora_name=…, strength_model=1.0)
                ├→ ReservedVRAMSetter → BasicGuider.model
                ├→ H3ChainSettings.model
                └→ BasicScheduler.model
```

UI 模板里通常已有若干个 `mode=4`（旁路）的 `LoraLoaderModelOnly` 占位节点（turbo / wushu / Mystic 之类）。`mode=4` 是旁路态，不在 MODEL 链上，所以它们既不生效也不干扰。手动跑 UI 时复用其一比新增节点省事：改 `lora_name` 与 `strength_model`，`mode` 设回 0，再接 MODEL 线。

### 实测结论：`minimax_h3_motion_transfer_v1.0_ref2va` × `H3RenderSegment` 链 **不适用**

**判据不在画面里，在 safetensors 头的 `__metadata__`。** 下完先读，不要直接接上去跑：

| metadata 项 | 实测值 | 意味着 |
|---|---|---|
| `ss_output_name` / `name` | `openjutsu_h3_color_binding_v6` | **真实训练目标是颜色绑定**，不是纯动作迁移。文件名里的 `motion_transfer` 是发布者起的 |
| 张量前缀分布 | `diffusion_model.blocks` 400 + **`diffusion_model.token_refiner.blocks` 16** | 改了参考 / 文本编码器 → 画风与背景跟着变，不是只动动作 |
| `minimax_h3_guide_position_version` | `own_grid_target_clock_v1` | guide 帧按**自定义的目标时钟网格**排布 |
| `minimax_h3_reference_rope` | `{"guide_rope_layout": "overlap", "reference_rope_layout": "native", "phase_version": "h3_source_phase_v1"}` | guide 的 RoPE 布局是 `overlap` |
| `minimax_h3_guide_spatial_version` | `keep_aspect_v1` | 空间对齐版本 |
| `align_video_refs` / `align_image_refs` | `true` / `false` | 视频参考对齐，图片参考不对齐 |

**症状对照（据此反推是 LoRA 还是提示词的问题）：**

| 观察 | 归因 |
|---|---|
| 人物特征对 | 角色图走 `<Picture 1>`，没被 LoRA 改 |
| **画风变亮 / 变插画、月亮位置从左跑到右** | `color_binding` 训练目标 + 改了 `token_refiner` |
| 背景元素错位或丢失 | 同上，参考编码被改 |
| **动作内容对、顺序乱** | `guide_position_version` 与本链路的 guide 排布不一致 |
| 耗时 +7%（280 s vs 270 s） | LoRA 确实参与采样，不是没加载 |

**根因是 conditioning 方式不匹配，不是权重强度。** 官方给这个 LoRA 配了专门的工作流，一条 LoRA 对应一种 conditioning：

| 方式 | 配套 LoRA | 配套工作流 |
|---|---|---|
| **Guide Latents**（默认） | `minimax_h3_motion_transfer_v1.0_ref2va` | `minimax_h3_motion_transfer_workflow_native_nodes_v1.0.json` |
| TARA（实验） | `minimax_h3_motion_transfer_tara_v1.0_ref2va` | `..._tara_workflow_native_nodes_v1.0.json` |

它训练时看的是**整段 guide latent 按目标时钟逐帧对齐后注入**；`H3RenderSegment` 给的是 `ref_videos` 帧序列参考，两者时间轴语义不同——模型知道「该动」，但不知道「哪一帧对应哪个姿势」，于是动作内容还在、顺序散了。**降到 0.3–0.5 只能减轻画风偏移，救不了时间轴错位。**

**下之前先看文件大小判版本**：合并了 training adapter V2 的新版是 **185 MB**（TARA 版 126 MB）；未合并的旧版 **620 MB**，已被作者搁到 `loras/base_loras_ignore/`。下到 620 MB 就是旧版，官方明说「base → turbo LoRA → 这一个文件，不要再叠 adapter」。

**「LoRA 已加载」只在日志出现加载行、或显存多占约等于权重体积时才算成立**；动作被过度锁死时首段运动能量会明显高于未挂 LoRA 的基线。

**要不要为它换架构，是独立决策。** 用官方配套工作流意味着换掉「22 帧锚 + latent 续段 + 任意段数 + 断点续跑」这一整套已验证的链路。**已经跑通的东西不该为了一个待验 LoRA 推倒**——先确认它真能带来肉眼可见的提升，再谈重建模板。

## 十一、一体节点（可选的整链方案）

手工拼的 `ref2va_续段_验证` 不是唯一走法。本机已有节点同时支持「参考视频」与「latent 续接」，能一次解决像素往返与多段编排：

| 节点 | 关键输入 | 说明 |
|---|---|---|
| `H3RenderSegment` | `videos`（`<Video 1..3>`）+ `chain_state`（latent 链）+ `images` + `prompt` + `seconds` + `handoff_seconds` | 输出 `video` / `chain_state` / `summary`；把 `chain_state` 接到下一个实例即续段 |
| `H3RefChain` | `chains`（段数）/ `duration` / `overlap` / `reference_video_file` / `prompt` | 一体化整片。`pin_mech=['auto','motion_context','addguide','hand_tie','hand_tie_mc']` 选锚定机制；`tone_compensate=['off','frame_shift','gain_bias','lut','anchor']` 直接选色调补偿 |
| `H3ChainSettings` | `handoff_mode` / `drift_arrest` / `session_name` … | 链的全局设置，喂给 `H3RenderSegment.settings` |

所以「latent 直切 + 视频参考」不是两难：`pin_mech=motion_context` 就是 latent 直切，`tone_compensate=lut` 就是整体色调匹配（§七 那两个旋钮都在这里）。

**`drift_arrest` 只认 latent，这条堵死了「保留像素锚 + 只借漂移抑制」的组合。** tooltip 原话：`Needs handoff_mode 'latent' -- the correction is applied to the latent that gets pinned, and the pixel path has no latent to correct`。想要漂移抑制就必须开 `handoff_mode=latent`；但 latent 改的只是「上一段尾巴怎么交给下一段」，参考能力（9 图 / 3 视频 / 3 音频）一个字都不变，而且官方注明它更快（省掉每段一次 39 帧 VAE 编码）——别把它误解成「换掉参考方式」。`drift_arrest` 有用区间 0.4–0.6：它按测量误差的比例回拉（不是重置），拉满会在每个接缝造出可见台阶。

**代价是重建模板，不是改参数**：现有 `run_segs.py` 的串段逻辑会被节点内部取代，脚本与拼接脚本都要跟着换。迁移前先做单段对照（同参考、同 seed、同分辨率），确认 `motion_context` + `lut` 确实更好再整体换。

## 十二、做单变量对照前：先备份已验收的产物

`run_latent.py` 出片后直接 `copy` 到 `tier_dir/seg{N}.mp4`，**同名覆盖，不提示、不备份**。跑一次对照就把上一版已验收的段替掉了，事后只能去 `output` 根目录按 `{tier}s_seg{N}_0000X_.mp4` 的序号往回捞。

**规则：跑任何对照前，先把当前 `seg{N}.mp4` 复制进 `_prev\`，文件名带版本与变量**（`seg1_原始_v7.mp4` / `seg1_v11_无LoRA.mp4` / `seg1_LoRA测试.mp4`）。跑完同样归档新产物，再决定哪个是 `seg1.mp4`。

**恢复与核对一律对 md5，不对时间戳**：

```bash
md5sum _prev/*.mp4 seg1.mp4
md5sum "$OUTPUT/3s_seg1_00001_.mp4"   # 与原始件比对，一致才说明真捞回了那一版
```

**交付前必须说明「当前 `seg{N}.mp4` 是哪一版」。** 归档完只报路径、不说哪个是当前版本，用户会打开错的文件，然后按那一版的画面下判断——“为什么和昨天一模一样 / 是不是有缓存”——这是最容易让人误以为「生成没跑」的坑。同理，验证提示词是否生效要看**真正被消费的节点**（`H3RenderSegment.prompt`），不是 `Text` 节点：死链上的 `Text` 保留着模板里的旧文本，拿它校验会得出错误结论。
