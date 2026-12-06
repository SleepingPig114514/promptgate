# H3 风格 LoRA 与触发词生态

配合 SKILL.md「LoRA 与触发词」。以下是检索后确认过的生态事实与用法，不是推荐清单。

## 一、官方没有「公司／监督」风格词表

官方提示词指南给的风格标签只有 7 个粗粒度词：`Cinematic`、`live-action`、`2D-animated`、`3D CG`、`claymation`、`watercolor`、`vintage film`，且要求写在 `[Shot 1]` **之前**。指南全文没有出现任何动画公司名或监督名。

推论：想用「某公司／某监督风格」，官方不支持；只能自己写成可指认的特征句（线宽、上色制度、色板、光影），且识别率未经验证。

## 二、社区生态按「作品名」打标

Hugging Face 与 Civitai 上的 H3 LoRA 绝大多数用**作品名**或**技法名**当触发词：

| 类型 | 例子 | 备注 |
|---|---|---|
| 作品名 | `Frieren`、`Re:Zero`、`Gurren Lagann`、`Cyberpunk Edgerunners`、`Golden Boy`、`wonderegg`、`shoushimin`、`sayonara` | 一部作品一个词，混写会互相拉扯，选一个 |
| 技法名 | `Sakuga Style`（打斗编排）、`Cel Style`、`2d anime style` | 不绑作品，可与其他词叠加 |
| 监督名 | `Makoto Shinkai`（Environmental Anime Style Mix） | 检索中唯一的监督名 LoRA |
| 主体标签 | `heroine` | 不是风格，是「以女主脸/半身为构图」，可与作品词组合 |

## 三、跨分区可用性（关键）

H3 有 FL2VA 与 Ref2VA 两个权重分区，LoRA 多半训在 FL2VA 上。已知有卡片明确写：**FL2VA 训练的 LoRA 也能在 Ref2VA 模型上、以人物设定图为参考图使用**。实操含义：

- 拿到一个 FL2VA LoRA，不要因为「我们跑 Ref2VA」就直接放弃，先按 strength 0.8 跑一条小样看是否生效。
- 有一条卡片的 checkpoint 备注写明某档「在静止镜头上能守住一拍三」（`holds drawings on threes on still shots`）——这是检索中唯一声称能守住限帧的 LoRA；真限帧仍以后期抽帧为准。

## 四、比触发词更可靠的路线：风格迁移 LoRA

存在标签写明 **ref2va** 的风格迁移 LoRA（如 H3 Style Transfer，触发词 `Styl3_transf3r`）：喂**一张风格参考图或一段视频** + 纯内容提示词，它只搬画风不搬主体。

- 要「某部番的画风」而手上没有对应 LoRA 时，优先这条路：直接把该番截图当风格参考喂进去，比写触发词可靠。
- 代价：占一个参考图槽位，且要跑一条验证是否真的只搬风格。

另有「2D ↔ Realism」一维滑杆 LoRA，用来调「有多 2D」，比堆触发词更适合精调。

## 五、触发词用法

- 写 **1 次**，放风格段最前（`lead your prompt with it`），重复不加成。
- 强度从 0.6–0.8 起：它会和参考图争夺控制权，先看是「只换画风」还是「连人物一起改」。
- 与风格段里的强约束句会打架：例如干净线稿 LoRA 撞上 `wobbling and broken lines left uncorrected` 时，二选一，别都留。
