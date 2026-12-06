# ref2va 出片：分辨率、续接机制与参数陷阱

ref2va latent 路线里与「画面清晰度」「段间接缝」相关的一切。**先用一采直出高分辨率，不要走二采。**

## 一、提清晰度：一采直出，二采路线已放弃

| 方案 | 段 1 | 段 2 | 合计 | 接缝 |
|---|---|---|---|---|
| 一采 512×960 | 260 s | 310 s | 570 s | 能接 |
| **一采 768×1344** | **455 s** | **550 s** | **1005 s** | **能接** |
| 二采 512→768×1440 | 596 s | 710 s | 1306 s | **接不上** |

二采的每成片秒成本是一采的 2.3 倍，且接缝不成立。根因见第三节。

## 二、latent 宽高必须都是偶数（硬约束）

H3 的 latent 是 2×2 一个 token。续段走 `_pin_latent` 把锚塞进当前画布，必须做 2×2 切分，奇数直接崩：

```
RuntimeError: shape '[1, 24, 7, 1, 40, 2, 22, 2]' is invalid for input of size 604800
             宽 80 ✓        高凑出 44（应 45）
```

- 720×1280 → latent **45**×80 → 高是奇数 → **首段能跑，续段必崩**
- 768×1344 → latent **48**×84 → 双偶 → 两段都能跑

**容易误判的地方**：首段 `801.chain_state` 不接，`_pin_latent` 根本不执行，奇数 latent 直接采样会正常出片。**看到首段成功就判定这个分辨率可用，是错的**——必须跑完段 2 才算验证通过。

因此 `252 ResolutionSelector` 的 `multiple` 必须 ≥ 32，**16 会出奇数**。

## 三、二采为什么救不回来：三个独立错点

### 错点 1：`manual_landing_tail_frames` 的语义和名字相反

tooltip 写 `desired pixel tail`，读起来像「取末尾 N 帧」，**实际实现是「丢弃末尾 N 帧」**：

```python
desired_end_exclusive = max(context_frames, previous_frame_count - desired_tail_frames)
```

73 帧、填 22 → 终点砍到第 51 帧，锚落在片段中段而不是结尾。

### 错点 2：`phase_aligned_extended` 会把起点坐偏

起点只允许落在 latent 下标 `%5==0`（0/5/10/15/20），凑不够 `context_frames` 就退到更早的 phase 0。叠加错点 1，起点和终点一起偏：

| 填值 | 实际取的源帧 | 实际上下文 | offsets 最大 |
|---|---|---|---|
| 34（默认） | `17..38` | 22 帧 | 18 |
| 22 | **`17..50`** | **34 帧（+12）** | **30** |
| **0** | **`51..72`** | 22 帧（+0） | 18 |

**只有填 0 才取到真正的末 22 帧。** 症状是「续段前 30 多帧和首段混在一起，之后才正常」——因为 `offsets` 到 30，目标段前 31 帧全被源帧钉住。这个症状能反推出参数填错了，比看日志快。

hybrid 的素材结尾常带冻结帧，默认丢 34 帧是对的；ref2va 的生成片段是连续动作，丢了就等于丢掉真正的末帧。**同一个参数在两种素材上含义相反**——照搬别处的默认值前先读实现。

### 错点 3：锚的尺寸必须等于目标画布尺寸

参数修对（`source frames 51..72`、`context extension +0`）后接缝仍只有 14.28 dB，比「故意取错成前段」的对照组 15.62 dB 还低。

二采的锚来自 512×960 的 latent（32×60），画布是放大后的 48×90——**两者不同尺寸，锚不生效**。一采直出 768×1344 时锚与画布都是 48×84，接上了。

**所以：锚机制本身是好的，坏的是尺寸错配。** 二采要靠锚就得让两采同尺寸，那样就失去二采的意义了。

## 四、接缝判据：PSNR 不能用于跨段比对

不同段的曝光、色温、构图都不同，「接上」和「没接上」的 PSNR 差不到 1.5 dB，且「取错成开头」的对照组反而更高。**PSNR 只能说明「两张图有多像」，不是接缝指标。**

可靠判据按优先级：
1. **日志里的 `source frames` 与 `offsets`** —— 参数对不对这里直接能看出来
2. **抽接缝前后各 4 帧拼成一条，肉眼判姿势是否连续**
3. 场景元素（月亮、灯笼、地平线）在跨接缝的连续帧里是否位置不动

## 五、参考图与画布比例不一致：加一句通用几何约束

场景参考图常是横版（如 1824×1024），画布是竖版（如 768×1344），比例差三倍以上。模型为了「塞满画布」会把横图压窄，正圆被压成椭圆。**这是采样随机性，不是确定性错误**——同分辨率不同片长会时好时坏，所以只能靠约束降概率，不能指望复现。

**约束句写在 `[reference generation]` 段末尾，独立一行，全片通用：**

```
[reference generation] Every element of <Subject 2> keeps the proportions and silhouette it has in <Picture 2>: round shapes stay circular, verticals stay vertical, horizontal lines stay level, and the scene is never anamorphically stretched or squashed to fit the target frame.
```

**为什么放这段**：`subject_definitions` 是定义「是什么」，`retention_analysis` 是「保留什么」，`detailed_description` 是「逐帧怎么演」，只有 `[reference generation]` 是讲规则的段落。几何约束是规则，语义最正。

**为什么不能提具体物体**：写成 `a round moon stays circular` 换个没有月亮的片子就误导模型去找月亮。只提几何关系（round shapes / verticals / horizontal lines），换任何任务都不用改。

**副作用**：模型为避免拉伸可能减少画面内容（元素向中间收、雾山不铺满）。这是正确取舍——宁可少给，也别给歪的。若背景变空，去掉 `every element` 调软。

这句要同时加进：骨架 `docs\提示词实例_动作迁移.md`、当前基线提示词、以及 `run_latent.py` 的 `SKELETON_CHECKS`（否则缺句不报警）。

## 六、脚本与目录纪律

**成熟入口不动，新功能另建脚本。** `run_latent.py` 是一采成熟入口，任何二采专用逻辑（`rewrite_tail`、`817` 的 `_p2` 前缀、首段/续段模板自动配对）都必须放到新脚本 `run_latent_2pass.py`。反向验证方法：grep 成熟脚本里有没有二采专有术语（`817`、`_p2`、`2采`），有就是混进去了。

**产物按 session 分层。** `tier_dir` 输出 `<N>秒档/<session>/seg1.mp4`，session 默认 `<tier>s_<HHMMSS>`。旧版 `tier_dir` 写死 `<N>秒档/`，导致每次测试都覆盖基线，只能靠 `_prev` 抢救。

**副作用**：`--session` 同时是 ComfyUI 的 session 名（`h3_continuous/<session>/` 存 tail latent），换 session = 换一条头尾链。测试时每次全新 session 不会误用旧 tail；正式多段必须同一个 session。续段用错 session 名会直接报 `no manifest in ...`。

**归档时分清 ref2va 和 hybrid。** `00_2采latent_*`、`2采续_*` 是 hybrid 的成熟模板，`ref2va_latent续段_2采_*` 才是 ref2va 的实验版。按文件名前缀 `*2采*` 批量归档会把 hybrid 一起卷走——先按节点类型分类（`grep H3RenderSegment` = ref2va，`grep H3Continuous` = hybrid）再动手。

## 七、耗时标定

| 度量 | 指数 | 说明 |
|---|---|---|
| 单步 | **0.84** | `单步耗时 ∝ 像素^0.84`（512×960 的 33 s → 768×1344 的 61.5 s） |
| 整段 | **0.71** | 固定开销不随像素涨，高分辨率下被摊薄 |

**段 2 每步比段 1 慢 28%**（455→550 整段，61.5→78 单步）。不是开头多付一次编码，而是 `_pin_latent` 把 22 帧锚塞进每一步的 cond。

`ResolutionSelector` 的公式是 `megapixels × 1024²`（不是 `×10⁶`），宽高各自 `round(值/multiple)×multiple`。9:16 的精确比例是 0.5625：

| megapixels | multiple | 结果 | latent | 比例偏差 | 续段 |
|---|---|---|---|---|---|
| 0.50 | 64 | 512×960 | 32×60 | **−5.19%** | 可用 |
| 0.87 | 16 | 720×1280 | 45×80 | 0.00% | **崩** |
| 0.90 | 64 | 704×1280 | 44×80 | −2.22% | 可用 |
| **1.00** | **64** | **768×1344** | **48×84** | **+1.58%** | **可用** |
| 1.15 | 64 | 832×1472 | 52×92 | +0.48% | 可用 |

**1440 高用 multiple=64 拿不到**（1440/64 = 22.5）。要 1440 只能降到 `multiple=32`（1.10 → 800×1440，latent 50×90）。

## 八、比例偏窄的实际代价

512×960 是 8:15（比 9:16 窄 5.19%），源片是 720×1280。同帧对比：

| | 512×960 | 768×1344 |
|---|---|---|
| 人物位置 | **明显偏左**，贴左边缘 | 居中 |
| 石灯笼（左侧小元素） | **完全没生成出来** | 清晰，有橙光 |
| 发丝 | 成束 | 单根可辨 |

**低成本下画面边缘的小元素会整个丢掉**，比例偏窄让边缘被裁掉的概率更高。

## 九、参数用法

```bash
# 512×960（默认）
python ../../tools/run_latent.py --tier 3 --project . --prompt "..."

# 768×1344
python ../../tools/run_latent.py --tier 3 --project . --prompt "..." \
       --megapixels 1.0 --multiple 64
```

`--megapixels` / `--multiple` 只覆盖 `252 ResolutionSelector` 的两个 widget，不动模板。

完整分数数据见 `视频生成\docs\参考\性能实测\分辨率耗时标定_20261109.md`。
