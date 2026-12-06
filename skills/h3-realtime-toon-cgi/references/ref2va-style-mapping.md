# 三渲二画风在 Ref2VA 六段式中的映射

本文件说明画风信息放进六段式的哪一段，有无风格参考图时各怎么写，以及各景别的取舍。数值锚点是写作起点，实际取值按角色、光向和景别调整，并以出图结果为准。

## 一、六段归属表

| 画风内容 | 所在段落 | 写法要点 |
|---|---|---|
| 风格参考图定义 | subject_definitions | 用 `<Subject N>` 引用 `<Picture N>`，说明它只管渲染质感 |
| 任务类型 | summary | `[reference generation]`，渲染风格跟随风格主体 |
| 风格参考声明 | retention_analysis | 风格主体写 weak_reference，并列出被参考的渲染特征 |
| 全局风格句 | detailed_description，`[Shot 1]` 之前 | 一到两句英文，写明实时三维游戏渲染定位 |
| 材质、光照、描边 | detailed_description，风格句之后的全局段 | 全片稳定的规则 |
| 动作带来的明暗与反光变化 | 对应的 `[Shot N]` | 只写该镜头可见的变化 |
| 环境声、物理声 | overall_soundscape | 与画风无关，按任务填写 |
| 配乐 | non_diegetic_music | 无则 N/A |

## 二、没有风格参考图时

风格全部由文字承担，写在 detailed_description 的风格句和全局段。

- 主语写成引擎内实时渲染的三维角色模型，卡通着色作补充，不以 cel shading 或 color blocks 开头。
- 用正面描述约束：写形体如何由明暗交界与背景亮度差分开，不写 no outline 一类否定句。
- 写法参考值（见第四节）写进全局段。

## 三、有风格参考图时

风格图只定义渲染质感，不定义角色身份、服装或场景。

### subject_definitions

    <Subject 2> is the rendering style shown in <Picture 2>, a real-time 3D toon-shaded in-game frame. Use it only for contour weight, shadow softness, hair sheen and overall engine look. Do not take the character, outfit or setting from it.

### summary

    [reference generation] ... The rendering follows <Subject 2>.

### retention_analysis

    <Subject 2> (appears in [Shot 1], [Shot 2], [Shot 3]): weak_reference - only the real-time 3D toon rendering character is followed: fine tinted contours, soft shadow transitions, broad soft hair sheen and gentle bloom.

风格图属于质感参考而非内容保留，标记用 weak_reference 更贴合官方定义。需要更强约束时，在 detailed_description 全局段补写具体表现。注意 `<Subject 1>` 仍留给角色，风格主体编号靠后。

### detailed_description

    The target video follows the real-time 3D rendering look of <Subject 2>, a real-time 3D toon-shaded game render, ...

## 四、写法参考值

数值不是实机测量值，目的是把抽象形容词换成模型能执行的具体描述。

| 部位 | 锚点 | 可直接使用的英文正面写法 |
|---|---|---|
| 皮肤轮廓 | 形体靠明暗交界与背景亮度差分开，边缘是一段窄而干净的过渡 | The lit skin separates from the background through brightness contrast, and the shadow side separates through a hue shift, so the body edge reads as a narrow clean transition. |
| 发束与硬件边缘 | 极细、与相邻暗部同色的线，只在交叠、饰件、结构缝处出现 | Hair locks separate through value steps and overlap. Hairpins, gold fittings, lace edges and jacket seams carry hairline contours tinted like the neighboring shadow. |
| 近景面颊阴影 | 受光面宽，暗面窄而浅，一处连贯的浅玫瑰灰暗面 | One shallow rose-gray shadow turns smoothly across the far cheek, with a narrow soft transition into the lit plane. |
| 刘海投影 | 淡而短，只落在真实遮挡处 | The fringe casts a faint short shadow only where it truly overlaps the forehead. |
| 头发光泽 | 宽而淡的光泽带沿发束曲面铺开，在发束边界收窄 | A broad soft sheen spreads along each lock's curvature and narrows at lock boundaries, with a pale lit face and a tinted-gray shadow face. |
| 发梢 | 略带通透 | The tips carry a slight translucency. |
| 眼睛 | 虹膜图案与小反光共存，刘海下仍清晰 | The iris pattern stays readable beneath the fringe, with a compact catchlight that leaves the pattern clear. |
| 暗部色彩 | 随材质取有色灰，不用纯黑 | Shadows stay in tinted grays that extend each material's local color. |
| 引擎画面层 | 浅景深、受控泛光、薄雾、整体低对比 | Shallow depth of field, controlled bloom on signage and water glints, a thin atmospheric haze and overall low contrast. |

### 使用规则

1. 锚点用肯定句写进全局段，不写 no、without、avoid 开头的句子。
2. 近景和特写保留全部面部条目；中远景保留轮廓、发束光泽、暗部色彩和引擎画面层。
3. 直射或斜入光的镜头，把面颊阴影写成一块边缘干净的成形阴影，随头部转动扫过脸颊，并减少与它叠加的其他阴影描述，避免合并成硬切色块。
4. 数值与出图结果冲突时以出图结果为准，并把修正写回本表。

## 五、各景别的写法差异

| 景别 | 优先交代 | 精简或省略 | 光照写法 |
|---|---|---|---|
| 特写（脸、鞋、手） | 面颊阴影、虹膜与反光、发束光泽、材质高光、引擎画面层 | 远处环境细节 | 单一主光方向，宽而柔的漫射光，只留一处浅暗面 |
| 近景（头到胸口） | 面部全部条目、领口与胸饰材质差异、发束重叠 | 腿部与鞋的材质 | 主光加弱补光，刘海投影淡而短 |
| 中景（腰到头） | 轮廓、发束光泽、服装大色块、暗部色彩、接触阴影 | 虹膜图案细节、鼻部细节 | 主光与环境色共同塑形，环境色只做轻微染色 |
| 全身与远景 | 剪影、服装大色块、空间层次、景深与薄雾、地面反射 | 面部条目、细小饰件高光 | 以环境光向和色温统一人物与场景 |

切镜检查：

1. 切到特写时重新写面部与材质条目，不沿用中景描述。
2. 光向在全部镜头中保持一致，景别只改变写多细。
3. 引擎画面层每个景别都保留，特写偏重泛光与浅景深，远景偏重薄雾与空间层次。

## 六、风格参考图的选取标准

1. 优先选目标风格的游戏实机帧，景别与目标镜头一致：近景取脸部帧，中景取半身或全身帧。
2. 光向接近目标镜头：直射光镜头配直射光参考，柔光镜头配柔光参考。
3. 画面不含强特效或大面积泛光，避免把特效当成质感参考。
4. 只作风格主体引用，不让参考图中的角色、服装、场景进入目标视频。

## 补充：风格与角色同图

- 风格参考与角色出自同一张图时，可将渲染风格单独定义为编号靠后的 <Subject N>，写明来自 <Picture 1> 的渲染风格。此时 <Picture 1> 标 partially_preserved，角色与风格主体可标 fully_preserved；风格与角色不同图时仍按本文 weak_reference 规则。
- 风格主体用一串可见特征命名（SDF facial lighting、subtle subsurface scattering、Fresnel rim lighting、PBR speculars、soft emissive bloom），并在全局段逐项落实。
- 这种写法偏写实柔光，仍须补写分组明暗边界与细结构线。
