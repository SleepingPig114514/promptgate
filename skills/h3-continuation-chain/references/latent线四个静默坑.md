# latent 线（`ref2va_latent续段_模板` = `H3RenderSegment`）的四个静默坑

> 2026-11-08 实跑一条 22.5 s 换人换景片验证过，全部「不报错、出片看似成功、结果是错的」。
> 适用：默认模板 `ref2va_latent续段_模板`（`H3RenderSegment` + `H3ChainSettings`），不是 Hybrid 二采线。

## 1. `--prompt` 不传就用上一部片的提示词

`run_latent.py` 里 `PROMPT_NAME` 指向一个硬默认的旧基线（文件名随版本推进而变，如 `prompt_A_官方六段_v14.txt`）。上一部片那份与本次**固定句逐字相同**，而机检 `check_skeleton()` 只查固定句清单（现 23 条）是否齐 → **必然通过**，日志只打文件名、不报警。

实测：不传 `--prompt` 时日志打 `提示词 prompt_A_官方六段_v13.txt`，缺句 0。而那份的【1】写着参考图上没有的配饰（`a pale jade pendant on a silver chain`）、【3】写的是亭子（`stone pavilion`）而非石门。

**判据**：提示词、seed、项目路径三者一律显式传，不吃默认值——与「参数不吃模板默认值」同一条原则。

## 2. `801.seconds` 是**向上**吸附，非网格的末段会多出帧

节点里 `length = generation_length(seconds_to_frames(seconds))`（`h3_continuous/nodes.py:290`），`generation_length` 只向上补到 `%17==5`（`common.py:90`）。63 帧 → `seconds=2.625` → **生成 73 帧**。

后果：①多的 10 帧没有源片参考动作，模型自由发挥；②`run_latent` 按 manifest 的 length 算 `--expect-frames`，与实际产物不符，`stitch.py` 判帧数不符。

**判据**：末段长度必须落 17k+5。不落就**问用户**取向——向下取网格值（成片变短、无无参考帧）还是照吸收（成片变长、尾部若干帧无参考）。这是内容失真 vs 时长不足的取舍，不是 agent 能替用户定的。

实测取舍（源 539 帧）：末段 56 → 成片 532 帧少 0.292 s；末段 63 → 实际 549 帧多 0.42 s 且尾 10 帧无参考。

## 3. `check_run.py` 的门 2 对本线必然报 FAIL

它找两样东西：
- `[H3-ref] reference_image -> minimax_refs`——由 `Herrgotts-H3-Infinite-Continuation-Suite` 对 `H3ContinuousStart/Continue` 打的补丁输出
- `MiniMaxH3FunControl`（骨架）

本线两样都不经过：`H3RenderSegment.images` → `engine.py:_reference_conditioning` → 核心 `MiniMaxH3ReferenceToVideo`（`comfy_extras/nodes_minimax_h3.py:297-310` 逐图 VAE encode → 第 363 行 `conditioning_set_values(cond, {"minimax_refs": ref_blocks})`）。

实测：首段提交后 `check_run.py --since 3m` 打 `[FAIL] 参考通道 minimax_refs`、`[FAIL] 骨架 control_video`，结论「先停下排查，不要等出片」；而同一刻服务日志 `[H3 Continuous] segment 1: 90 frames (3.75s)`、GPU 87%，出片换人换景全部成立。

**判据**：门 2 FAIL 不等于参考没生效。先查代码路径（参考图是否进 `minimax_refs`），再看 `output/h3_continuous/<session>/` 与出片画面。照字面停任务等于从正确结果上被劝走。

## 4. 中文**绝对**路径喂 ffprobe 必挂

同一文件：相对路径 `539` ✓；`C:/…中文…/x.mp4` → `Illegal byte sequence`；反斜杠绝对路径 → `No such file or directory`。

**判据**：`split_ref.py` 等脚本必须从子区根用相对路径调。文档里的绝对路径示例照抄会挂。

---

## 附：段数不能按公式算

三套规则给三个互不相同且都错的答案（源 539 帧）：

| 出处 | 算法 | 结果 |
|---|---|---|
| 规则 1a | `ceil(源时长/8)` | 3 段 → 实际只覆盖 328 帧（13.7 s） |
| 规则 1e | `|段数×每段帧 − 源帧|` 最小 | **22 段 × 22 帧** → 实际只出 22 帧（0.92 s） |
| 路线 §7.1 | `L = snap17k5((源帧+22×(N−1))/N)`，snap 取**不超过** | N=8 → 73 帧 → 覆盖 430 帧，不够 |

**唯一可靠的是 `split_ref.py` 的实测**：逐段 ffprobe、用 `eff_frames` 累加。成片帧数恒等于源片帧数（只要末段还够掐 22 帧），与段长/段数的选择无关。

## 附：跑完自动转存

`run_latent.py` 每段成功即 `shutil.copy2` 到 `<镜头>\<tier>秒档\segN.mp4`，不靠人工 collect。但有两个静默失效前提：`pick_out()` 返空、或文件不在 `output\` 根层 → 跳过复制，日志仍打 success。

**验看**成功行尾的 `→ segN.mp4` 还是 `转存失败`，别只看 `success`。

## 附：实测耗时（512×960 与 960×512 同档）

| 段 | 帧数 | 执行 |
|---|---|---|
| 首段 | 90 | 363 s |
| 续段 | 90 | 391–400 s |

续段比首段慢约 8–10%（带 22 帧 latent 锚）。每段另付 34–40 s 模型初始化税。
