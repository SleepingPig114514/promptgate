# ref2va 六段提示词（角色+动作双锁，已验证）

本机实测两样同时守住：**段内动作逐帧跟随参考视频**、**人物全程是参考图里的人**。
直接用，只改三处：`<Picture N>` 对应关系的措辞可省（编号由接线顺序决定），环境描述换成目标场景，环境音按片改。

**不可删的段落**：`retention_analysis`（角色能不能守住全靠它）。**不可用的词**：`sole` / `only` / `primary` 修饰参考本身。

```text
subject_definitions:
<Subject 1> is the dancer whose appearance comes from <Picture 1> and whose choreography, hand positions, body orientation, timing and camera movement come from <Video 1>. <Picture 1> is an appearance reference only and is not the first frame of the target video.
<Subject 2> is the environment in <Picture 2>.

summary:
[reference generation] The target video is one continuous take of <Subject 1> performing the choreography of <Video 1> inside <Subject 2>, replacing the performer and the setting. Reproduce 100% of the motion and camera work; adding, removing, advancing or delaying any limb movement is forbidden.

retention_analysis:
<Subject 1> (appears in [Shot 1]): fully_preserved - identity, face, hair, skin, costume and build come from <Picture 1> and must not change at any frame; the performer visible in <Video 1> is never used for appearance. Choreography, hand positions, body orientation, timing and camera movement come from <Video 1> and are retained frame for frame.
<Subject 2> (appears in [Shot 1]): fully_preserved - background, lighting and architecture come from <Picture 2>.

detailed_description:
[Shot 1] Fixed frontal full-body shot. <Subject 1> performs exactly the movement recorded in <Video 1>, beat for beat: every pose, hand position, body orientation and pause matches <Video 1> at the same moment. No motion is invented, extended or substituted. Framing and timing follow <Video 1>. The setting is <Subject 2>. No subtitles, titles, captions, logos, watermarks, UI elements, readable text or pseudo-text may appear anywhere in the frame; any watermark, player control or platform logo carried by the source clip must be erased and the area repainted to match the surrounding material.

overall_soundscape:
Quiet night ambience: still water, faint wind, distant insects, soft rustle of silk fabric.

non_diegetic_music:
N/A
```

## 每段负责什么（改之前先看这张表）

| 段落 | 管什么 | 删了的后果 |
|---|---|---|
| `subject_definitions` | 声明参考归属；**动作写进 `<Subject 1>` 的 whose 从句** | 动作挂到 `<Video 1>` → 段内自由发挥 |
| `summary` | 任务类型 + 强命令（100% / forbidden） | 撞弱化，动作容易糊 |
| `retention_analysis` | **逐条保留清单**，角色不换的唯一保障 | 段首 1–3 帧对，之后整套换源片角色 |
| `detailed_description` | 画面/镜头/文字规则 | 水印、字幕、播放器 UI 混进画面 |
| `overall_soundscape` | 环境音 | 可省，不影响画面 |
| `non_diegetic_music` | 配乐，无则 `N/A` | 一般填 `N/A`（配乐后期贴） |

## 一套全段通用

`<Video 1>` 接的切片由脚本每段替换，**文字一个字不改**。逐段改词会把「段间漂移」变成无法归因的变量。
