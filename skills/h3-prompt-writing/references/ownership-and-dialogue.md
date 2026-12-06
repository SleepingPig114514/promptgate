# 主体归属与台词：四个直接毁片的写法

只在「画外的人伸手进画」「机位架在某人座位上」「有台词」这三类镜头里需要。每次命中就先过一遍这一页，再动笔。

## ① 画外的人伸手进画，必须把手绑给具体主体

只写 `a second pair of chopsticks comes in from beyond the lower right edge`，模型会给这双手编一个主人——画内唯一那个人身上就多出一只手（实测：成片第一镜多出一只手）。

三件套一起写：

- 归属：`the left glove of <Subject N>`（哪个主体的哪只手）
- 可见范围：`only the glove, the sticks and a short cuff of the sleeve inside the frame`
- 进入边与方向：`from beyond the lower right edge`

再补一句正向点数，例如 `Exactly three hands are in frame in this shot: the right glove and the left glove of <Subject 1>, and the left glove of <Subject 2>`。正向枚举比「不许出现多余的手」这类否定句可靠；否定句只作附注。

## ② 机位落在某人座位上＝那个人的第一人称，必须写出来

相机架在角色座位上（桌对面、床边、车后座），正文只写 `Subject N stays out of frame` 时，模型不知道这支镜头就是那个人的眼睛，于是把视点主人的手记到画面里的人身上。

写法：`[Shot N] is the point of view of <Subject N>`，并交代该主体以什么形式入画——完全不入画／只有一只手套／半边肩。观众能接受 POV，但不能接受一只没有主人的手。

## ③ 一句台词只写一个 `<d>` 块

按逗号切成两块＝两个半句：跨切点接不上、听不清，还会读起来像两个人在说话（实测被用户当场指出「没分清谁说的」「听不懂在说什么」）。

正确形态：

- 整句一次写全：`<d>[Chinese] 原话整句</d>`，全文只此一个 `<d>`；
- 开头固定一句 `<Subject N> is the only speaker in the segment`；画内不说话的人写 `does not speak`；
- 跨切点用两句说明：本镜 `the single line runs on unbroken straight across the cut`，下一镜 `the lips of <Subject N> opening and closing with each of the last words`；
- 同一句不许分两个音色档（一处亮快高、紧接一处耳语），模型会读成两个人。

## ④ 改任何一句都要回读「谁把什么从哪拿到哪」

压句、补约束、改名次时最易丢的是动作的起点与终点（「越过桌面」「进的是对面那只碗」）。只剩 `closes on the slice` 时，模型完全可以在自己面前夹。改完逐句问：主体、动作、对象、起点、终点五项还在不在。

## 成片出问题：先分析，再改稿

用户报「多了一只手」「台词听不懂」这类现象时**不要立刻改稿**（会被当场质问「你不分析一下就改吗，这么勇敢」）：

1. 列 2–3 个候选病因，每个指出**是正文哪一句诱发的**（例：无主的筷子／同一只手写了两个位置／未交代的另一只手）；
2. 向用户要一条判别信息（多出来的手在哪个位置、穿谁的袖子、哪一拍出现）；
3. 按单变量改一处，其余冻结（种子、步数、其它句不动），下次才好归因。

改完只跑免费正则复验；要不要再花 AI 钱由用户定。**规则层的缺口要报给用户**——例：空间层只有「谁在画框内」（按人判），没有视点归属、没有肢体归属两项，于是这类句子在判据下完全合法、拦不住。该补规则就提一条 item 给该层 yaml，别拿改稿代替补规则。
