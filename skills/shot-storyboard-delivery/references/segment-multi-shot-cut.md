# 一个生成段里切一刀（段内多镜）

用在一个段要接两件不同的事、两镜合计装得进单段上限时：段首留 0.5–1.5 秒承接上一段末帧，之后硬切到新机位／新景别，主镜 ≥3 秒撑住自己的运动。

## 为什么写描述会失败

「两拍、一记硬切、一次机位运动」是**描述设计**，模型当成文风，出片是一条镜头走到底、切点毫无痕迹；而机检只查 `[Shot 1]`／`[Shot 2]` 标记在不在，不查「有没有明写要切、切在第几秒」，所以一路放行，只能等看片才发现。必须写成命令句＋可核参数。

## 中文写法块

```text
（放在 subject_definitions 之后、detailed_description 之前）
【本段结构】本段有 N 个镜头：镜头 A ＝ <一句话>；第 <X> 秒（段内）一记硬切；镜头 B ＝ <一句话>，从切进来第一帧就开始 <运动>。

（detailed_description 首句）
**本段有 N 个镜头，中间硬切一次，切在段内第 <X> 秒**。[Shot 1] …

（切点处）
<上一拍收尾句>。然后**一记硬切——换机位、换景别、换方向：从「<旧机位与景别>」直接跳到「<新机位与景别>」，切进来第一帧就已经在 <运动>**。[Shot 2] <新镜头描述>

（约束表「转场」行）
**段内 <X> 秒一记硬切（N 个镜头）**，切完立刻开始 <运动>；<段尾怎么收>
```

## 英文写法块

```text
Structure: this segment has N shots - shot A <one line>; one hard cut at <X> seconds into the segment; shot B <one line>, already <moving> on its first frame.
**This segment has N shots; one hard cut between them, at <X> seconds in.**
Then **one hard cut - different camera position, different shot size, different axis: from <old setup> straight to <new setup>, already moving on its first frame.**
Transition row: **one hard cut inside the segment at <X> s (N shots)**, movement starts on the cut frame.
```

## 参数

- **切点**：段内 0.5–2.5 秒，不压段口、不落正中（6.58 秒的段切在 2.3 秒左右）。
- **两镜时长**：承接镜 ≤1.5 秒；主镜 ≥3 秒。
- **段头声明与正文首句要同时有**：只写一处，模型当成背景信息。

## 机检（不写就拦）

在 `check_prompt.py` 对应段的 `EXTRA` 里加两组，中文与英文各一条：

- `本段有\d+ 个镜头` ／ `has N shots`／`has two shots`
- `换机位、换景别、换方向` ／ `different camera position, different shot size`

同时确认 `[Shot N]` 前面**紧跟句号**：包在粗体里（`…横移。**[Shot 1]`）或跟在冒号后都不算切拍，机检会报「找不到 [Shot 2]」。

## 另一种选择：不依赖段内切

若段首承接只有 1 秒多、主镜又长，模型仍可能吞切——那就把主镜**独占一段**，切镜交给两段拼接（接缝处天然是硬切，模型吞不了），代价是两段之间的镜头时长要重分。先试段内切（便宜），试一次不出就换这种。
