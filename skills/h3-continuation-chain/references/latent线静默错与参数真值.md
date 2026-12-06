# latent 线的静默错、节点真值与耗时

> 进不了 SKILL.md（正文已超 100 KB 上限），先看这份。
> 所有结论都对照过模板 JSON 与服务日志；不是读文档推的。

## 零、五条静默错（不报错、出片成功、结果是错的）

1. **模板里有一批死节点**：`733` / `734` / `725` / `731` / `732` / `250` / `259` / `739` 的输出无人引用。在它们上面改 width / height / 段长 / prompt **完全不影响出片**。真实位置：段长 `801.seconds`、分辨率 `252`、提示词 `801.prompt`。改参数前先反查「谁引用了它的输出」，不要照文档写的旧节点号填。
2. **`801.seconds` 会被向上吸附**：节点内 `generation_length(round(sec×24))` 把帧数补到 `17k+5`。63 帧 → 73 帧，多出的帧没有参考视频可跟、模型自由发挥，且拼接帧数与 manifest 对不上。**末段不落网格时必须向用户提取舍（向下合规少时长 / 向上吸附多无参考帧），不许自己定**；用户默认要向下。
3. **提示词不许有默认值**：`--prompt` 不传就吃上一部片的文件名时，骨架机检只查固定句、照样通过（两版固定句逐字相同，差异只在 4 个占位），出片后才发现人景全错。必须显式传 ✅ 传前校验文件存在。凡「上一部片留下的默认值」（提示词 / seed / 项目路径）都属此类。
4. **latent 线永远不会有 `[H3-ref]`**：那行是 Hybrid 线（`H3ContinuousStart/Continue` 的 `reference_image`）插件补丁打的日志。latent 线走 `engine.py::_reference_conditioning` → 核心 `MiniMaxH3ReferenceToVideo`，不经过该补丁。拿它当判据会把**正确**任务判成「参考没生效」并劝你停。参考是否接上要静态查（见 §四）。
5. **切片必须保留音轨**：`split_ref.py` 用 `-an` 切段时，`VHS_LoadVideoPath` 每次从参考视频提音频都抛 `CalledProcessError ... -f f32le -`（有兜底但污染日志），且「原片音轨」路线要到拼接才发现无音可贴。转 24 fps 那步也要 `-c:a copy`。

另两条不属模板、但同样静默：

- **开工顺序**：先建正式项目目录（`projects\<片子>\00_文本 / 01_参考 / 02_镜头\S0N / 03_成片`）再动素材；scratch 只允许做机制探测，那儿的产物不计交付，要按正式路径重做一遍。
- **中文路径**：项目名按规则是中文，`ffprobe` / `ffmpeg` 收到**绝对**路径会报 `Illegal byte sequence`（相对路径正常）。脚本一律从 `视频生成\` 根用相对路径调；`stitch.py --segs` 给相对路径时会解析到 ComfyUI `output\`，段文件要用 `--dir <段目录>` + 纯文件名。

## 一、活链（只有这些参与出片）

```
192 UNETLoader(ref2va_pruned_int8)   36 VAELoader(video fp16)   37 VAELoader(audio fp32)
 38 CLIPLoader(qwen3vl_32b_minimax_h3_nvfp4_awq, type=minimax)
803 KSamplerSelect(euler)   804 BasicScheduler(beta / steps=6)
252 ResolutionSelector(画幅 / megapixels / multiple)
      └─→ 800 H3ChainSettings(handoff_mode=latent, drift_arrest, session_name)
               └─→ 801 H3RenderSegment ─→ 805 SaveVideo
参考输入：51 → 801.images.image_0(<Picture 1>)   49 → 801.images.image_1(<Picture 2>)
         27 VHS_LoadVideoPath → 801.videos.video_0(<Video 1>)
         802 H3LoadSession → 801.chain_state（仅续段）
```

历史文档里的 `574` / `578` / `602` / `604` / `557` / `559` / `738` 全是已归档 pixel 路线（`ref2va_续段_验证`）的节点号，现行模板里**没有**。

## 二、死链名单

| 节点 | 本来给谁用 | 现状 |
|---|---|---|
| `733 H3ContinuousStart` + `734 BasicGuider` | 旧 Hybrid 首段 | `733` 只被 `734` 引用，`734` 输出无人引用 |
| `250 ComfyMathExpression` + `259 PrimitiveFloat` | 给 `733.length` 算帧数 | 同上；真实段长在 `801.seconds` |
| `731` / `732 PrimitiveInt` | 给 `733.width/height` | 同上；真实分辨率在 `252` |
| `725 ReservedVRAMSetter` | 给 `734.model` | 同上 |
| `739 LoadImage`（`seg1_last_from_output.png`） | 单帧锚残留 | 悬空 |
| `263 Text` | 喂 `733.prompt` 与 `801.prompt` | **不是死节点**：UI 路径真正用它，里面存的是上一部片的旧词——界面点运行会跑旧提示词，API 路径由 `build_api` 覆盖成字符串 |

## 三、参数真值表

| 项 | 节点 | 值 / 填法 | 动了会怎样 |
|---|---|---|---|
| 模型 | `192` | `minimax_h3_ref2va_pruned_int8_convrot` | 换非 ref2va 权重 → `ref_videos` 不生效，动作不跟源片 |
| VAE | `36` / `37` | video fp16 / audio fp32 | 音 VAE 缺 → 无音轨 |
| CLIP | `38` | `qwen3vl_32b_…`，`type=minimax` | 换编码器 → `<Picture N>` 编号全乱 |
| 采样器 / 调度器 / 步数 | `803` / `804` | `euler` / `beta` / **6** | dpm 系动作发飘；normal 偏软；<6 幅度塌 |
| 交接机制 | `800.handoff_mode` | `latent` | 换 `pixel` → 每段多一次 VAE 往返且必漂 |
| 锚长 | `801.handoff_seconds` | `0.924`（22 帧；合法档只有 5/22/39/56） | 改短 → 接缝停滞 3–5 帧 |
| 漂移抑制 | `800.drift_arrest` | `0.5`（**无文档判据**；实测 7 次交接后接缝帧差 1.06→2.20，长片会露） | — |
| 段长 | `801.seconds` | 目标帧数 ÷ 24，**向上吸附网格** | 非网格值被静默改写 |
| 会话名 | `800.session_name` + `802.session_name` | 必须同名 | 不同名 → 段 2 读不到段 1，完全断链 |
| 参考图缩放 | `800/801.ref_image_size` | `match` | `disabled` → 拉伸变形 |
| 输出前缀 | `805.filename_prefix` | 不含 `/` | 落子目录，`collect.py` 扫不到 |

## 四、验证参考真的接上了（不靠日志）

```python
import sys; sys.path.insert(0, 'tools')
import run_latent as R
R.ASPECT = '16:9 (Widescreen)'
api = R.build_api(frames, ref_mp4, session, prefix, prompt_text, first=True)
# 必项看到：801.images.image_0 → 51，801.images.image_1 → 49，801.videos.video_0 → 27
```

`51.image` / `49.image` 是写死的固定文件名（`char_ref_3view.png` / `scene_ref.png`），靠 `sync_refs()` 从 `01_参考\角色|场景\` 复制进 `ComfyUI\input\`。**同步失效不报错，只会静默沿用上一部片的人和景**——所以要比 sha256，且 dry-run 也必须报「将用哪张图」。

## 五、段数与成片帧数只能实测

规则文件里的三套公式互斥且都不对（`ceil(源时长/8)`、`abs(段数×每段帧 − 源帧)`、`L+(N−1)(L−22)`），共同错在忽略「每段只前进 `L−22`」与「末段被源片长度截断」。
**唯一可信的是 `split_ref.py` 实测**：逐段 ffprobe 累加 `eff_frames`，成片帧数恒等于源片帧数（只要末段还够掐 22 帧）。按 `段数×每段帧` 选段会选到 22 段×22 帧、只出 0.92 秒。

## 六、耗时模型（960×512 / 6 步实测）

| 项 | 值 |
|---|---|
| 续段 | ≈ `5.0 × F − 55` 秒（F = 段帧数） |
| 首段 | 续段 − 32 秒 |
| 每段固定开销 | ≈ 107 秒（初始化 +22 帧锚编码 +解码存盘）；首段 ≈ 75 秒 |
| 采样 | 6 步 × 48 秒/步 = 288 秒（90 帧） |

实测：90 帧 395/363、73 帧 310/260、56 帧 221 秒；8 段×90+末段56 合计 2956.5 秒（估算式给 2954）。

**短段更贵**：90 帧续段 139 秒/成片秒、56 帧续段 156 秒/成片秒——固定开销摊不开。要省时间应加长段长，不是缩短（但 ref2va 实测上限 124 帧）。

## 七、验收数值（可机器查）

- 成片帧数 = `Σ(段长) − 22×(段数−1)`，必须与 manifest 的 `eff_frames` 合计相等
- 接缝帧差 ≤ 邻域中位 ×1.3（实测长片会递增：1.06 → 2.20，警示而非门槛）
- 每段必须 `length % 17 == 5`；`801.seconds` 换算后必须等于切片帧数
