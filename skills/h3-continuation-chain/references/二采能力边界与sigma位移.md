# 二采的能力边界、sigma 位移与画质量化

## 一、二采（低 sigma 收尾）补不了结构

ref2va latent 二采的采样区间决定它能做什么：一采跑到 `SplitSigmas` 切点（实测起点 ≈0.276）后，二采只有 3–4 步，自由度只够把一采 latent 里**已有**的边缘整理硬，不可能新建结构。

实测（同一段、同 seed、同提示词，1440×768 二采）：

| 二采调法 | 边缘段长 | 短段占比 |
|---|---:|---:|
| 条件只有一张 Qwen 图（无 VAE ref 块） | 43.7 px | 21.5% |
| 加 ref 块（角色+场景+参考视频） | 45.6 px | 17.1% |
| ref 块 + 条件在目标分辨率重建 | 44.9 px | 16.9% |

三项差异都在噪声内，视觉逐像素几乎一致。**结论：二采的参数（ref 块、条件尺度、放大倍数）不是细腻度的杠杆。**

## 二、hybrid 的二采为什么能补细节：`MiniMaxH3SigmaShift`

hybrid 模板（`00_2采latent_*`）的模型链是：

```
UNETLoader(hybrid b25-49-int8)
  → ReservedVRAMSetter
  → MiniMaxH3SigmaShift   shift_video=12  shift_audio=3   ← 关键
  → LoraLoaderModelOnly(turbo_v4_step600, 1.0)
  → BasicGuider ×2 + BasicScheduler
```

`SigmaShift` 改的是噪声曲线映射。同 9 步、同在第 6 步切，shift=12 会把二采起点从 ≈0.276 推到 **≈0.8**——二采等于「把放大后的 latent 当初始值，在目标分辨率上重画一遍」，所以能出细节。没有这个节点时，二采只是收尾。

**判据**：对比两条链时，只看步数/分辨率/放大倍数会得出「参数完全一致」的错误结论；必须逐节点比**整条模型链**（UNET → VRAMSetter → SigmaShift → LoRA → guider/scheduler），并检查 `shift_video` 这类不在采样器上的旋钮。

**代价**：重画自由度越高，越容易跟一采漂开（构图推进、人物变大）。hybrid 靠 `H3ContinuousContinue.previous_latent` 把重画锚在本段 latent 上；若自家图只有 ref 条件（`MiniMaxH3ReferenceToVideo`，不含上一段 latent），就必须另外补锚 —— 用 `MiniMaxH3MotionContext`，`context_latent` 接**本段放大后**的 latent（跨分辨率会 shape mismatch），`conditioning` 接 ref 条件。

`RefineBlend(hold/blend)` 只锁段头若干帧，锁不住段中间的漂移。

## 三、画质量化口径（不靠形容词）

| 指标 | 算法 | 读法 |
|---|---|---|
| 边缘段长 | Canny(60,160) 连通域平均像素数 | 碎线 → 显著变短；参考图长线 ≈100 px，0.49 MP 生成 ≈40–50 px |
| 短段占比 | 段长 ≤6 px 的连通域比例 | 「一根根短碎线」的直接度量，肉眼感受最贴合 |
| Tenengrad | Sobel 梯度平方均值 | 结构能量；纯锐化抬不动它 |
| Laplacian 方差 | 二阶差分方差 | 锐度，但锐化/噪点也会抬高，不能单独用作细节证据 |

多产物对比务必**同帧同裁剪**：不同帧的差距可能完全不同（同一批产物在帧 24 差 2 倍、在帧 40 只差 7%）。取差距最大的帧做结论，同时报全片平均。

## 四、变量混淆：不同图之间不能归因步数

两张不同工作流的产物（不同条件节点、不同锚参数、不同总步数）之间比段长，差异里混了多个变量，**不能**归给步数。单变量结论只在同一张图内换一个旋钮时才成立。

## 五、停止一个正在跑的 ComfyUI 任务（三步都要做）

```bash
PID=$(curl -s --noproxy '*' http://127.0.0.1:8188/queue | python -c "import sys,json;d=json.load(sys.stdin);r=d.get('queue_running') or [];print(r[0][1] if r else '')")
curl -s --noproxy '*' -X POST http://127.0.0.1:8188/interrupt -H "Content-Type: application/json" -d '{}'
curl -s --noproxy '*' -X POST http://127.0.0.1:8188/queue -H "Content-Type: application/json" -d "{\"delete\":[\"$PID\"]}"
ps -ef | grep run_<脚本名> | grep -v grep | awk '{print $2}' | while read p; do kill -9 $p; done
```

- 只 kill 外层 wrapper 的 pid 杀不掉子进程：bash 包装层与真 python 进程是两个 pid，必须按命令行匹配再杀。
- 只 kill 脚本不 interrupt 服务，ComfyUI 会继续跑完整个 prompt。停完必须复查 `running: 0 pending: 0` 且进程数为 0。
- 后台脚本被杀会回 `exit 2304`，这是预期值，不是故障。

## 六、进度监控不要用阻塞 sleep

长任务用后台轮询把 `时间<TAB>running<TAB>N/M s/it` 追加进日志文件，再按需读；前台 `sleep` 等会白占一轮对话。日志里 `grep 最后一条进度` 会命中**上一个任务**的残行（tqdm 用 \r 刷新），判断新旧必须看时间戳或队列状态，不能只看进度数字。
