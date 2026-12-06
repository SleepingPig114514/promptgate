# 画风控制层：旋钮清单与条痕诊断

配合 SKILL.md「画风控制：按层选旋钮」。这里只放**选哪个旋钮**和**怎么量**，不放骨架正文。

## 一、旋钮清单（按「改了真会生效」排序）

| 旋钮 | 句式形态（正面结构句） | 管什么 | 改错症状 |
|---|---|---|---|
| 色板制度 | `Every colour exists at exactly two values only, its base tone and one shadow tone, separated by a hard edge; no third tone, no gradient` | 大面积近似同色 → 离散色阶 | 画面变成硬分块的平面图、失去过渡体积 |
| 色指定稿 | `The palette follows a cel-animation colour model sheet: every colour is one single flat tone from that chart, applied only inside one closed area; no intermediate tone between any two adjacent colours` | 相邻色之间不许取中间值 | 主观色偏、相邻区域串色 |
| 线条制度（**默认保留抖动**） | `wobbling and broken lines left uncorrected` ＋ `every outline closes the colour area it bounds, colour filling right up to the line` | 线断／漏色；抖动本身是手绘 2D 感的来源 | 写成 `steady` / `unbroken` / `even weight` / `no jitter` → 2D 感立刻塔（均匀稳定的线读作矢量描边或三渲二） |
| 合成软硬 | `flat areas meet each other at a hard edge` | 软过渡处生缝 | 过锐、锯齿感 |
| 摄影后期有无 | 不写 `film grain` / `chromatic fringe` / `soft bloom` | 颗粒、色散、脏边 | — |
| 帧率暗示 | `limited animation drawn on threes …keep the frame-skipping feel` | 只作风格暗示，**不真的限帧** | 与「soft and fluid」互相拉扯 |

三条硬规矩：

- **一次只改一个旋钮**，跑一条看一条；两个一起改，分不清是谁起的作用。
- **不点名部位。** 「长发和裸露皮肤必须是整片纯色」这类写法不执行；换成色板制度／色指定稿。
- **否定句在 cfg=1 下弱。** 先写正面结构（「每块色由闭合线围住」），负面词只作收尾补充。

## 二、条痕 / 块状不匀的诊断流程

用户报「大面积近似色在横向运动时出现条状模糊／上色不匀」时，**先量再归因**，不要凭截图猜。

### 步骤

1. **取原始帧，不经播放器。** 截图里可能带播放器叠加层（超分／HDR 等），屏幕上的观感不等于文件里的像素。
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames -of csv=p=0 in.mp4
   ffmpeg -y -v error -ss 1.2 -i in.mp4 -frames:v 1 frame.png
   ```
2. **量台阶位置与格点对齐。** 逐列（或逐行）取中位灰度，一阶差分找台阶，再对台阶位置做周期检验（`R = |mean(exp(i·2π·(x mod P)/P))|`）。R < 0.15 视为无格点；R > 0.4 才算有等距结构。扫 P = 16,32,48,64,96,128,192,256。
3. **做静态区对照。** 同一批帧在**背景平坦区**（墙、地面、窗框）重复步骤 2。静态区无格点、只有主体有 → 不是解码器铺的全局网格，而是主体区域每个 token 取值微差。
4. **量台阶宽度与幅度。** 台阶宽度（软边跨几像素）与幅度（灰阶差 2–4 还是 20+）决定它是渲染缺陷还是造型阴影。
5. **看它跟不跟人走。** 只在平移的瞬间出现、位置随主体扫过 → 主体 token 层面；位置固定在画面坐标且背景也有 → 解码网格。

### 已知结论（实测）

- **提高分辨率不会缓解，反而更糟。** 缝按 token 数增长：分辨率翻倍 → 主体覆盖的格数翻倍 → 缝更多更密。不要拿「提分辨率」当缓解手段。
- **静态背景上测不到 8/16/32px 格点**（R ≤ 0.15），说明不是 VAE 解码铺整张图的网格。
- **按条纹宽度分流，这是最快的判据。** 窄条（几像素，放大才明显，且只在大片长条同色区可见）→ 主体区域逐 token 的**色值量化漂移**；宽条（数十至数百像素，一眼一条）→ 才可能是注意力块边界（`BLOCK_SIZE = 64` token，960 宽时一行约 120 token，块边界落成很宽的竖带）。
- **稀疏注意力不是窄条的元凶。** 实测把 `start_percent` 从 0.2 提到 0.7 / 1.0（全程 dense）后 2D 风格反而明显变弱：稀疏限制的是 video token 之间的长程混合，dense 把画面抹匀、推向 3D 感。详见 [稀疏注意力与采样层](sparse-attention-and-sampler.md)。
- **权重精度也被排除。** 换高规格权重重跑同样出现 → 不是 int8 量化（12 GB 卡也装不下约 40 GB 的 bf16）。
- **先怀疑参考图的信息类型，再怀疑提示词。** 参考图是带光效、带透视、带体积渐变的**插画型资产**时，提示词要求平涂限定色，模型在同一张图里一半听图一半听字：听字处锐、听图处糊，分界落成窄条。判据：**换成白底、无光效、两阶平涂的干净 2D 资产后窄条未复现**（2026-11-27 实测，同一角色、同类镜头）；三渲二提示词下窄条仍出现，说明它不随风格方向变化；条纹集中在有体积渐变的部位（大腿、脸部高光）。首选做法是把插画重绘成干净 2D 资产再喂视频，而不是继续在文字上加码。
- 机制未定时只给「可测的下一步 + 代价」，不给「已修好」。

### 条痕的修法优先级

| 顺序 | 做法 | 机制 | 代价 |
|---|---|---|---|
| 1 | 改参考图本身：把插画重绘成白底、无光效、两阶平涂的干净 2D 资产 | 从图侧拿掉体积信号，图与字同向（2026-11-27 实测窄条未复现） | 多一道重绘工序 |
| 2 | 上 2D 风格 LoRA | 权重级先验，一次压住（实测有效） | 画风被 LoRA 定住，人物可能被改 |
| 3 | 补一张真手绘 2D 帧作风格参考（`weak_reference`） | 图与字同向，冲突消失 | 多占一个参考槽；帧本身不能是三渲二，否则同源无效 |
| 4 | 色板制度写成「每种颜色只有两个固定值」 | 不要求维持连续色值，窄条失去容身空间 | 成本 0，但可能产生更硬的块 |
| 5 | 交付前对平涂区做保边平滑（半径 1–2 px） | 直接抹掉 1–3 级窄条、不动轮廓 | 属后期修法，用户通常不认可，列为备选 |

判断「参考图是不是三渲二信号源」时，用 skill `h3-realtime-toon-cgi` 的视觉骨架反向核：明暗分离塑形、连贯低反差渐变、环境照明与环境反射、线只作发丝级结构线——中任何几条都说明模型会把它读成三维。

## 二·B、画面发灰 / 发糊（不是条痕）

用户报「别人生成的饱和、锐利，我的发灰、颗粒重」时，**先量中频，不要先调色**。全局饱和与对比往往不低，缺的是中频细节。

### 量法（64 px 块统计）

```bash
py scripts/measure_frame_quality.py frame_ours.png frame_ref_a.png frame_ref_b.png
```

| 指标 | 干净清晰 | 发灰发糊 | 含义 |
|---|---|---|---|
| 块内对比中位 | 18–23 | **≈13** | 大半画面是平的 |
| 近空白块占比（std<5） | 3–22% | **27%+** | 大片区域连结构都没有 |
| 高频能量中位（Laplacian var） | 60–115 | **≈14** | 只有极少数边缘很锐（p90 反而可能最高） |

实测对照（别人两张 vs 我们一张）：我们平均饱和 100.7、全局对比 63.9、动态范围 223，**均高于**别人的 93.4 / 61.4 / 203，但高频能量中位 14.3（别人 60.0 / 114.8）。所以调色解决不了——缺的是中频。

### 风格段里的三个「抹中频」词

| 原句 | 干了什么 |
|---|---|
| `light atmospheric haze` | 全局雾 → 压低对比、糊掉远景结构 |
| `shallow depth of field` | 背景虚化 → 大片近空白块 |
| `bloom`（即使写了 `confined to …`） | 高光外溢 → 亮部发软、边缘不清 |

三句单看都有「电影感」，合起来把画面往柔里推。删掉，换成**硬光比**：`warm key … leaves a deep, clearly bounded shadow side`、`cool rim … without lifting that shadow`、`the frame stays sharp from her boots to the far roofline`、`the only soft glow is the small halo inside each lantern bulb`。

### 中频从哪里来

发束亮带在交叠处断开、金属与宝石的硬高光、布料褶边的硬边、背景的结构线（柱、瓦、石板、窗里灯）。**不要靠点名部位补**（局部点名无效，见 SKILL.md）——改光比与背景可读性更稳。

### 另外两层叠加

turbo LoRA + 少步数（9 步）本身吃中频；编码 crf19 / 约 5 Mbps 在平涂区会把剩下的细节抹成 banding。分辨率与步数的代价另见 skill `h3-continuation-chain`。

## 三、可直接抄的句式（中英对照）

| 用途 | 英文 | 中文 |
|---|---|---|
| 两色值 | `Every colour exists at exactly two values only, its base tone and one shadow tone, separated by a hard edge; no third tone, no gradient and no soft transition exists anywhere on the character.` | 每种颜色只有两个固定值：本色与阴影色，之间以硬边分开；人物任何位置都没有第三阶颜色、渐变或软过渡 |
| 色指定稿 | `The palette follows a cel-animation colour model sheet: every colour is one single flat tone from that chart, applied only inside one closed area; no intermediate tone exists between any two adjacent colours, and all tonal difference comes from hard-edged shadow blocks only.` | 色彩按赛璐璐动画色指定稿：每种颜色是色表上一个单一平涂色，只涂在一块闭合区域内；相邻两色之间不存在中间色，明暗差别只来自硬边阴影色块 |
| 线修正（**反例，别当默认**） | `the hand-drawn lines are corrected, so every outline reads as one steady, unbroken line of even weight that closes the colour area it bounds, with no jitter, no waviness and no gap` | 手绘线条经过修正：每条轮廓都是笔直均匀、不断开的线，并闭合它包围的色块，无抖动、无波浪、无缺口。**只在用户明确要求「去掉抖动」时用；它会把手绘感一起抽走** |
| 线制度（**默认**） | `hand-drawn line wobble is kept, but every outline stays unbroken and closes its colour region completely, with colour filling right up to the line and no gaps anywhere` | 保留手绘抖动，但每条轮廓不断开、完整闭合包含的色块，颜色填到线边，任何位置都不留缺口 |

## 四、篇幅与重复：条痕的另一根旋钮

同一条约束被写的**次数**本身就是权重，与措辞好坏无关。实测同一源图、同一 seed：

| 风格段形态 | 2D 感 | 窄条 | 说明 |
|---|---|---|---|
| 只给锚（三句） | 充足 | **较强** | 约束只出现 1 次，色值漂移回来 |
| 长风格段（枚举到色指定稿／高光形状／背景层级） | 充足 | 较弱 | 同一约束被重复 3–4 次 |
| **两处重复（默认）** | 充足 | 待测 | 风格段一次 + 作画原则 shading 段或禁止段末尾一次，措辞不同、语义相同 |

写法原则：

- **一个约束只写两遍，不写四遍。** 第二遍换个角度（风格段说“怎么画”，禁止段说“不许出现什么”），不要让两处句子一模一样。
- **增加重复时不要顺手加新词条。** 新增形容词会摊薄注意力，只重复已有的硬要求。
- **图侧与视频侧共用同一逻辑。** 图片重绘的提示词同样遵循“短锚 + 一次重复”；两边对齐后再比较效果。

## 五、风格 A/B 的源图铁律

做「两个风格锚能不能分开」的对照时，**源图必须是未加工的原图**：

| 源图 | 平均绝对差 | 差异 >8 的像素占比 | 结论可信度 |
|---|---|---|---|
| 原始立绘 | 20.05 / 255 | 24.4% | 可用 |
| 已经重绘过一轮的派生图 | 1.11 / 255 | 3.3% | **作废** |

原因：派生图已经被压平过一次，可动空间剩不下多少，模型只能沿现有线条微调，两个锚都改不动它。报结论前先从回执里核 `source_images` 的文件名，不要只看命令行写了什么。
