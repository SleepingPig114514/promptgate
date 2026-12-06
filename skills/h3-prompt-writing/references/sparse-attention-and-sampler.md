# 稀疏注意力与采样层（H3）

配合 SKILL.md「渲染层伪影先分流」。这里只写 `BlockSparseAttention` 的真实语义、参数表与实测结论，**不写提示词句式**。

## 一、稀疏掉的是哪一部分注意力

`comfy/ldm/minimax/model.py` 的 `PackedLayout` 把序列按固定顺序打包：

```
text → cond / ref_img / ref_audio → 目标 audio → video
```

所有非 video 行都在前缀，video 在最后。`comfy_extras/nodes_sparse_attention.py` 的 `sinks()` 把「video 段之前的全部行」登记为 sink 块：

```python
video = next(((a, b) for a, b, kind in layout.segments if kind == "video"))
blocks = (0, (video[0] + BLOCK_SIZE - 1) // BLOCK_SIZE)   # 前缀块跨全长
```

| 行来源 | 会不会被稀疏 |
|---|---|
| text | 否（sink，精确） |
| **参考图 `ref_img`** | **否（sink，精确）** |
| 参考音频 / 目标音频 | 否（sink）；`exact_kv_and_rows` 时目标音频的 query 行也走 dense |
| **video（目标视频）** | **是** |

**所以：`sink_conditioning=exact_kv` 时参考图从来没少看**，稀疏只在 video token 之间挑 key 块。想削弱参考注入只能用 `sink_conditioning=off`（前缀不再登记为 sink），不是调 `start_percent`。

`BLOCK_SIZE = 64`。960 宽时一行约 120 token（960/8），一个块横跨半行以上 → 块边界落成**很宽**的竖带，不会是几像素的细条纹。细条纹不要赖它。

## 二、参数表（`BlockSparseAttention`）

| 参数 | 默认 | 作用 | 改错的症状 |
|---|---|---|---|
| `selection` | sol-attn | 方法；`sla` 需配套训练过的权重，`vsa` 需 FastH3 权重 | 用错方法 → 画面结构崩 |
| `tau`（sol-attn） | 1.3 | 越高越稀疏（1.0 留约 16% 块，2.0 约 2.7%） | 过高 → 结构丢失；过低 → 变相 dense、变慢 |
| `start_percent` / `end_percent` | 0.2 / 1.0 | 稀疏生效的步数窗口 | **改到 1.0（全程 dense）会让 2D 风格明显变弱** |
| `dense_blocks` | 空 | 指定 transformer 层强制 dense，如 `0,1,2` | 写法错 → 该层静默不生效 |
| `min_tokens` | 12288 | 序列短于此保持 dense | 小分辨率短片会被这条直接放行成 dense |
| `extra_tokens` | 256 | 每块额外看的 token，越小越稀疏 | 调 0 易崩细节 |
| `sink_conditioning` | `exact_kv_and_rows` | `exact_kv` 只保前缀；`off` 连前缀都不保 | `off` → 参考/文字影响变弱、身份漂移 |
| `verbose` | False | 逐 shape 打印「用了稀疏 / 为什么 dense」 | — （排障取证时打开） |

## 三、先判断这次到底走没走稀疏

序列长度 ≈ (宽/8) × (高/8) × (帧数/4)。例：960×544、124 帧 → 120×68×31 ≈ **252,960 token**，远大于 `min_tokens=12288` → 从 20% 步数起全程稀疏。

取证方式：把 `verbose` 打开，日志里会出现 `BlockSparseAttention: sparse (shape), sinks (a,b)/(c,d)` 或 dense 的理由；不靠推断。

## 四、实测结论

- **稀疏在保 2D，dense 在推 3D。** `start_percent` 0.2 → 0.7 → 1.0 后 2D 风格逐级变弱。机制：dense 让每个 query 看全部视频 token，全局混合把画面抹匀；稀疏把混合限制在局部，平涂与硬边保得住。
- **因此调 `start_percent` 不是修条痕的手段**，它控制的是「画面整体被抹匀的程度」。
- **不要把它当既有伪影的默认背锅对象。** 先按条纹宽度分流（窄 → 逐 token 量化漂移；宽 → 才轮到块边界），否则会花一整轮算力证明一个不成立的假设。
