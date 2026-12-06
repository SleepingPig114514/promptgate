# H3 风格词与社区 LoRA（2026-11-27 查证）

## 一、没有「动画公司 / 监督」关键词清单

- 官方提示词指南的风格词只有 7 个粗标签：`Cinematic` / `live-action` / `2D-animated` / `3D CG` / `claymation` / `watercolor` / `vintage film`，且要求写在 `[Shot 1]` 之前。全文 0 次出现 studio / Ghibli / director / sakuga。
- 社区生态（HF + Civitai 200+ 个 H3 LoRA）一律按**作品名**打标：Frieren、Re:Zero、Gurren Lagann、Cyberpunk Edgerunners、Retro 90's Golden Boy、wonderegg、shoushimin、sayonara。
- 唯一以监督命名的 Civitai 条目是 `Environmental Anime Style Mix (Makoto Shinkai)`。
- 结论：**公司名/监督名能不能被 H3 识别没有保证**，别当已验证手段；要可靠画风走「风格参考图」路线。

## 二、可下载候选（按与我们 ref2va 链的贴合度排序）

| LoRA | 触发词 | 训练分区 | 体积 | 已知边界 |
|---|---|---|---|---|
| `Ashmotv/H3-Style-Transfer-LoRA` | `Styl3_transf3r` | **ref2va** | — | 喂一张风格参考图（或视频）+ 纯内容提示词，只搬画风不搬主体。复刻某番画风首选，比触发词可靠 |
| `tazmannner/Frieren-H3-LoRA` | `2d anime style, Frieren style,` | FL2VA 训练，卡片明示**也能跑 Ref2VA** | rank16 | 4200 步推荐；**3150 步备注 `holds drawings on threes on still shots`**——目前唯一自称守得住一拍三的 |
| `akhaliq/MiniMax-H3-Anime-2D-Style-LoRA` | `2danime` | FL2VA | ~155 MB | 卡片明写「当 live adapter 加载，**不要合并进量化权重**」；壁纸训练→人物特写偏弱；**不学动作/限帧**；strength 0.8–1.0 |
| `RunningHubAI/rh-h3-faster-anime-edition-lora` | 无（`H3_Motion_Booster_anime.safetensors`） | 偏 I2V | 148 MiB | 动画运动节奏型（大姿态、smear、延迟跟随）+ 加速；作者强调提示词要用动画语言，写真人物理会退回 3D 感 |
| `prithivMLmods/MiniMax-H3-I2V-Anime-Motion-LoRA` | 提示词前缀 `Anime-Motion:` | I2V | 70 MB | 实验性；**ModelScope 有镜像**（其余四条只有 HF，走代理） |
| Civitai `MiniMax H3 — 2D Anime ↔ Realism Style Slider` | — | — | — | 一维滑杆调「有多 2D」，比触发词适合精调 |

接入固定为：文件放 `M:\comfyui\models\loras\`，`LoraLoaderModelOnly` 串在 **turbo LoRA 之后、模型进采样器之前**，别接在 attention 封装节点之后。

**跨分区可行性有正面证据**：Frieren 卡片原话「trained on the H3 FL2VA base and also work on the Ref2VA model with character sheets as picture references」→ FL2VA 训的 LoRA 在 ref2va 权重上不是必然失效，可先试再判。

## 三、大面积同色块「平移条痕」的解法（用户实测结论）

症状：银白长发、皮肤这类大面积近似同色块，人物平移时出现明显断裂条痕。

**用户钉死的判据（2026-11-27 原话）**：「不要写这种局部特定的提示词，我已经试过了完全没用，必须要靠画风的总体控制调整回来。」

所以不要在提示词里点名部位（`the long silver-white hair and the exposed skin each read as…` 这类写法已试过无效）。有效旋钮全在画风总纲层：

1. **色指定稿 / 离散色板**（当前采用）——
   `The palette follows a cel-animation colour model sheet: every colour is one single flat tone from that chart, applied only inside one closed area; no intermediate tone exists between any two adjacent colours, and all tonal difference comes from hard-edged shadow blocks only.`
   机理：条痕是模型在两个近似色之间反复取中间值；把色板说成离散、有固定色表，等于取消中间值。
2. **删「合成边界模糊」**——`the boundary between CG and hand-drawn blurred in the composite` 主动要求软边，软过渡处最容易出接缝横带。
3. **删 `her body motion stays soft and fluid`**——`soft` 与渐变渲染同源，且与一拍三互斥。

**不要顺手改的地方**：
- 用户要求**保留** `wobbling and broken lines left uncorrected`（抖动可接受）；断裂不靠改这句，靠上面第 1 条。
- 跳帧感只由 `drawn on threes …` 与 `No CG in-between interpolation` 承担，与线条句解耦——改线条描述不影响跳帧。
- 若条痕只出现在最快那一帧，嫌疑人句是 `a single smear frame stretches her silhouette`，先删它再谈心法。
- 三条都改完仍旧，转查参数：`ref_image_size` 从 match 改 max、或提 megapixels（重采样问题提示词改不动）。

## 四、`on threes` 的两次结论冲突（两说并存，未定论）

- 2026-11-26 帧差实测：不写该句时周期 2 组均值 6.02 vs 0.58（极差比 1.65，天然一拍二）；写入后 3.36 vs 2.36（0.35，周期消失）→ 当时判「有害，抹平顿感」。
- 2026-11-27 目视：带该句的成片判为「风格对了」。
- 两者判据不同（机械帧间重复 vs 观感作画感），不可互相推翻；定论需同镜头、同 seed、只删该句的单变量对照。

## 五、本 skill 的 SKILL.md 已超 100KB 上限

2026-11-27 尝试往 SKILL.md 加指针行时被拒（100,042 > 100,000），说明正文需要拆分到 references/ 才能再改。动手前先把 SKILL.md 瘦身。
