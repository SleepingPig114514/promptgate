# 技能备份清单

> 吸纳日期：2026-12-05
> 只备份 `.md`（规则文本）；GIF／图片是给人看的展示素材，工具用不到，不搬。
> 源路径里的 `{PROFILE}` = `C:\Users\12\AppData\Local\hermes\profiles\comfyui\skills`
> `{PROJECT}` = `D:\AI_agent_workspace\comfyUI\.agents\skills`

## 已吸纳（14 个技能 / 193 个 .md）

| 技能 | 源路径（相对） | 主要层级 | 状态 | .md |
|---|---|---|---|---|
| `h3-prompt-guide` | `{PROFILE}/h3-prompt-guide` | L0 语法 | 已实现 9 条；L2 音色7项 | 1 |
| `h3-prompt-writing` | `{PROFILE}/h3-prompt-writing` | L6 写法 / L4 镜头 | 部分（速度五件套在 check_universal） | 11 |
| `h3-realtime-toon-cgi` | `{PROJECT}/h3-realtime-toon-cgi` | L6 写法 | 已实现 5 条画风 | 6 |
| `ksr-director-plus` | `{PROFILE}/ksr-director-plus` | L1 演出 + L3 分镜 | 已实现 3＋4 条；`acting_craft` 余 12 条待实现 | 4 |
| `ksrsdv7` | `{PROFILE}/ksrsdv7` | L1 演出 + L2 配音 | 三律／台词构造律／对白三拍已进 L2 | 5 |
| `cinema-director` | `{PROFILE}/cinema-director` | L1 演出 + L3 分镜 | **待读**（20 节奏／29 调度图／03 声音） | 41 |
| `scene-tone-calibration` | `{PROFILE}/creative/scene-tone-calibration` | L1 演出 | **待读** | 1 |
| `fight-video-create` | `{PROFILE}/fight-video-create` | L1 演出（打戏专用） | 待实现；需授权码才能检索 | 22 |
| `screenplay-dialogue-derivation` | `{PROFILE}/screenplay-dialogue-derivation` | L2 配音 | **待读** | 3 |
| `cinematic-storyboard-design` | `{PROFILE}/cinematic-storyboard-design` | L3 分镜 | **待读** | 8 |
| `shot-storyboard-delivery` | `{PROFILE}/creative/shot-storyboard-delivery` | L3 分镜 | **待读** | 6 |
| `omni-video-ask` | `{PROFILE}/omni-video-ask` | 工具（看片） | 工具类，非机检 | 1 |
| `h3-continuation-chain` | `{PROFILE}/creative/h3-continuation-chain` | 工具（拼接验收） | 视拼接方式定 | 83 |
| `songwriting-and-ai-music` | `{PROFILE}/creative/songwriting-and-ai-music` | 工具（BGM） | 当前全片 No music，待用 | 1 |

## 未吸纳（明确剔除）

| 技能 | 剔除理由 |
|---|---|
| `comfyui-api-graphs` | 流程类：手写 API 图，现用画布手动跑 |
| `code-rendered-video-pipeline` | 流程类：逐帧渲染 |
| `short-drama` 全系（write/storyboard/image-prompts/video-prompts/edit/review/develop/assets/novel-analyze/produce） | 体系不同（短剧五文档）＋多属流程执行 |
| `ksrsdv7` 的平台部分 | 即梦四通道／2.5 字面执行／GEO 锁——Seedance 平台语法，H3 不用；其质量规则已归入 L1/L2 |
| `video-pipeline` | 产线入口，与工具层无关 |

## 更新规则

1. 新技能先跑 `python skill_intake.py <源目录>` 看结论
2. 判「值得嵌入」→ 把 `.md` 复制进 `skills/<技能名>/`，本表加一行
3. 判「已被覆盖」→ 不搬，在本表「未吸纳」记一行理由
4. 判「平台不适用」→ 只挑平台无关的质量规则，注明挑了哪几条
