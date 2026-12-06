# 把 H3 续接链接到 ComfyArt 画布（2026-10-28 源码核对）

## 画布层能做什么、不能做什么

`src/comfy.ts` 里 `queuePrompt()` 就是**单个** `POST /prompt`，`waitForOutput()` 只轮询 `/history/{id}`。整条画布动作链是：按节点标题填值 → 随机化 seed → 映射模型路径 → 提交一次 → 轮询取结果 → 在画布上建形状。**没有重试、没有多段编排、没有中途再提交的入口。**

所以「自动循环」只有两个落点：

| 落点 | 做法 | 段数 | 是否要写代码 |
|---|---|---|---|
| 图内串流 | N 段硬连线，一次提交 | 写死 | 不用 |
| 节点内部循环 | 一个 Python 节点自己跑 N 段 | 参数可调 | 要（约 350–500 行）|
| 画布层 | —— | —— | **写不了，没有这个层** |

## 自定义工作流接入规则

| 项 | 规则 |
|---|---|
| 格式 | API 格式 `{节点id:{class_type,inputs,_meta}}`；带 `nodes`/`links` 的 UI 格式直接被拒 |
| 存哪 | `ComfyUI/user/default/comfyart/workflows/<feature>/`；内置的在 `custom_nodes/ComfyArt/workflows/`，两者物理隔离，**放文件不覆盖内置** |
| 生效 | 放文件只是「可用」，`install` 才 assign；`assign file=""` 退回内置；ComfyArt 从不删用户文件 |
| 必做 | 改了图要先 `custom_workflow action=check`，它逐条报缺哪个标记，改完再 `install` |

12 个 feature id：`generate edit style inpaint expand angles upscale cutout erase layers video animate`。video 需要 `@prompt @size`，可选 `@image @last @seconds`；animate 需要 `@image @prompt`。

## 标记 → 输入名（`src/customMarkers.ts` 硬编码）

| 标记 | 认哪个输入名 | 备注 |
|---|---|---|
| `@prompt` | `text` / `prompt` / `value` / `string` | 必须是节点上的字符串 widget |
| `@size` | 同时有 `width` 和 `height` 两个数字 | 没有这种节点就用 `@width` + `@height` 分开打 |
| `@seconds` | `value` / `seconds` / `duration` | 单位是秒不是帧 |
| `@count` | `value` / `batch_size` / `amount` | |
| `@image` | **必须是 LoadImage 类节点** | 自定义节点的 IMAGE 口拿不到，要 `LoadImage(@image) → 节点.image` |
| `@save` | 末端输出节点 | 有多个末端节点时必填 |

一个节点可以同时带多个标记（`@prompt @size @seconds`），所以循环节点的提示词/宽高/秒数可以直接做在它自己身上。

## 视频怎么出现在画布上

```ts
// comfy.ts
const items = [...(out.images ?? []), ...(out.videos ?? []), ...(out.gifs ?? []), ...(out.audio ?? [])]
```

ComfyArt 读 `history.outputs[@save 那个节点]`，把里面这些键合并，用 `viewUrl` 建一个 `video/mp4` 形状放到画布。三个前提缺一不可：`@save` 标对；文件落在 `output/`（画布要能通过 `/view` 读到）；那个节点**真的执行了**（被校验丢弃 = 历史里没它的输出 = 画布没画面）。

## ComfyArt 自带的视频链都是像素锚

`src/videoGraphs.ts`：

- `extendGraph`：`LoadVideo → GetVideoComponents → ImageFromBatch(batch_index=-1, length=1)` 取末帧当 `first_frame`，再 `AudioConcat(direction=after)` 拼回同一个视频。**一次调用 = 一次提交 = 延长一段。**
- `storyboardGraph`：每段同样取上一段末帧，`CreateVideo` + `Video Slice` 去头一帧，最后 `ConcatenateVideo` 一次提交出整片（`partial` 里给每段的单独存盘）。

结论：**「让 art agent 反复调 `extend_video`」零代码可用，但跑的是内置 i2v 像素锚、拿不到上一段 latent**，接缝会退回「段首停 2–3 帧、音频重启」那一档。要保住 latent 续接，必须自己出图（串流）或自己出节点（内部循环）。

另外：ComfyArt 每次运行随机化所有 `seed`/`noise_seed`，模型路径按子目录自动解析——不需要标记，也不能指望固定。故事板、视频延长、创意放大、移动物体、视频放大**永远用内置**，自定义不生效。
