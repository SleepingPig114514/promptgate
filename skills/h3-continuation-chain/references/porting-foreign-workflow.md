# 把别人机器上跑通的工作流搬到本机

网上下载的 ComfyUI 工作流在别的机器能跑，不代表这台能跑。每次都按下面顺序走：**先盘点，再动手**；中途发现一项就补一项，会被反复的「点运行就报错」拖死。

## 一、四张对差表（动手前一次列完）

### 1. 节点类型

把 `nodes[].type` 与子图内部节点的 `type` 全收上来，和 `GET /object_info` 的键对差。子图实例的 `type` 是 UUID，按 `definitions.subgraphs[].id` 认出并展开后再对差。

```python
oi = json.load(urlopen("http://127.0.0.1:8188/object_info"))
missing = sorted(set(all_types) - set(oi))
```

`Note` / `MarkdownNote` / `Reroute` / `SetNode` / `GetNode` 也要查——它们也是要注册的节点。

### 2. 模型文件

对每个 loader 类节点（`UNETLoader` / `CLIPLoader` / `VAELoader` / `LoraLoaderModelOnly` / `UpscaleModelLoader` / 插件自己的 loader），拿它的 widget 值去对应 loader 的 COMBO 选项里找。**注意新式 `io.Combo` 的选项在 `[1]["options"]`，老式在 `[0]`**，按老式解析会误判「选项为空」。

### 3. 每个节点的 `mode`

`0` 激活、`2` mute、`4` bypass。图里有这个节点不等于它在起作用；读参数前先看 mode，否则会把 bypass 节点的值当成当前配置。

### 4. 输入资产

`LoadImage` / `VHS_LoadVideo` / `LoadAudio` 指向的大多是**作者本机的文件名**（`IMG_7704.JPG`、`9C355D58-….PNG`）。这些文件不会跟着 JSON 过来。先把用户的实际资产列出来，再决定哪些槽位启用。

## 二、缺包怎么补

### 2.0 先读 `aux_id` 定来源，不要靠搜

作者在导出时大多把节点来源写进了 `properties`。**这比搜节点名可靠一个量级**（节点类名往往搜不到，同名节点在多个包里都可能有）：

```python
for n in all_nodes:                      # 顶层 + 子图内部都要走
    pr = n.get("properties") or {}
    print(n["id"], n.get("type"), pr.get("aux_id"), pr.get("ver"))
```

`aux_id` 的三种形状：

| 形状 | 例子 | 怎么用 |
|---|---|---|
| 注册表 id | `veda-sparse-attention`、`crt-nodes`、`comfyui-image-oasis` | 直接当 Comfy Registry 包名 |
| `owner/repo` | `NikoDemon80/resolution-selector-live` | 直接拼 `codeload.github.com/<aux_id>` |
| `comfy-core` | 核心节点 | 缺了就升 ComfyUI |

`ver` 是导出时的提交哈希或版本号——装完可以对照 `git log` / `pyproject.toml` 确认是不是同一版。一张图常同时依赖 3–4 个不同作者的包，一次列全再开下。

### 2.1 主干模型可能藏在内层子图里

**扫 `nodes[]` 顶层扫不到 `UNETLoader` 不等于没有模型依赖。** 子图（`definitions.subgraphs[].nodes`）里常另建一个「Model Loading」子图，主干、VAE、CLIP 全在里面。只扫顶层会得出「不缺模型」的错结论，然后在采样阶段才发现模型名对不上。

子图里的 loader 名字往往属于**作者自己那套生态**（比如 8 步蒸馏专用主干 + 配套 LoRA），和本机现有权重不是同一个东西——看着「都是 MiniMax H3」就拿来替代，是移植里最容易犯的错。

### 2.2 下包

```bash
curl -sL "https://codeload.github.com/<owner>/<repo>/tar.gz/refs/heads/<branch>" -o p.tgz
```

- **先查 `default_branch`**：`curl -s api.github.com/repos/<owner>/<repo>`。`main`/`master` 混用直接 404；仓库改名/转移会返回 301。返回体 ≤2 KB 就是没下到，别拿去解包。
- 装完把 `requirements.txt` 里的依赖装进 `python_embeded`：`<...>\python_embeded\python.exe -m pip install <pkgs>`。
- 重启后查 `IMPORT FAILED` 清单。**端口 200 不等于节点齐**，缺依赖的包会静默不加载。
- 原包已从 GitHub 删除时，先在同一生态里找**移植版**（`grep -ri "ported from"`），按原类名补注册即可等价；不要自己重写一份行为不同的实现。

## 三、版本签名漂移

同一个节点在不同版本的包里，`widgets_values` 的**槽位顺序会变**，这是最难查的一类。典型表现：服务端报某个参数「类型错 / 越界 / 不在列表」，而那个值明明属于另一个参数。

- **旧下拉显示名 → 新 key**：存的是 `"Sol-Attn (adaptive tau)"`，本机只认 `sol-attn`，动态分支解析失败后整体错位一格。
- **动态子参数占不占槽位**：`tau` 在旧版是独立 widget（9 槽），新版是 `sol-attn` 分支的**动态子参数**（8 槽）。
- 判据：**服务端报哪个参数拿到了它的前一位的值，就能反推本机是几个槽**。把四条报错一起读，只看最后一条会误判。

## 四、可选优化节点：先旁路

`sageattention` 补丁、稀疏注意力、TE 加速、各种 cache —— 这些是**加速手段，不是片子能不能出的前提**。本机装不上或签名不兼容时直接 `mode=4`：

- 旁路后注意力回 dense，慢一点，但一定合法。
- 参数按本机槽位留对，将来要开时直接打开即可。
- 为了一个可选优化节点让用户反复手点重跑，不值得。

## 五、子图 → API 图

UI 格式（含 `definitions.subgraphs`）不能直接 `POST /prompt`。**不要手写展开器**：让它在界面里跑一次（跑挂也行），从服务端历史里取回已经展开的图。

```python
h = json.load(urlopen("http://127.0.0.1:8188/history?max_items=1"))
graph = list(h.values())[0]["prompt"][2]   # {node_id: {class_type, inputs}}
```

旁路节点按「透传」处理：下游引用改指它自己的上游，再 `del graph[nid]`。直接删会让下游悬空。

## 六、改完必须交差异台账

用户会要「除了我要的测试参数之外你还改了什么」。别口述，按三类出一张表：

| 类 | 含义 |
|---|---|
| **T** | 测试需求导致（段数 / 时长 / 分辨率 / 放大倍数 与随之而来的开关） |
| **C** | 内容替换（参考图位、提示词） |
| **X** | 其它改动 —— **逐条解释为什么非改不可** |

X 类越少越好。每一项 X 都要能指向一个具体原因（本机没装 X、版本签名不同、缺依赖），不能是「我觉得这样更好」。

对比脚本见 `scripts/diff_workflows.py`。

## 七、1:1 落地：先原样跑起来，再改

用户说「1 比 1 去建，建好了再改」时，它是**字面意思**。

**正确顺序：**

1. 把作者那份 UI 工作流**逐字节复制**进界面目录（`cmp -s 原 副本` 验一遍），不改一个节点。
2. 按 2.0 读出全部依赖并补齐：装包 + 下它写明的模型。
3. 重启，让新包注册（新装的节点不重启不会进 `object_info`，此时打开图会报缺节点——那不是图的问题）。
4. 跑通之后，才谈改造；每处改动先讲清、经用户点头。

**不许做的四件事**（都会把「移植」变成「重构」，用户会当场制止）：

| 错误动作 | 为什么不行 |
|---|---|
| 把主干换成本机现有的近亲模型 | 那套参数（步数、LoRA、分辨率）是配原主干调的，换完测的不是他的方案 |
| 改它的步数 | 同上；作者的 8 步档是给 8 步蒸馏主干配的 |
| 把缺的节点类型换成本机有的同类（如 `XxxLive` → `Xxx`） | widget 签名未必一致，静默错位比报错更难查 |
| 删掉「看起来是装饰」的节点 | 预览/计时类确实可删，但这该由用户决定，不是你替他判断 |

**缺的节点即使被旁路（`mode=4`）也仍然需要该节点类存在**——旁路只是不执行，前端渲染仍要实例化。所以「缺包就旁路」不成立：要么装包，要么删掉节点并把它两端的线直接接起来，而且这个删改必须先问。

## 八、判「他要的到底是哪份」

用户下载的工作流目录（如 `视频生成\工作流\`）是**他的素材区，只读**；改动版另存到工作流的自制目录，并保留原文件名可追溯。
