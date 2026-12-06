# 直接改别人的 UI 图（不重搭）

用户给了现成工作流就**复制再改**，不要另搭一张。判据：重搭会丢掉他验证过的参数与子图结构，而且出问题时分不清是设计错还是重搭错；用户会直接问「你不能直接复制粘贴一个工作流然后基于它改吗」。

本文件的前提：图里已经是他跑通过的参数（UNET / LoRA / sigma / 步数 / 放大 / 分辨率），**只动接续相关的接线，参数一个不碰**。

## 一、从多段串流图裁出单段模板

串流图每段在画布上占一段横向区间（每段 = 一采子图实例 + 二采子图实例 + VHS + 取锚帧节点）。步骤：

1. 按 `pos[0]` 排序打印**非** `GetNode` / `SetNode` 的节点，找出段边界——靠「子图实例成对出现 + VHS」认，不要靠 id 相邻。
2. 保留 `pos[0] < 边界` 的节点，其余删除。
3. 删连线：两端任一端在被删集合里的整条丢掉。
4. 修残留引用：存活节点里 `inputs[i].link` 不在存活连线集合的置 `None`；`outputs[i].links` 同样过滤。
5. 自检三项全为 0 才算干净：悬空连线（端点不存在）、断开输入、被删节点残留引用。

`SetNode` / `GetNode` 是前端虚拟变量节点（一张五段图里能有 200+ 个），剪枝时不必逐个处理；交给转换器按名字回溯（`SetNode.widgets_values[0]` 是变量名，其 `inputs[0].link` 是源）。

多段图里还会有**只服务串流的汇总节点**（`ImageBatchMulti(n)` + `AudioConcat` 链）和**重复的输出节点**：单段模板里它们会因输入不足而卡预检，直接删掉，把保留下来的那个 VHS 接到本段子图的 IMAGE / AUDIO 输出上。

## 二、子图内部换节点（输出槽位对等时零改线）

先打印子图内部每个节点的 `inputs` / `outputs` / `link`，确认新旧节点**输出类型与顺序一致**再动手。例：`MiniMaxH3ReferenceToVideo` → `H3ContinuousStart` / `Continue` 的输出都是 `(CONDITIONING, LATENT)`，所以下游 `BasicGuider.conditioning` 与 `SamplerCustomAdvanced.latent_image` 两根线一根不用改，只改节点 `type`、`inputs` 名字、`widgets_values` 顺序。

新增一个子图输入（如 `previous_latent`）要三处同时做：

1. `sg["inputs"].append({"name","type"})`
2. 实例节点 `inputs` 追加同名同类型项
3. 子图内部建一条 `{"origin_id": -10, "origin_slot": <新槽位>, "target_id": <内部节点>, "target_slot": <该节点输入位>}` 的连线

漏第 3 步的症状是预检报「缺必填 previous_latent」——因为内部那根线没接上，子图输入白加了。

## 三、把子图内部结果暴露到顶层

子图只输出 IMAGE / AUDIO 时，内部 latent 在顶层拿不到（存不了盘也就续不了接）。加法：

1. `sg["outputs"].append({"name":"LATENT","type":"LATENT"})`
2. `sg["links"].append({"origin_id": <内部采样节点>, "origin_slot": 1, "target_id": -20, "target_slot": <新槽位>, "type": "LATENT"})`
3. 实例节点 `outputs` 追加同名同类型一项

`origin_slot` 要选 `denoised_output`（索引 1），不是 `output`（索引 0）——后者是采样中间态。

## 四、改 widget 值：`named` 给键序、`widgets_values` 给值

前端在 `widgets_values` 里会插入**伪 widget 的值**，它们不在节点 schema 里：`LoadImage` 的 `upload`、`RandomNoise` / `ReservedVRAMSetter` 的 `control_after_generate`。所以 `zip(schema_widget_names, widgets_values)` 会从伪 widget 那一格开始**整体错位**：实测 `ReservedVRAMSetter` 的 `auto_max_reserved` 拿到了字符串 `'randomize'`，提交报 `Failed to convert an input value to a FLOAT value`。

而 `widgets_values_named` 是**陈旧缓存**，不能无条件优先：它保留了正确的键序，但值是上一版。无条件信它会静默回退核心参数——实测被盖掉过 `LoadImage.image`（资产图）、`ResolutionSelector` 三件（画幅回 16:9）、`PrimitiveFloat.value`（段长回 12 秒），全部不报错。

正确规则是分开取：

```python
def resolve_widgets(wn, wv, named):
    wset = set(wn)
    # 键数相等 ⇒ named 的键序与 wv 一一对应，过滤伪 widget 后用 wv 的值
    if isinstance(named, dict) and named and len(named) == len(wv):
        return {k: v for k, v in zip(named.keys(), wv) if k in wset}
    # 键数不等 ⇒ 回退 schema 位置，named 只补位置映射盖不到的键
    out = {name: val for name, val in zip(wn, wv)}
    if isinstance(named, dict):
        out.update({k: v for k, v in named.items() if k not in out and k in wset})
    return out
```

这一条同时解决两个方向：`LoadImage`（1 个 schema 键 vs 2 个值）走位置分支取 `wv[0]`，`ReservedVRAMSetter`（6 键 6 值）走键序分支过滤掉 `control_after_generate`。

**改完必须 build 一次并打印生成的 API 输入逐项核对**，只看模板 JSON 里那一行会以为改好了——同一类坑一轮里能踩三次。

反过来的坑：换节点类型后，`widgets_values_named` 还是**旧节点留下的键**，会让新节点的 widget 预设全部失效（表现为预检「补默认值」把你要的 `context_frames=39` 补回 `22`）。换类型时先 `n.pop("widgets_values_named", None)`。

**节点 schema 中间插了新参数时，模板的 `widgets_values` 长度会短于当前 schema**，位置映射会把后面的值整体前移。`MinimaxH3LatentUpscaler3D` 实测新插了 `enable_temporal_chunking` 与 `force_unload` 两个 bool（夹在 `align` 与 `device` 之间），旧模板的 8 个值于是把 `'cuda'`/`'fp16'` 喂给这两个布尔——非空即真，于是**强制卸载被意外打开**，二采每步从 45 秒变 362–585 秒。这类节点在转换器里固定一张映射表，按当前 schema 索引取：

```
MinimaxH3LatentUpscaler3D:
  model_name=0, mode=1, mode.scale=2, align=3,
  enable_temporal_chunking=4, force_unload=5, device=6, precision=7
```

### 子图接口的 `origin_slot` 不是 `inputs` 下标

`-10` 的 `origin_slot` 是**槽位号**，不等于 `sg["inputs"]` 的下标。子图里只要有一个槽位被非接口消费者占用（典型：某个 `ToneCompensate` 的 `source` 直连 `-10.slot7` 但没在 `inputs` 里登记名字），后面所有接口就整体偏移一位——`slot8` 对应 `inputs[7]`。

拿 slot 号直接索引的两种写法都会静默错位：

| 写法 | 后果 |
|---|---|
| `sg_inputs[s]` | `clip` 接到 `LoadImage`（应为 `CLIPLoader`），预检报 `return_type_mismatch: clip, received_type(IMAGE) mismatch input_type(CLIP)` |
| `inst_ins[s]` | `ref_images.ref_image_8`（slot17）错接到 `ref_videos.ref_video_0` 的来源，图片槽吃到视频 |

正确做法是**按接口名匹配，不按位置**：先用 `linkIds` 反查出这是哪个接口，再用接口名去实例 `inputs` 里找同名项。

```python
iface_idx = next((i for i, x in enumerate(sg_inputs)
                  if lid in (x.get("linkIds") or [])), None)
iface_name = sg_inputs[iface_idx]["name"] if iface_idx is not None else None
hit = next((x for x in inst_ins if x.get("name") == iface_name), None)
top_link = hit.get("link") if hit else None
```

**实例 `widgets_values` 里成片的 `None` 不能拿来覆盖。** 子图实例的 `widgets_values` 长度等于接口数、大部分是 `None` 占位；无条件写回会把内部节点自己的 widget 清掉——`VHS_LoadVideo` 的 `video` / `skip_first_frames` 就是这样丢的，转出来的 API 里字段直接消失，而模板 JSON 里看得好好的。只在实例值**非 `None`** 时才覆盖，否则保留内部节点解析出来的值。

### 子图内部节点不能引用顶层节点

子图内部的节点把输入接到一个**子图之外**的节点 id 时，执行期拿到的是 `None`，**不报错**。症状取决于消费者：`ToneCompensate` 的 `compensate()` 在 `source is None` 时直接 `return target`，日志一行不打；`AddGuide.image` 是 optional，拿到 `None` 就只是不加 keyframe，画面看起来还正常（因为参考视频仍在线）。

**判据**：需要「上一段末帧 / 上一段成片」这类输入时，把 `LoadImage` / `VHS_LoadVideo` **放进子图内部**，通过子图接口暴露文件名参数，而不是让子图去指顶层那个 loader。

```
子图内：VHS_LoadVideo → AddGuide.image / ToneCompensate.source
顶层：  同一张图可以被别的节点用，但子图那两个消费者不直接引用它
```

### 转换后必须做类型全检，不能只看字段在不在

`build()` 一次，遍历每个节点每个输入，把列表引用解析成来源的 `class_type`，与 `object_info[该类].output` 比对，不符就是槽位错位：

```python
for k, v in api.items():
    schema = {**oi[v["class_type"]]["input"].get("required", {}),
              **oi[v["class_type"]]["input"].get("optional", {})}
    for ik, iv in v["inputs"].items():
        if isinstance(iv, list) and str(iv[0]) in api:
            want = schema.get(ik)
            got = oi[api[str(iv[0])]["class_type"]].get("output") or []
            if want and isinstance(want[0], str) and want[0] not in got and "*" not in got:
                print("类型不匹配", k, v["class_type"], ik, want[0], got)
```

**证明「转出来的 API 与手工那发等价」用逐帧 PSNR**：同参数各跑一次，解码后逐帧算 PSNR，中位 ≥60 dB（实际报 99）= 完全一致；只对首帧或只看文件大小不算验证。

## 五、动态子参数节点要硬映射

`COMFY_DYNAMICCOMBO_V3`（如 `MinimaxH3LatentUpscaler3D` 的 `mode` / `mode.scale`）无法从 `object_info` 的顺序推出，硬按顺序会对错格：把 `"cuda"` 塞进 `enable_temporal_chunking`、`"fp16"` 塞进 `force_unload`。这类节点在转换器里放一张固定映射表（索引见上一节）。

`COMFY_AUTOGROW_V3`（`ref_images`、`ComfyMathExpression.values`）在 API 里以 `父名.子名` 形式出现，预检里只判「有没有子项」，别要求存在同名 `values` 键。

## 五之二、从零构造 UI 节点（模板里根本没有可抄的）

改别人的图是首选，但新链路里的节点常常在模板里一个都没有（二采的 upscaler / concat、latent 存盘、`Continue`），只能按 `object_info/<类名>` 现造。三处会错，都不报错。

**① 判 widget 还是 link 输入，`COMBO` 字符串类型也算 widget。**

```python
is_widget = (isinstance(t, list)                      # 内联候选列表
             or (isinstance(t, str) and (t in ("INT","FLOAT","STRING","BOOLEAN","COMBO")
                                         or "COMBO" in t)))  # COMBO / COMFY_DYNAMICCOMBO_V3
```

漏掉 `"COMBO" in t` 这半句，`MinimaxH3LatentUpscaler3D.model_name`（`COMBO`）与 `mode`（`COMFY_DYNAMICCOMBO_V3`）会被归成 link，`inputs` 里因此没有它们的位置，后面的 widget 值整体前移两格——正好撞上第四节里 `enable_temporal_chunking` / `force_unload` 吃字符串那个坑。

**② 同时给 `widgets_values`（数组）和 `widgets_values_named`（dict）。** 新前端按 dict 取键、不看顺序，正好绕开伪 widget 与动态子参数的位置问题；旧前端只看数组。两个都给，两种前端都认。

**③ widget 型参数不要连 link。** `SplitSigmas.step`、`BasicScheduler.steps` 这类是 widget，钉成 link 会得到一个越界槽位（`inputs` 数组里没有那一格）。改值写 `widgets_values`，不建 link。

### 校验：继承节点的「widget 转输入」会让越界误报

按 `len(node.inputs)` 判 slot 越界，对**从别人图里继承下来的节点**会误报：前端允许把 widget 提成输入，于是 `H3ContinuousStart` 这类节点的 `inputs` 数组比实际用到的 slot 少，而连线仍指向更高的 slot——原图能跑，你的校验器报一串「越界」。

判据：**报越界的位置若落在继承节点上，先比对原模板的同一条 link**（link id 与两端 slot 完全一致＝原样继承，合法）。只把「自己新加的 link」当错误，新加的才可能真接错（典型：把 widget 参数钉成 link）。

自检顺序：①每条 link 两端节点都存在；②只有新加的 link 查 slot 范围；③`widgets_values` 逐项打印，人眼对一遍 schema 名字与值——分辨率 / 步数 / 倍率这类值错位不报错，只在产物里体现。

## 六、首段 / 续段仍是两个文件

`H3ContinuousStart` 与 `H3ContinuousContinue` 是**两个不同节点类型**，`Continue` 必须有 `previous_latent`，没有可按段号切换的单一节点。所以：

- 驱动脚本按段号挑文件（第 1 段用 Start 版，第 2..N 段用 Continue 版），只改 `clip_index`。
- 要在界面里只留一张图，就把两条条件都放进去，用 `mode=2` 静音另一条：首段开 Start 静音 Continue，续段反过来。

## 七、删掉一条链（如二采）之后要补的三处

删节点的机械动作只是第一步；转换器、子图接口、输出节点各有一处会静默留下旧值。

1. **子图实例的悬空 link 会先把转换器炸掉。** 删顶层节点后，别的子图实例的 `inputs[i].link` / `outputs[i].links` 里仍留指向已删连线的 id，`build()` 直接抛 `KeyError: <link_id>`——不在预检里、栈顶在转换器的 `src_of_top`，读起来像「某个必填项缺了」，实际是残留引用。所以删完先跑一遍第一节第 4 步的悬空清理，再转 API。清理要**遍历所有子图定义**，不只顶层：子图内部的 `inputs[i].link` 同样会指向被删的顶层连线。

2. **经子图接口传进来的值会整段消失。** `BasicScheduler.steps` 原本接的是子图 input `shared_total_steps`（外部一个 `PrimitiveInt`），删掉那个 `PrimitiveInt` 后外部没 wire，转换器把这个字段整个删掉，服务端报 `required_input_missing: steps`。这类「原来是接口输入、现在没人喂」的 widget 要直接写成常量（`api["611:559"]["inputs"]["steps"] = 6`），并在模板 `widgets_values` 里同步——否则下次转换又丢。

3. **`VHS_VideoCombine` 的 `widgets_values` 是 dict，不是 list。** 它存 `{frame_rate, format, filename_prefix, crf, save_output, …}` 外加一个 `videopreview` 子字典（上一次运行留下的预览信息，含 `cos_url` / `fullpath` 之类）。按第四节的列表位置映射去读，拿到的是 `frame_rate` 这个**字符串字面量**，提交后出片参数全错（还照样 success）。转换器遇到 dict 形态按键取值，并丢掉 `videopreview`。

删完的自检：`build()` 一次，把「要保留的那条输出链」每个节点的输入打印出来，确认 `samples` / `sigmas` / `images` / `audio` 都指向真实存在的 id，再提交。

## 八、加节点 / 改接线：两个走错就静默失效的动作

### 7.1 `links` 元组是 `[link_id, origin_id, origin_slot, target_id, target_slot, type]`

「让另一个节点来喂这个输入」＝**改 origin**，写 `l[1]` / `l[2]`；写 `l[3]` / `l[4]` 改的是接收端，结果是把连线指向了自己，或什么也没发生。

```python
for l in links:
    if l[0] == link_id:
        l[1] = new_src_node   # origin_id
        l[2] = 0              # origin_slot
```

**这个错不报错。** 索引写错后 JSON 仍能解析、节点数、预检、提交全部通过，只是下游仍拿旧来源。所以改完必须**重新 dump 一遍，把每个消费方的 `inputs[x].link` 反查回来源节点打印出来**——看模板里「我改过了」不算验证。

同时要修**两端**：新来源节点的 `outputs[].links` 里加上这条 link id，旧来源节点的 `outputs[].links` 里删掉。只改 `links` 表不改端点数组，界面里那根线是悬空的（执行仍能跑，但人一打开就以为坏了）。

新增节点后 `last_node_id` / `last_link_id` 一并推到新值，否则前端下次保存时可能复用 id。

### 7.2 做实验就新增节点，不要改写已有的旁路节点

`mode=4` 的旁路节点不是死代码，是**留着的预设资产**（turbo / 第三方权重，随时可开）。把其中一个改成实验用的 LoRA，等于把那个预设覆盖掉——用户会直接问「是补新的不覆盖老的对吧」。

正确做法：**新节点 + 新 link**，把三处消费方的输入改接到新节点，原有旁路节点原封不动。

```
原：UNET(192) ─┬→ 725 / 800 / 804
新：UNET(192) ─→ 806(新) ─┬→ 725 / 800 / 804    原旁路链一根不动
```

新节点的 `inputs` 照抄同类现有节点：widget 型输入（`lora_name` / `strength_model`）带 `widget: {name: ...}` 且 `link: null`；只有 `model` 那种连接型输入带 link。

**判据**：改完后原来那些节点自己的 `mode` / `widgets_values` 应该与你动手前逐字节一致。

## 九、双链：一采链 + 二采链各自续接（两段已跑通）

目标：一采链管动作与音频连续，二采链管高清，两条各自读自己上一段的 latent，从而绕开「`Continue` 的锚行索引绑死 base 分辨率」。

```
一采  Continue(960×512, previous=clipA_{k-1}, context_frames=39) → 6 步 → SaveLatent(clipA_k)
                                                    ↓ 内部放大 ×1.5 → 1440×768
二采  Continue(1440×768, previous=clipB_{k-1}) → BasicGuider → 3 步 → SaveLatent(clipB_k)
收尾  StitchSavedChainV14(latent_prefix=clipB, luminance_match=True)
```

三条接线要点：

1. **把二采子图的 `guider` 输入改接到新 BasicGuider**（由二采自己的 `Continue` 供条件），否则它仍吃一采那份 base 分辨率条件，放大后照样崩。
2. 二采 `Continue` 的 `width/height` 必须 = 放大后尺寸，且要跟着基础分辨率联动改（写成两个 `PrimitiveInt` 就要自己记住同步）。
3. 两个 `SaveLatent` 用不同 `filename_prefix`（`h3dual/clipA` / `h3dual/clipB`），拼接只拼二采那条。

4. **放大倍率不是常量，是个「easy float」节点**。作者图里 `mode.scale` 接的是 `easy float`（如节点 283），值被改成 `1.0` 时二采等于没放大，而且**整条链照样报 success**。判据：跑完比 `clipA_*` 与 `clipB_*` 的文件大小，比值应约等于 `倍数²`（实测 1.5× → 4.6 MB vs 14.7 MB，比 3.2；两者一样大就是倍率没生效）。
5. **`LoadLatent.latent_path` 要的是目录，不是「目录+前缀」**。写成 `h3dual/clipA` 会报 `'h3dual/clipA' is neither a file nor a folder`。两条链必须分**两个子目录**（`h3dual/A/`、`h3dual/B/`），否则两边都落 `_00001`、互相当成上一段。改完路径记得**同步改驱动脚本的产物校验路径**，否则会误报 `- latent ✗`（实测过）。

状态：**已实测两段跑通**——四份 latent 成对落盘（`A/clipA_00001..2` 768×448 与 960×512 两档都跑过、`B/clipB_00001..2` 同倍数放大），`StitchSavedChainV14` 拼接 success。**`Continue` 的锚行索引与放大分辨率不冲突**，因为两条链各自用自己的 `Continue`（各自按自己的网格算锚）。代价：段数翻倍、二采走两份 latent 都要存盘。

【待复核】拼接只裁了 17 帧（`231 = 124 + 107`），而续段头上下文是 39 帧 ⇒ 多留 22 帧重复。怀疑 `SaveLatent` 没接 `head_context_frames`（拼接只能自己猜），修法：把 `Continue` 的第 3 个输出 `actual_head_context_frames` 接到 `SaveLatent.head_context_frames`（首段用 `Start` 无此输出，留空即可）。验证方式：拼接日志的帧数应降到 `段长 + (段长 − 39)`。
