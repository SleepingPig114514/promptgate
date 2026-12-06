# V14 节点、latent 元数据与 latent 拼接

选节点版本、读续段 latent 的真实重叠、以及按工作流既定方式拼接时看这一份。

## 1. 节点代际：谁才有真参考通道

| 节点 | 参考口 | 参考强度 |
|---|---|---|
| `H3ContinuousStart` / `H3ContinuousContinue`（无版本号） | 只有 `reference_image` | 真（`minimax_refs`），但**单槽** |
| `H3ContinuousStartV13/V14`、`H3ContinuousContinueV13/V14` | `qwen_reference_1…N`（`MAX_QWEN_REFERENCES=9`，连一个露下一个） | 真：每图 `vae.encode` → `{kind:"image",latent_h,latent_w,latent}` → `conditioning_set_values(..., "minimax_refs")`，与原生 ref2va 的 `ref_image_N` 同载荷 |

判据（不靠 tooltip、不靠文档转述）：

- “Qwen References are NOT inserted into minimax_refs” 是旧文案，与代码矛盾；V13 的 `build()` 明确把每个 qwen_reference 塞进 `minimax_refs`（注释原话：不进就「多图只是语义」）。**信代码，不信提示**。
- 查活体端口：`curl -s --noproxy '*' http://127.0.0.1:8188/object_info/H3ContinuousStartV14`，看 `optional` 有无 `qwen_reference_1`。
- 运行时判据：服务日志每张参考图打一行 `[H3-ref] reference_image -> minimax_refs latent_h=.. latent_w=..`，**张数 = 行数**；另有 `picture map: Picture N = Qwen Reference N`。

### 版本换代的连带改动

V1 及之后把 `length`（INT 帧）换成 `duration`（FLOAT 秒）：换节点时必须同时改端口名与单位，否则 158 会被当 158 秒。

`<Picture N>` 按**实际连进来的张数从 1 起紧凑编号**（`pictures = [*keyframe_images, *prepared]` → `tokenize(images=pictures)`）：接两张才是 P1/P2，只接一张时它就是 P1，写 `<Picture 2>` 等于空引用。`first_frame` / `last_frame` 排在 `qwen_reference_*` 之前占序号，接了它们会让后续编号整体后移。

## 2. 子图内外不是同一张网

顶层节点常是「子图实例」，真正的生成节点在 `definitions.subgraphs[].nodes` 里，API 展开后 id 带前缀（`611:265`）。所以：

- 顶层接口写着九个 `ref_images.ref_image_0..8`，不代表子图内部接了几个；外层声明 ≠ 内层有消费者。
- 判定某个图口通不通，**唯一可靠证据是 build 出来的 API 里该端口有没有非空值**，不是 UI 上有几个槽，也不是子图 `inputs[].link`（该字段常为 `None`，真实连接记在 `linkIds`）。
- 换图/断图两处一起做：顶层实例端口 + 子图内节点（如 `733.qwen_reference_N` 与 `611:265.qwen_reference_N`）。**不接图的段必须把端口 `link` 置 None**，否则会静默沿用上一段的图。

## 3. 读续段 latent 的真实重叠（不要猜帧数）

重叠帧数写在 latent 的 safetensors 元数据里：

```python
import json, struct
def meta(p):
    with open(p, 'rb') as f:
        n = struct.unpack('<Q', f.read(8))[0]
        return json.loads(f.read(n)).get('__metadata__', {})
# frame_count / head_context_frames / handover_json（内含 freeze_detected、freeze_start_frame）
```

- **`head_context_frames` 就是该段继承的上一段帧数**。按别的数字掐头必错：掐多了跳过真实画面，掐少了重复播放已看过的内容，两种都被看成「接缝明显」。
- `handover_json.freeze_start_frame` 记录尾巴从第几帧开始冻结。拼接节点按它裁掉冻结尾巴，**成片因此比「段数 × 净增帧数」短**；要保时长得从生成侧解决（提示词要求持续运动），不是调拼接参数。

## 4. 拼接只走节点，不要 ffmpeg 硬拼

既定方式是 `H3ContinuousStitchSavedChainV14`：读各段 latent → latent 层 crossfade + 亮度匹配 → 一次解码出片。

- 输入要求**同一目录内连续编号**：`<prefix>_00001.safetensors … _000NN`。逐段落在各自子目录、索引都是 `_00001` 时，先按段序复制成一条链目录（A/B 两链各一份），再提交。
- 定版参数：`video_crossfade_frames=4`、`audio_crossfade_ms=15.0`、`luminance_match=True`、`luminance_fade_frames=16`、`max_luminance_correction_percent=10.0`、`crf=18`、`max_safe_tail_bridge_frames=0`。
- 它是输出节点（自带编码），不需再挂保存节点。
- **不要用 `ffmpeg -vf trim` + concat 拼 mp4 顶替**：绕开 latent 缝合与自动掐头，接缝必然硬切，且帧数靠人猜。

## 5. 接缝验收：帧差比值，不靠肉眼

```bash
ffmpeg -v error -i out.mp4 -vf "scale=336:192,format=gray" -f rawvideo - \
 | python -c "import sys,numpy as np; W,H=336,192; b=sys.stdin.buffer.read(); n=len(b)//(W*H); a=np.frombuffer(b[:n*W*H],np.uint8).reshape(n,H,W).astype(np.int16); d=np.abs(np.diff(a,axis=0)).mean(axis=(1,2)); m=float(np.median(d)); print('median',m); print([round(float(x/m),2) for x in d[:50]])"
```

- 判据：**接缝帧差 / 全片中位数**。≤2.5 属片内正常运动；>5 是跳变（没接上或掐错帧）。
- 区分「接缝缺陷」与「内容切镜」：量段内第 `head_context_frames` 帧前后——继承头内部应当很小，跳变出现在「模型开始自己生成」那一帧，说明该段描述的是另一个机位，属内容切换。

## 6. 排查顺序

1. 接缝难看先量帧差比值，区分「跳变」与「内容切镜」。
2. 跳变 → 查是不是 ffmpeg 硬拼、掐头是否按 `head_context_frames`。
3. 帧数比预期短 → 查各段 `freeze_start_frame`，那是生成侧尾巴冻结。
4. 参考图没生效 → 查节点代际（是否 legacy 单槽）、查 build 后端口是否非空、查日志 `[H3-ref]` 行数。
