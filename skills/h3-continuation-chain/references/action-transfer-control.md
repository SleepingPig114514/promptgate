# 动作迁移 / 换人换场景（照别人视频跳一支舞）

目标：拿一段现成视频当动作参考，换成自己的角色与场景重出一版。两条路线，先判再动手。

## 路线对照（判据先选，别两条一起试）

| | A：Fun ControlNet（骨架控制） | B：`ref_videos`（参考视频） |
|---|---|---|
| 动作还原 | 逐帧跟骨架，动作准 | 参考生成：动作大体像，**不保证逐拍对齐** |
| 换场景 | 干净——骨架里没有场景信息，场景全由图和文字给 | 原片场景、镜头、构图会渗进来，要在提示词里点名压 |
| 要下的权重 | `minimax_h3_fun_controlnet_union_pruned_int8_convrot` 2.14 GiB | 无，`ref2va` 已装 |
| 时长上限 | 骨架可逐段切着喂，无总量限制 | **参考视频总计 ≤15 s** ⇒ 只有开头几段吃得到 |
| 本机状态 | 节点齐全，没跑过 | 有模板，没喂过视频 |

**`ref_videos` 是换人的主路线，不是试探工具。** 社区成熟实现（逐段 vid2vid 换人、SAM3 + Ref2VA、Character-Swap-LoRA）都是「源片当 `ref_videos` + 一张定妆图当 `ref_images`」，没有一条提取骨架。源码层面的理由是：换人有**逐帧真值**，每段重新对位同一段源片就能把漂移钳在段内；骨架是先把这个真值丢成 4 px 线、再 VAE 压成 latent hint 的有损中转。

**验收口径是「接触/受力关系是否成立」（凿子是否真压进木料、木屑是否从刀口卷出）才走骨架。** 任务是「换成我的人」就走 `ref_videos`。

### 参考视频必须按段切——源码只吃前 N 帧

`nodes_minimax_h3.py` 里 `ref_videos` 的处理是：

```python
frames = _resize(video_frames, cw, ch, "disabled")
if frames.shape[0] > frame_count:
    frames = frames[:frame_count]      # 超过输出帧数就截断，只取前 N 帧
while n % 17 != 5:
    n -= 1                             # 再对齐 17k+5 网格
```

所以**给整段源片只有开头 N 帧生效，N = 该段的输出帧数**。15.5 秒源片配 192 帧输出，只有前 8 秒进模型，后 7.5 秒根本不存在——而日志里不会有任何提示。

**时长对应规则：每段的 `ref_video` = 该段在源片里的时间窗。** 分段计划先定，再按计划切：

| 段 | 输出帧数(17k+5) | 时长 | 源片时间窗 |
|---|---|---|---|
| 第 1 段 | 192 | 8.00 s | 0 – 8.00 s |
| 第 2 段 | 175 | 7.29 s | 8.00 – 15.29 s |

```bash
# 第 N 段切片起点 = 前 N−1 段帧数之和 ÷ 24
ffmpeg -y -ss 0    -t 8.00 -i 源片.mp4 -vf fps=24 -c:v libx264 -crf 16 seg1_ref.mp4
ffmpeg -y -ss 8.00 -t 7.35 -i 源片.mp4 -vf fps=24 -c:v libx264 -crf 16 seg2_ref.mp4
```

多给几帧无害（会被截断），**少给会缺动作**。每段同时切出同名音轨接 `ref_video_audios.ref_video_audio_0`（原声复用）。

**不要靠提示词补时长对应。** 参考视频已经被切到该段内容，模型看到的就是「这一段完整的参考」；在提示词里写「请参考源片第 8 秒开始」是多余信息。模型唯一不知道的是「这是同一支舞的第 2 段」——要不要写这句属于段间连贯的问题，**未实测**，先不写，跑通第 1 段再单独 A/B。

### 参考视频的代价：每步慢 6 倍

| 配置（544×960 / 124 帧） | 一采每步 |
|---|---|
| 只有参考图 | **13 s** |
| 参考图 + 192 帧参考视频 | **82 s** |

参考帧全部进 attention，输出却只有 124 帧，等于算力大半花在参考上。降速顺序：**按段切（先降到与输出等长）→ 降参考视频分辨率（不影响输出）→ 缩段长**。别指望把段长压到 5 秒以下。

### 一采带视频、二采不带——两套条件、两套提示词

同一个 `BasicGuider` 喂两个 `SamplerCustomAdvanced`，等于二采把 192 帧参考**再算一遍**（这正是「二采 guider 不要接挂过骨架的模型」的同一病根，换成视频参考同样成立）。

| 阶段 | 条件 | 提示词 |
|---|---|---|
| 一采 | `ref2va` + `ref_image_0` + `ref_video_0` + 音轨 | 声明契约：`<Picture 1>`=替换者、`<Video 1>`=源片与原表演者、`<Audio 1>`=复用音轨，再写保留项（时间轴/编舞/机位/构图/环境/光线/道具） |
| 二采 | **另建一份** `ref2va`，只给 `ref_image_0` | 修正式：只声明 `<Picture 1>`，写「原地精修、保持身份/姿态/运动/机位/环境/光线不变」 |

**二采提示词照搬一采是错的**：它引用了 `<Video 1>`，而二采没接那个参考，模型在找一个不存在的输入。可断言的检查——把提示词里所有 `<Picture N>` / `<Video N>` / `<Audio N>` 抽出来，与条件节点上实际接了的端口求差集，非空就拒绝提交（`run_shot.py` 的 `check_prompt_refs`）。只跑正例不算验证，**必须构造一个引用未接入参考的反例，确认它被拦下**。

## B：`ref_videos` 的真实语义

`MiniMaxH3ReferenceToVideo` 的参考口是四组自动增长口：`ref_images` ≤9、`ref_videos` ≤3、`ref_video_audios` ≤3、`ref_audios` ≤3，混合输入总计 **≤12 个文件**。

- `ref_videos` 收的是 **24 fps 的 IMAGE 帧批次**（不是文件路径）：`LoadVideo` → `GetVideoComponents` → `Video Slice`。每段 2–15 s，五帧以下直接报错；帧数会被往下裁到 `17k+5` 网格；超过目标 `length` 只取前段。
- 标签按类型分别从 1 编号：`<Picture i>` / `<Video k>` / `<Audio j>`，**同一段视频的音轨用 `<Audio j>`、标签排在对应 `<Video k>` 之前**。提示词里不点名等于白接。
- 视频在文本编码器里按 **2 fps 抽样带时间戳**喂进去；给了 `vae` 时才再编码成 ref latent 参与每个采样步（不给 vae 就只剩语义条件，动作信息基本丢失）。
- 它**没有** `previous_latent`，不能续接：要长片得换成 V1 节点的 `reference_image` 路线（见 `ref2va-native-reference.md`），或者用 latent 续接链 + 每段换文字描述动作。

### API 提交时这几个口的键名（Autogrow 展开后的实际形状）

`ref_images` 等在 `object_info` 里只显示为 `COMFY_AUTOGROW_V3`，真正的输入键是**带父名前缀的扁平串**，而且**下标从 0 开始**：

```python
"ref_images.ref_image_0": ["137", 0],
"ref_videos.ref_video_0": ["141", 0],          # GetVideoComponents.images
"ref_video_audios.ref_video_audio_0": ["141", 1],  # GetVideoComponents.audio
"ref_audios.ref_audio_0": ["<LoadAudio>", 0],
```

`GetVideoComponents` 的输出顺序是 `images / audio / fps / bit_depth / color_space`，音轨是第 1 个口。

### 现成参照实现就在本机，别自己拼

`ComfyUI/custom_nodes/ComfyArt/workflows/r2v-minimax-h3.api.json` 是 ComfyArt 自己用的 ref2va 图（17 个节点，直接就是 API 格式），它的配置就是官方认可的基准：

| 项 | 值 |
|---|---|
| 主干 | **`minimax_h3_ref2va_pruned_int8_convrot.safetensors`（纯 ref2va，不是 hybrid）** |
| 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`，`type=minimax` |
| 采样 | `res_multistep` + `simple` + **20 步** |
| 参考图入囗 | `ref_images.ref_image_0` ← `LoadImage` |
| 输出 | `CreateVideo(fps=24)` → `SaveVideo(format=auto)` |

ComfyArt 的 `motionGraph` 就是「人物图 → `ref_images` + 骨架 → `control_video`」这个组合，提示词只有一句：`The character from <Picture 1> performs exactly the body motion of the control pose video.`。要照搬的是这个**输入方式**；主干、步数、采样器按我们自己的参数档位来，不必连跑法一起抄。

### 解码落盘 latent 时 `latent_path` 要传目录

`H3ContinuousLoadLatent` 的 `latent_path` 是**文件或目录**，传目录时它自己找 `*_<clip_index 五位>.safetensors`：

```python
# 错：{"latent_path": "dance_r3/B/clipB", "clip_index": 1}   → FileNotFoundError
# 对：{"latent_path": "dance_r3/B", "clip_index": 1}          → 命中 clipB_00001
```

报错原文是 `h3_continuous: 'xxx' is neither a file nor a folder`。省解码版的 latent 解码链：`LoadLatent → LTXVSeparateAVLatent(0=video,1=audio) → VAEDecode/VAEDecodeAudio → CreateVideo(fps=24) → SaveVideo`，实测 192 帧解完约 80 秒。

## A：Fun ControlNet Union

| 环节 | 节点 | 备注 |
|---|---|---|
| 载权重 | `ModelPatchLoader` → `model_patches/…` | 输出 MODEL_PATCH |
| 应用 | `MiniMaxH3FunControlNetApply`（model + model_patch + vae + strength/start%/end% + control_video + mask + source_video） | `control_video` 与 `mask` 都给空则原样返回 model |
| 提骨架 | `SDPoseKeypointExtractor`（Pose）或 Canny / Depth / MoGe | 一个 Union 权重覆盖 Canny / Depth / HED / MLSD / Pose + inpaint |

行为要点：控制视频比目标**长则截前段、短则重复末帧**；`guidance_scale` 保持 **1.0**，只有控制漂移才把 `strength` 提到 1 以上。权重可叠在 `fl2va` 或 `ref2va` 主干上。

**这个节点没有 `control_type`。** `object_info` 里只有 `strength / start_percent / end_percent / control_video / mask / source_video`；`prepare_control_latent` 直接 `vae.encode(_fit_frames(control_video, ...))` 当 hint 用，`_fit_frames` 走 `common_upscale(..., "center")`（中心裁切）。所以「用的是 Pose 模式」这种说法不成立——控制类型完全由你喂的图内容决定，骨架图画成什么样就控成什么样。它同时意味着：**给竖版骨架就必须出竖版画幅**，横版会把竖版骨架的四肢裁掉，模型只收到躯干 → 动作看起来「冻结」（这是实测踩过的最大的一个坑）。

### 骨架素材先验四件事，不然参数全对也白跑

抽 0/4/8 秒三帧拼一排看：

| 项 | 合格 | 不合格的后果 |
|---|---|---|
| 背景与线条 | 黑底彩色 OpenPose 线 | 白底黑线可能被当成灰度/边缘图 |
| 关键点 | 头/肩/肘/腕/髖/膝/踝全在且有线 | 少了就等于这肢体没动作约束 |
| **腿长比例** | 接近真实人体 | 实测远景提取会把腿拉到躯干 ~3 倍、脚踝贴底边，模型也跟着画畸形比例 |
| **动作是否出画** | 举手、跳起的部位仍在画面内 | 源视频里手举出画，骨架就缺那段，模型只能猜；这个改参数救不了，只能换素材或补画 |

腿长失真来自提取器在全身远景下的关键点估计偏差，与 `stick_width` 等绘制参数无关；举手出画是源视频本身的构图限制。**两条都必须在提交前说清，不要等出片才归因。**

**`control_video`、`mask`、`source_video` 三者不是选一个，是拼起来一起喂的。** `prepare_control_latent` 把 `hint`（骨架）+ `visibility_latent`（蒙版）+ `masked_latent`（源画面）concat 进 `control_in_dim = 49`（`nodes_minimax_h3.py:470-476`）。所以「骨架推动作 + 蒙版保留场景像素」可以同时成立；真正的互斥只有一件事——**`control_video` 只有一个入口，Pose / Depth / Canny / Gray 八选一**。

场景要的图像级控制按强度排：语义参考（`qwen_reference_N`，最弱）< 结构控制（`control_video` 喂 Gray/Depth，占掉骨架口）< 像素保留（`mask` + `source_video`，可与骨架共存，但 mask 外原片的一切脏东西也会被保留——片头文字、打码光斑都会原样留下）。首帧锚（`first_frame`）介于两者之间：像素级锁第 0 帧构图，越往后越松，且不占 `control_video`。

**人和场景的空间关系属于镜头调度，不属于参考强度问题。** 骨架图上人在哪、多大、朝哪，生成时就照此落位——它已经承担了近半调度；纯文字调度是软的（模型给最保守构图）；要更硬只有 `first_frame` 或 Depth 两条，后者与骨架互斥。别把「关系对不上」当成参考图接错去修。

**版本必须选 2.0，不要拿 v1 省那 2 GiB。** 官方 model card 把 v1 标成 legacy 并明写「新用途优先用 2.0」；差别不在体积，在控制注入密度：

| | v1 int8 2.14 GiB | **2.0 int8 4.22 GiB** |
|---|---|---|
| 控制条件 | 5（Canny/Depth/HED/MLSD/Pose） | **8**（+ Scribble / Layout / Gray） |
| 控制注入层 | 50 层里 5 层（0/10/20/30/40） | **10 层**（0/5/…/45，官方称 tighter structural adherence） |
| inpaint 遮罩配方 | `pre_norm`（洞接近 −2，极暗） | **`post_norm`**（洞=0 中灰，融合干净） |

舞蹈是四肢交错、肢体互相遮挡的动作，5 个注入点容易丢「手从哪边过、腿交叉成什么角度」——多花 2 GiB 买的是这条。代价是每步比 v1 慢，本机无实测数【待实测】。

**下完必验身份**：2.0 的 `control_blocks` 索引是 **0–9**，v1 只有 0–4。读 safetensors 头数一遍即可，别靠文件名：

```python
import struct, json, re
hdr = json.loads(open(p,'rb').read(8) and None) if False else None  # 见下两行
with open(p,'rb') as f:
    n = struct.unpack('<Q', f.read(8))[0]; hdr = json.loads(f.read(n))
print(sorted({m.group(1) for k in hdr if (m:=re.search(r'control_blocks\.(\d+)\.', k))}))
```

## `model_patches` 目录必须挂进 ComfyUI，否则下完看不见

`extra_model_paths.yaml` 里没有 `model_patches` 这一行时，M 盘的权重不会被扫描：

```yaml
comfyui_m_drive:
    base_path: M:/comfyui
    # …
    model_patches: models/model_patches
```

该文件**只在启动时读一次**，加完必须重启服务。生效判据不是「文件在不在」，是 `ModelPatchLoader` 的 COMBO 选项里能看到它。

**路径别猜**：它在 `model_patches/` 下，`controlnet/…` 会 404。列清单用：

```
https://modelscope.cn/api/v1/models/<org>/<repo>/repo/files?Revision=master&Recursive=true
→ Data.Files[].Path / .Size
```

先列再拼 URL，比按名字猜子目录省一轮 404。

**Pose 提取的权重多数机器上已经存在**（图片子区那套），别急着下载：`models/checkpoints/sdpose_wholebody_fp16.safetensors`、`models/diffusion_models/rt_detr_v4-x-hgnet_fp16.safetensors`。判据是先 `ls` 再看缺什么。

## 本机节点/模板位置（0.41.3，缺件时按这张表核）

| 东西 | 位置 |
|---|---|
| `MiniMaxH3ReferenceToVideo` / `MiniMaxH3FunControlNetApply` | `comfy_extras/nodes_minimax_h3.py`（`:243` / `:579`） |
| `ModelPatchLoader` | `comfy_extras/nodes_model_patch.py:247` |
| `LoadVideo` / `Video Slice` / `GetVideoComponents` | `comfy_extras/nodes_video.py:341 / 444 / 308` |
| `SDPoseKeypointExtractor` | `comfy_extras/nodes_sdpose.py:145` |
| 官方范例图 | `python_embeded/Lib/site-packages/comfyui_workflow_templates_json/templates/`：`video_minimax_h3_fun_controlnet_union.json`（示例输入就是 `dancer_field_pose.mp4`）、`video_minimax_h3_r2v.json`、`video_minimax_h3_multiframe_reference.json` |

`video_minimax_h3_r2v.json` 里的 MarkdownNote 直接给分辨率档位表（0.2 MP 608×352 … 0.98 MP 1344×768），比自己按 MP 反算快。

## 身份账：全身资产图不够用，先算脸有多少像素

0.5 MP 出 960×544，全身人物约 490 px 高、脸约 60 px。而 `ref_image_size=match` 会把 1920×1088 的全身资产图缩到生成像素面积（≈544 高）——参考里的脸只剩 **~50 px**，低于可辨识下限（100 px）⇒ 跳完一支舞，人已经不像。

| 解法 | 代价 |
|---|---|
| 补一张近景/胸像正脸图，与全身图**同时**喂（`ref_images` 有 9 个槽） | 需要用户补素材 |
| `ref_image_size=max`（2048 短边） | 参考 token 每一步都过，慢数倍 |

远景舞蹈镜头本身脸就小，别指望「全身图带身份」。这一条在给方案前就要说清，不能等出片才解释为什么不像。

## 时长与成本

- 单段 ≤15 s（362 帧），本机实测安全边界 294 帧（12 s）；跳舞这类全身动作片按 124–192 帧试。
- Fun Control 多一路控制分支，显存与耗时都高于同参数普通链，12 GB 卡按 0.5 MP 走，别先上 1.0 MP（已实测 3.3 倍时间换 2.1 倍像素）。
- **片长由用户给的素材决定，不由链路能力决定。** 用户递来一段 15 秒参考视频并说「换个人」＝ 一条 15 秒片（362 帧，单段，续接链一次都用不上）。不要因为链路支持无限续接就把它规划成 60 秒、循环多段、或讨论「后面几段怎么延展」——那是把工具能力当成任务规模，用户会当场判成幻觉。素材本身超出单段上限时才谈分段，段数按素材长度算。
- 需要分段时，接缝与动作衔接按续接链那套处理。

## 提示词：舞蹈要写拍点与因果链

只写「跳一支舞」模型会给最保守的一个姿势（远景实测活跃像素面积可低到 1%）。必须写：起势 → 重心转移 → 发力 → 接触/落地 → 收势，并给段内时间演进（`initially / then / as… / at the moment of / finally`）。

- 人来自 `<Picture 1>`：`<Subject 1> is the woman in <Picture 1>`，否则长相不对。
- 动作来自 `<Video 1>`：明写「follows the movement of `<Video 1>`」，再逐拍描述；**不要用「循环 / 回到起点」**（会做成周期循环）。
- 场景单独一句：点名地点、光线、地面材质——这是骨架路线换场景的唯一入口。
- 音乐：用原曲走 `ref_audios`（≤15 s、版权自查），或 `non_diegetic_music` 写死 BPM；两条不能混。舞蹈踩点靠这条决定成败。

## 提示词是三段结构，`retention_analysis` 不是可选引导语

H3 的提示词不是自由文本，是**通道分配表**。文字权重高于图片：写成形容词串，参考就被文字压掉。固定三段：

```
subject_definitions:
<Picture 1> is the performer: <具体可见特征：发色长度/瞳色/衣料质感与颜色/腰带/鞋>
<Picture 2> is the environment: <满月/山脊方位/水面反射/建筑与灯/近岸植物>
<Video 1> is the source footage: the dance performance, its timing, choreography and camera movement.

retention_analysis:
<Picture 1>: attribute_transfer — identity and outfit.
<Picture 2>: environment_transfer — background becomes the moonlit lakeside.
<Video 1>: fully_preserved — timeline, choreography and camera.
```

| 段 | 性质 | 能否省 |
|---|---|---|
| `subject_definitions` | 每份参考的内容描述 | 不能 |
| **`retention_analysis`** | **通道声明：每张图参与哪种转移** | **不能** |
| `summary` 里的 `Preserve … exactly` / `Keep … unchanged` | 行为引导 | 可省（用户要求「不加引导」时删这段） |

三个 transfer 词：`attribute_transfer`（身份/外观搬到被替换主体）、`environment_transfer`（变成背景）、`fully_preserved`（原生内容不动，用于源视频的动作与时间轴）。

**只留 `subject_definitions` 的后果**：场景图接线完全正确（`ref_image_1` 接上、`ref_image_size=match`），但模型把它当弱描述，背景退回自己的默认夜景——月亮、亭子、莲花全部不出现，且**不报任何错**。加回三行 `retention_analysis` 就正常。这一节属于**通道声明**，不是「保持/不要改变」那类引导语；按「不加引导」去删它，删掉的是功能不是措辞。

**编号只声明实际接入的。** `<Picture N>` 的 N = `ref_images` 槽位接入顺序（1 起算），`<Video k>` 同理。写了没接的编号，模型去找一个不存在的参考，轻则空转、重则挤掉已有的参考。

**续段加 airlock**（在两段之后追加）：声明开头接在继承帧上、同样的手/构图/光，一个节拍内只做真实微动（呼吸、重心微移、布料飘动），**之后**才推进动作。没有 airlock，模型会重掷构图来调和矛盾，接缝帧差成倍上涨。airlock 只写「接着帧、先微动」，不写「保持什么不变」。

## 最小验证（先做这个，再谈补材料）

一条 5 秒素材，验三件事：

1. 骨架关键点是否跟着走（骨架与成片并排看）；
2. 人是否还是那个人（近景正脸是否可辨）；
3. 场景是否干净、不渗原片。

顺序：先跑 B（零下载）回答「参考视频跟不跟」，再决定是否为 A 下 2.14 GiB 权重——不要反过来先用权重堆出一条没验证过控制力的链。
