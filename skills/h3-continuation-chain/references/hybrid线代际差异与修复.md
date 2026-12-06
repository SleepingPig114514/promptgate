# Hybrid 线：脚本与模板的代际差异

> 适用：`tools/hybrid_2采/run_refimg.py` 报闸门拒绝，且看起来「参数都对、就是过不去」。
> 判断方法在最后一节，先看症状表。

## 一、典型症状 → 真因

| 闸门报错 | 真因 |
|---|---|
| `733 类型是 H3ContinuousStart，定版要求 H3ContinuousStartV14` | 脚本把 `PINNED_START` 钉在带版本号的旧代，而工作区模板全是**无版本号**的强通道版 |
| `qwen_reference_1 指向 None` / `该端口没有连线` | 脚本按旧代口名 `qwen_reference_N` 找端口；模板里只有单槽 **`reference_image`** |
| `一采与二采参考图不同源：['51',0] vs ['50',0]` | 校验在比**链接元组**而不是解出来的文件名；两条链各有一个 LoadImage，网内 id 必然不同 |
| `force_unload: 'fp16' ≠ False` / `temporal_chk: 'cuda' ≠ True` | 基线表按旧代节点键位读值，新代 schema 不同，读到隔壁 widget |
| `节点 901 不存在于 API` | 基线表检查骨架强度节点；骨架路线已废弃，模板无 901 |
| `采样模式必须给 --char 和 --pose` / `os.path.join(INPUT, None)` | `--pose` 是废弃骨架路线的遗留必填 |
| `这个模板是省解码版（无启用出片节点）` | 省解码是主链路设计（跑段只落 latent，最后 `--stitch`），不该判死 |
| `KeyError: 0` in `ui2api_h3.widget_names` | 模板里有 dict 型 `widgets_values` 的节点（如 `VHS_VideoCombine`）；转换器用 `wv[len(out)-1]` 按 int 索引 |

## 二、改法（只改项目副本，不动共享 `tools/`）

顺序是硬要求：**副本改通 → 出片验证 → 成功后再覆盖母版**。反过来直接改共享脚本，等于拿所有片做实验。

1. `PINNED_START` 对齐模板里 733 的真实 `type`（先读模板，不要照抄文档）
2. `REF_PORTS` 改成模板里真实存在的口名；单槽版只留 `{"char": "reference_image"}`
3. 参考图写入后**同源补齐**：遍历顶层与 `definitions.subgraphs[*].nodes`，把与源同值的 LoadImage 一并改写（子图内节点也要扫）
4. 基线表遇到「节点/键不存在」应**跳过**而不是判 FAIL——不同代模板参数不同，跳过 ≠ 放行；能读到的项仍照检
5. `--pose` 去掉必填，gate 里所有 `a.pose` 相关判断用 `if a.pose:` 包住
6. 省解码模板放行并打印「本段只落 latent，最后 `--stitch`」
7. 补充显式 `--aspect`（画幅档），否则不给 `--ref-video` 会掉进 9:16 默认，人以为在跑横版

## 三、判据（可机器查）

```bash
# 模板里到底有没有脚本要的口 / 节点
py -c "import json;d=json.load(open('<模板>.json',encoding='utf-8'));n=[x for x in d['nodes'] if x['id']==733][0];print(n['type']);print([i['name'] for i in n['inputs']])"
grep -c "qwen_reference" "<模板>.json"   # 0 = 旧代口名在这套模板里不存在
```

**判据一句话**：闸门报「口没有连线 / 节点不存在」时，第一动作是**去模板里把 733 的 inputs 打出来**，核脚本预期的口名在不在；在脚本里加兼容分支是错的方向，要改的是脚本对模板的假设。

## 四、别踩的两条

- 不要给省解码模板加解码节点（会废掉省解码的意义），出片走 `--stitch --latent-prefix <前缀>`
- `--stitch` 的 `latent_prefix` 用**实际落盘前缀**（如 `<shot>/B/clipB`），不是目录名；`filename_prefix` 不许带子目录，否则 `collect` 扫不到根层
