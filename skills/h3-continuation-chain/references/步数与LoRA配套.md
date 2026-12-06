# 步数与 turbo LoRA 的配套关系

> **换画风的风格 LoRA**（触发词、`LoraLoaderModelOnly` 接线、跨 FL2VA/Ref2VA 分区怎么验、为什么没有公司/监督词表）不在本文，看 `风格LoRA与触发词.md`。本文只管 turbo 与步数。

**一句话**：步数只在配套前提下有意义——挂 turbo 用 4–9 步，不挂 turbo 用基座 20 步；两者混搭的产物一律视为欠采样，不得用于质量对照或结论。

## 判据与查法

1. 官方 `UnifiedSampler` 默认 `steps = 20`（Turbo OFF）/ `4`（Turbo ON）——20 才是基座收敛点。
2. 开工前查图里有没有 `LoraLoaderModelOnly` 节点：字段为空＝基座裸跑。
3. 用服务器真值核对可用 LoRA：`curl -s --noproxy '*' http://127.0.0.1:8188/object_info/LoraLoader`，筛 `turbo` / `ref2v`。

## 配对表（M 盘 `models/loras/` 现有）

| 权重 | 该配的 turbo | 步数 |
|---|---|---|
| `minimax_h3_ref2va_pruned_int8_convrot` | `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16` | 4–9（两段采样要按总步数给，参考文献末节） |
| `minimax_h3_hybrid_fl2va_ref2va_b25-49-int8` | `minimax_h3_turbo_v4_step600_ema_pruned` | 9（6+3，hybrid 模板现役配置） |
| 基座裸跑（无 LoRA） | — | **20**（两段图：14+6） |

两个 turbo 不能互换：`turbo_v4_step600` 是在 hybrid 权重上蒸的；`ref2v_turbo_4step` 才是 ref2va 的配套。

## 混搭的症状（识别欠采样）

- 发丝、薄纱、细线结构碎成短线段（Canny 边缘平均段长掉到 40–50 px，参考图立绘区约 100 px）。
- 步数 6→9 看不出差别——两者都在收敛点同一侧，不是"步数没用"。
- 很容易被误归因为"模型能力上限"或"画风跟参考图太死"。

**反例记录**：三条现役 ref2va 图（6/9/12 步）LoRA 全空，实测 6→9 步无质量收益，当时误判为 turbo 能力边界；真因是基座全程欠采样。

## 两段采样的总步数怎么给

turbo 的 "4 步" 是**单次直出**的设计点。两段 latent 采样会把总步数切开（一采从 sigma=1 降、二采从低 sigma 收尾），照抄 4 步＝一采 2 + 二采 2，二采几乎不精修。hybrid 实例给的是总 9（6+3），照它给。

## ref 原生双链的接线要求

`MiniMaxH3ReferenceToVideo` 的两段图里，LoRA 必须挂在 UNET 与**两个** guider 之间，scheduler 一并改接：

```
UNETLoader → LoraLoaderModelOnly → BasicGuider(一采) / BasicGuider(二采) / BasicScheduler
```

只给一个 sampler 挂、另一个直连 UNET，症状不是报错而是**接缝处内容漂移**（两段模型行为不一致）。
