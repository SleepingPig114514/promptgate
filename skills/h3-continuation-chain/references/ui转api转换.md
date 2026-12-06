# UI 工作流 → API 提交

把 UI 格式（含 subgraph）转成可提交的 API，除了节点展开，还有两类**静默错**：不报错，但引用了不存在的节点或读错了格式。

## 坑 1：links 有两种落盘格式

`wf["links"]` 可能是：

- 数组：`[id, origin_id, origin_slot, target_id, target_slot, type]`
- 对象：`{"id":…, "origin_id":…, "origin_slot":…, "target_id":…, "target_slot":…}`

转换器若写死 `tl = {l[0]: l for l in wf["links"]}`，遇到对象格式直接 `KeyError: 0`。

**做法**：入口处归一化成数组视图，下游一律按数组索引读。

```python
tl = {}
for l in wf["links"]:
    if isinstance(l, list):
        tl[l[0]] = l
    else:
        tl[l["id"]] = [l["id"], l["origin_id"], l["origin_slot"],
                       l["target_id"], l["target_slot"], l.get("type")]
```

子图内部的 `sg["links"]` 一般仍是对象格式，保持原样读 `["origin_id"]`。

## 坑 2：子图内被旁路的节点

API 里没有 `mode` 概念。转换器通常把旁路节点直接跳过（不生成 API 节点），但**下游对它的引用仍指向它** → API 里出现指向不存在节点的连线，ComfyUI 报节点缺失或静默取空值。

**首段跑不了的典型症状**：模板里首段是「旁路 AddGuide + 旁路 ToneCompensate」，转换后 `BasicGuider.conditioning` 仍写 `["611:578", 0]`（那个节点没被生成）。

**做法**：旁路 = 输入直通输出，引用处要沿旁路回溯到非旁路节点。直通哪个输入**不能靠猜**，要按节点声明：

```python
BYPASS_PASS = {
    "MiniMaxH3AddGuide":       "positive",   # 输出就是正条件
    "MiniMaxH3ToneCompensate": "target",     # 输出就是待补偿的图像
}
```

没登记的节点按「同名输入 → 第一个有连线的输入」兜底，但那只是兜底：ToneCompensate 的 `source` 也可有连线，先取就会拿成参考帧而不是被补偿图像。

## 验证（必做，别只看没报错）

转换后遍历所有 `inputs` 里的 `[node, slot]` 引用，确认目标在 `api` 里：

```python
bad = {f"{k}.{kk}→{vv[0]}" for k, v in api.items() for kk, vv in v["inputs"].items()
       if isinstance(vv, list) and vv and isinstance(vv[0], str)
       and ":" in vv[0] and vv[0] not in api}
assert not bad
```

再跑两个场景对照：

| 场景 | 期望 |
|---|---|
| 首段（锚/补偿都旁路） | conditioning 直连生成节点；旁路节点不在 `api`；悬空 0 |
| 续段（都启用） | conditioning 经锚节点；两个节点都在 `api`；悬空 0 |

只测一种状态等于没测——旁路回溯是只在首段走的分支。

## 写回 UI：links 必须数组格式，且 id 不能撞

把补好的连线存回 `user/default/workflows/<名>` 时，**写坏了不报错，但人在 UI 里看到的是「一根线都没有」**——而 API 提交完全正常，两边脱节。

**铁律 1：顶层 `links` 必须是数组** `[id, origin_id, origin_slot, target_id, target_slot, type]`。存成对象格式时转换器能读（归一化后），但前端画不出任何连线。子图内 `sg["links"]` 可以是对象，顶层不行。

**铁律 2：新连线 id = `max(现有所有 link id) + 1`，不要信 `last_link_id`。** 那个字段会过期（例如写着 1209，实际最大已到 1249），照它递增会与历史连线撞号。

**撞号后果是整张图不渲染**，不是局部丢一条线：三条重复 id 就让整个模板显示为空线（和「文件损坏」看起来一模一样）。

## 写完的四道自检（缺一道就可能整图不渲染）

```python
from collections import Counter
ids = {l[0] for l in wf["links"]}
nodeids = {n["id"] for n in wf["nodes"]}

assert not [i for i, c in Counter(l[0] for l in wf["links"]).items() if c > 1]   # ① 无重复
assert not [l for l in wf["links"] if l[3] not in nodeids and l[3] >= 0]        # ② 无悬空

missing = [(n["id"], i["name"], i["link"]) for n in wf["nodes"]
           for i in (n.get("inputs") or [])
           if i.get("link") is not None and i["link"] not in ids]              # ③ 节点引用都存在
missing += [(n["id"], "out", x) for n in wf["nodes"]
            for o in (n.get("outputs") or []) for x in (o.get("links") or [])
            if x not in ids]
assert not missing

wf["last_link_id"] = max(ids)                                                   # ④ 收尾字段对齐
```

③ 常被漏：删了一条悬空 link 后，源节点的 `outputs[].links` 里还留着它的 id，一样让前端吐掉。

## 参数落在哪：先读模板，别照手册想当然

同一份参数手册里的 `length`，在不同模板里可能：

- 直接是生成节点的 widget
- 接在「秒 → 帧」换算表达式上（这时填的是**秒**，帧数由表达式吸附到合规网格）
- 由 `PrimitiveInt`/`GetNode` 间接传入

**做法**：转换后打印该字段在 API 里的值。如果它是 `["250", 1]` 这种引用，说明真正要填的是上游那个秒数节点——手册里必须写成「填秒」，否则按帧填会把长度放大 fps 倍。

## 改 widget 之前，先确认它有没有被连线覆盖

提示词、长度这类字段经常同时存在「widget 默认值」与「上游连线」。API 里看到 `"prompt": ["263", 0]` 就说明默认值完全不参与——**去改接受端的 `widgets_values` 不会生效任何东西**，包括把它改成新文案。

症状：模板里改了提示词、API 里也「保存成功」，但重转 API 后 `263.inputs.text` 还是旧文案；跑出来的片子跟改之前一模一样，很容易误判成「模型不听话」。

**做法**：改前先打印一次，定位真正的源头节点，改那个节点的 `widgets_values[0]`。改完重转 API，核对的是**上游节点里的字符数/关键词**，不是接受端的默认值。两边都同步写一份（源头为准、默认值兜底）最稳。

## 用已有模板克隆新链路：旁路旧链 + 预检门

把核心生成节点换掉时，**复制一份改，不覆盖可用模板**。旧链路整套 `mode=4` 旁路，不删——随时能切回。

旁路必须连带下游：只旁路生成节点，下游解码/拆包节点会悬空。实测漏掉 `LTXVSeparateAVLatent` 时预检报的是「缺必填 av_latent」，看着像参数问题，实际是它属于旧链、也该一起旁路。

**清理悬空引用一次到位**（三件事都要做，缺一个转换器就 `KeyError: <link_id>`）：

```python
live = {l[0] for l in wf["links"]}
wf["links"] = [l for l in wf["links"] if l[1] not in dead and l[3] not in dead]
live = {l[0] for l in wf["links"]}
for n in wf["nodes"]:
    for i in (n.get("inputs") or []):
        if i.get("link") is not None and i["link"] not in live:
            i["link"] = None          # ① 输入侧
    for o in (n.get("outputs") or []):
        o["links"] = [x for x in (o.get("links") or []) if x in live]   # ② 输出侧
```

`KeyError: <某个 link_id>`（报在 `src_of_top`）就是这一步没做全的签名。

**验收口只有一条：**

```
python tools/ui2api_h3.py <新模板.json> --print

  API 节点数 NN
  ✓ 预检通过
  已写 <...>_API.json
```

「预检不通过 + 缺必填 X」= 还有旧链节点悬空，回去继续旁路；不要绕过预检直接提交。预检通过后再逐条核对新节点的实际取值（尤其 `session_name`、`handoff_mode`、`handoff_seconds`、参考槽位指向的真实文件）。

**写完两处都要落**：`workflows/自制/<名>.json`（版本控制）与 `user/default/workflows/<名>`（UI 可见，**不带扩展名**）。两份 md5 必须一致，否则 UI 里打开的是旧版。

## 校验哈希用哪个算法

`sync_templates.py` 往 `workflows/README.md` 写的是 **sha256 前 12 位**。手工 `md5sum` 得到的值必然不同，**不要因此判定「模板被改过 / 版本漂移」**——先换成 `sha256sum | cut -c1-12` 再比。

另外 `--pull` 会**整表重写** README 的「节点数 / 依赖模型 / 哈希」三列，只按模板名回收「用途」列的人工描述。所以：人工只维护**用途**，其余三列交给脚本，手改会被覆盖。

## 反方向：从 `/object_info` 生成新节点块（API → UI）

要在现有 UI 模板里插一批新节点，不要手写 JSON——从服务端拉 schema 程序化生成：

```bash
curl -s --noproxy '*' http://127.0.0.1:8188/object_info/<NodeType>
```

### 分 widget 还是 link，只看 schema 不靠猜

| schema 特征 | 归入 |
|---|---|
| `type` 是 `COMBO`（列表）**且** `default` 存在 | **widget** |
| `type` 是 `COMBO` 但无默认值，或 `forceInput: true` | **link** |
| 基础类型（`INT`/`FLOAT`/`STRING`）在 `required` 里 | 默认 widget，除非 `forceInput` |

首版误判就是把 `model_name` / `mode` 这类 COMBO 当成了 link，导致 UI 里出现一堆连不上东西的输入口。

### 赋值用 `widgets_values_named`（dict），不用数组

`widgets_values` 是裸数组，顺序错了不报错、参数静默错位。生成时另外写一份 dict：

```python
node["widgets_values"] = [v1, v2, v3]
node["widgets_values_named"] = {"model_name": v1, "mode": v2, "align": v3}
```

ComfyUI 认数组；dict 是给人/脚本回读用的，节点加参数时不用重排数组。

### 动态子 widget 不在 schema 的 inputs 里

`mode` 这类「父 widget 选的模式决定子控件」的节点（如 `mode = "scale by multiplier"` 后面跟一个 `1.5`），**子控件没有单独的 input 声明**，必须手工插在父 widget 紧随其后的位置。漏了就是「节点生成了、但倍率全是默认值」。

### 校验：`outputs` 要带 `slot_index`

新建节点写 `{"name", "type", "links": [], "slot_index": i}`，否则前端不认这个输出口，连线渲染不出来。

### 一个假阳性别去「修」：原模板的 widget 转输入

校验 link 的 slot 边界时会报 `H3ContinuousStart slot 7 越界`（`inputs` 只声明了 5 个）。这不是错——**原模板里 widget 被转成了输入口**，UI 允许 `target_slot` 超过声明的 `inputs` 数。照报错去删连线，会把本来能跑的模板改坏。

**做法**：校验时把原模板已知的越界节点列入白名单，只报新增节点的问题。

### 双份模板必须同步改

UI 版给人调参、`_API.json` 给 `run_latent.py` 提交。**改一边必须改另一边**，否则界面看到和脚本跑的不是同一个东西。md5 对不上的时候先确认是哪边落后，不是“两个版本不同步”就该互相覆盖。

### 写完 links[] 还要回写 inputs[].link（否则界面上一根线都没有）

只把连线 push 进顶层 `links[]`、不去改目标节点的 `inputs[i].link`，**文件能读、服务器 200、API 提交也正常**，但前端打开时那些输入口全是空接的（`clip` / `vae` / `audio_vae` 全断）。

症状很隐蔽：`/userdata/workflows/<名>` 返回 200，节点数和连线数都对，只有真正在 UI 里打开才看得出来。

```python
dn = next(x for x in nodes if x["id"] == target_uid)
if dst_slot < len(dn["inputs"]):
    dn["inputs"][dst_slot]["link"] = link_id     # ← 这一行最容易漏
links.append([link_id, src_uid, src_slot, target_uid, dst_slot, "IMAGE"])
```

### 被连线占用的 widget 位要填默认值占位

`widgets_values` 是位置数组，前端按 schema 顺序逐个取。如果某个 widget 被上游连线覆盖了，**不能直接写 `None`、不能把 `[id, slot]` 数组写进去**，要填 schema 默认值（COMBO 取首项）。否则数组长度比前端期望的短，后面所有控件集体错位或空白。

同理，API 里根本没写的可选 widget（如 `LoadImage.upload`）也要补默认值——长度对齐比内容重要。

### 转换后怎么验（三道，从弱到强）

| 做法 | 能证明什么 | 不能证明什么 |
|---|---|---|
| `/userdata/workflows/<urlencoded>` 返回 200 | 服务器能读到这个文件 | 前端能不能渲染、控件值对不对 |
| 反向往回 `ui2api` 再比参数 | 拓扑、连线数对不对 | widget 值大面积回读为 `None`，**不能拿它判定 widget 错位** |
| 与一张已知能跑的 UI 模板逐类对比 `widgets_values` 长度 | 控件顺序/长度对不对 | 需要手里有一张可用参考图 |

三都做不到时（比如本机浏览器起不来），就在交付说明里写明「未在 UI 里实开验证」，不要拿 200 当「已可用」。
