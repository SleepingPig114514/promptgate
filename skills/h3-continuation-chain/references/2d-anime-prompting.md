# 2D 动画风格的 H3 提示词

H3 视频提示词里写「2D 动画」风格时，落词方式与人像/写实路线不同，且有一批词会互相抵消。

## 一、两派互斥，先选派系

| 派系 | 典型词 | 观感 |
|---|---|---|
| **干净系**（电视赛璐璐） | flat cel shading、two-tone shadows、hard-edged highlights、one clean outline per shape、no soft gradients on the skin | 平、干净、硬边 |
| **摄影感系**（动画电影） | soft bloom、film grain、chromatic fringe、shallow depth of field | 有质感、泛光、颗粒 |

**判据**：同一份提示词里不出现两派的词。

**为什么**：平涂画面加 `film grain` 与 `chromatic fringe` = 给色块叠随机噪点 + 给线条加红蓝错位，结果是「上色脏、线条不锐利」。这两条只在厚涂/写实背景的片子上成立；人设是白底线稿平涂时写进去，就是把背景的质感强加到人物上。

## 二、限帧：生成侧做不到，别指望提示词

- H3 输出恒为 24 fps 的连续帧，`drawn on threes / on twos / each drawing held for three frames` 没有对应的执行机制。
- **实测**：不加该句时，相邻帧差呈 **2 帧周期**（一半帧几乎不动）≈ 一拍二；加上 `The animation is drawn on threes…` 后周期消失、运动变均匀 ≈ 一拍一。这句话不但限不了帧，还会把天然的顿感抹平。
- **要顿感**：不写任何限帧句，直接用原始输出（已≈一拍二）。
- **要一拍三**：后期抽帧 `ffmpeg -i in.mp4 -vf "fps=8,setsar=1" -r 24 -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a copy out.mp4`（一拍二把 `fps=8` 换 `fps=12`）。

### 帧差判据（可算，不靠观感）

抽原生分辨率帧 → 缩到 192 宽灰度 → 相邻帧平均绝对差 → 按奇偶分两组比「极差比」：

| 极差比 | 结论 |
|---|---|
| > 1.2 | 周期 2，等效一拍二 |
| 0.3–1.2 | 过渡 / 不稳定 |
| < 0.5（且两组合均值接近） | 连续插值，等效一拍一 |

复现：`ffmpeg -v error -i in.mp4 -vf "scale=192:-2,format=gray" -f rawvideo -pix_fmt gray -` 读成 numpy，`np.abs(np.diff(a,axis=0)).mean(axis=(1,2))`，再按 `idx%2` 分组求均值。

## 三、条目归位（不许全塞进风格句）

风格句固定 **2 句**，放 `detailed_description` 里 `[Shot 1]` 之前。

| 条目 | 落到哪 |
|---|---|
| 限帧 / 节奏档 | 风格句第 2 句开头（但见上文：写了反而变平滑，默认不写） |
| 赛璐璐平涂、两色阴影、线幅 | 风格句第 1 句 |
| 背景独立一层、不随角色位移 | 风格句第 2 句 |
| 撮影处理（泛光/颗粒/色散） | 风格句第 2 句——**仅厚涂或写实背景时用** |
| 拖影 / smear frame、头发裙摆延迟跟随 | `[Shot 1]` 动作描述里，跟着具体动作写 |
| 禁止项（居中放大 / 字幕 / 文字 / 水印） | `retention_analysis` 的排除句 |

线稿写法：用 `one clean outline per shape, interior lines only where the reference sheet shows them`。**不要**写 `line weight varying from thin interior lines to a firm silhouette edge`——后者会被执行成满幅平行细线，低分辨率下糊成梳齿状条纹。

## 四、单图版（无场景参考图）五处必改

只有人设图、场景靠文字时，双图版提示词要改这五处，少一处就退化成「模型自己找参考」：

1. `<Subject 2>` 去掉 `in <Picture 2>`，改成 `described here in full because no reference picture is supplied for it` + `This description is the only source for the room`。
2. `retention_analysis` 的 Subject 2 从 `fully_preserved` 改成 **`built_from_the_description`**（没有参考图不能写「保留」）。
3. **风格句不指向任何 `<Picture N>`**，直接 `The target video is drawn as …`——唯一参考是白底人设图，指向它会把白底带进画面。
4. 光照必须是文字：`warm late-afternoon daylight entering through the large window on the left, …`，不能写 `lighting follows <Picture 2>`。
5. `summary` 去掉 `keeps <Subject 2> exactly as it is in <Picture 2>`，改成 `enters the cafe interior described above`。

## 五、画面「脏」的三个来源与对应改法

| 症状 | 成因 | 改法 |
|---|---|---|
| 线条不锐、发虚 | 短边 < 2048（如 1664×928），线宽只 1–2 px，再被 h264（约 7 Mbps）压一次 | 回到 ≥2 MP（1920×1088）；别用 1.5 MP 以下 |
| 平涂色块显脏 | 提示词里有 `film grain` / `chromatic fringe`；或塞了不对应参考图的摄影感词 | 删掉两派冲突词 |
| 衣服上出现规则蕾丝/编织纹 | 参考图被 `ref_image_size=match` 压到生成像素面积，7 视图每格只剩 ~700 px，细节没了、模型自己发明 | `ref_image_size=max`；或另喂一张正面半身特写专供服装细节 |
| 手/杯等小接触部位糊成黑块 | 暗部小物件 + 低分辨率 + 运动，形状边界融合 | 提示词写死接触：`one gloved hand wraps the cup handle, the cup stays a clean oval silhouette, the hand and the cup never merge` |

**排除法**：怀疑是编码/上采样伪影时，对原生帧做二维 FFT 看有无 4–8 px 的尖锐周期峰。头发/衣物纹理的峰值都落在 70–230 px 的大尺度上；有固定小周期才是 latent 网格伪影。

## 六、词条准入五条（违一条就不该入词）

| # | 规则 | 可判断言 |
|---|---|---|
| 1 | **派系互斥** | 同一份提示词里不出现另一派的词 |
| 2 | **参考可指认**（含 agent 自拟条目） | 每条都在「参考图哪个部位」说得出来；指不出就退回 |
| 3 | **四件套带症状** | 每条写得出「修改后的错误症状」（满幅梳齿／色块发脏／背景漂移）；写不出症状的不许入词 |
| 4 | **单批 ≤ 2 条** | 确认卡里自拟条目一次最多 2 条，逐条问 |
| 5 | **小样先行** | 新条目首次入词时单独成段（能从提示词里整段删掉），跑一条 ≤2 秒小样确认后才并入主风格句 |

**机制**：行业术语正确 ≠ 模型能执行。写每个词之前先回答「模型听到这句会画什么」，答不出来就不写。

### 词条表（干净系，带症状）

| 词条 | 作用 | 改错症状 | 状态 |
|---|---|---|---|
| `flat cel shading with two-tone shadows and hard-edged highlights, no soft gradients on the skin` | 去软渐变 | 出现第三色或软过渡 → 皮肤/布料发脏 | 在用 |
| `one clean outline per shape, interior lines only where the reference shows them` | 每个形状一条外轮廓 | 内部满幅平行细线/梳齿 | 在用 |
| `sparse line work with shapes carried by squash and stretch` | 少线 + 形变夸张 | 形体变硬、变成软描边 CG | 在用 |
| `the painted background stays on its own flat layer and does not drift with her movement` | 背景锁死 | 背景边缘跟角色一起抽动 | 在用 |
| `line weight varying…` / `film grain + chromatic fringe` / `drawn on threes…` | — | 对应 | **已撤**：见 §二 与 §五 |

不要打包放进同一张确认卡；整包批准等于每条都没被审过，出事时责任在设计卡的人。

## 七、局部图案泄漏：在 retention 里锁范围

参考图上**小面积**的图案会被模型当成**布料材质**铺满全身：胸针上的红白棋盘格、翼饰的齿格、袖口蕾丝，都会长到胸口与裙摆上。

修法：在 `retention_analysis` 加一句范围锁定——

```
the red-and-white checkered pattern appears only on the diamond brooch at her collar and on
the wing ornaments, and never on the dress fabric, never as a repeating texture on the bodice
```

判据：成片上该图案只出现在指定部位。症状是“参考图上只有一个小格纹、衣服上却长出规则编织纹”——先查 retention 有没有锁范围，再查 `ref_image_size`。
