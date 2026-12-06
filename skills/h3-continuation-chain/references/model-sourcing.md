# H3 模型取源与对账

下载 H3 相关权重时的取源顺序、API 与完整性校验。**先试国内直连，不要先上代理。**

## 一、官方权重：ModelScope `Comfy-Org/MiniMax-H3`

列全部文件（含精确字节数，这是后续对账的唯一真值）：

```bash
curl -s "https://modelscope.cn/api/v1/models/Comfy-Org/MiniMax-H3/repo/files?Revision=master&Recursive=true" \
  | python -c "import sys,json; [print(f'{f[\"Size\"]/2**30:7.2f} GiB  {f[\"Path\"]}') for f in json.load(sys.stdin)['Data']['Files'] if f['Size']>1e6]"
```

下载：`https://modelscope.cn/models/Comfy-Org/MiniMax-H3/resolve/master/<path>`

这个仓里有：`fl2va` / `ref2va` 的 `int8_convrot` 与 `pruned_int8_convrot`（各 31.70 / 19.53 GiB）、两个 VAE（video fp16 / video int8_convrot / audio fp32）、`qwen3vl_32b_*`、多种 turbo LoRA。

## 二、第三方文件：按文件名单独开的镜像仓

社区常有人把单个文件开成一个仓，仓名就是文件名，路径也是文件名。找到它比在 HF 上等快一个数量级。

```
https://modelscope.cn/models/<user>/<文件名>/resolve/master/<文件名>
```

实测 `alex191` 账号下覆盖了 turbo LoRA、风格 LoRA、latent 放大权重、hybrid 主干。批量探测（只看 HTTP 码，不写盘）：

```bash
probe() { c=$(curl -s -o /dev/null -I -m 20 -w "%{http_code}" "$1"); echo "  $c  $2"; }
for f in minimax_h3_turbo_v4_step600_ema_pruned_comfyui.safetensors \
         minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors \
         minimax_h3_latent_upscaler_3d_fp16.safetensors ; do
  probe "https://modelscope.cn/models/alex191/$f/resolve/master/$f" "alex191/$f"
done
```

注意 `main` 与 `master` 两个分支都要试（这两个仓两个都回 200）。

## 三、对账：尺寸以源头为准

```bash
# 源头精确字节数（上面那个 repo/files API 的 Files[].Size）
# 本地
python -c "import os; print(os.path.getsize(r'M:/comfyui/models/.../x.safetensors'))"
# 结构
python -c "import struct;f=open(p,'rb');n=struct.unpack('<Q',f.read(8))[0];print(n, f.read(120).lstrip().startswith(b'{'))"
```

三条硬规则：

1. **期望值只从源头原始字段取**。用「19.53 GiB」这种取整显示反推字节数会造出不存在的缺口。
2. **取不到源头字节数就不校验尺寸**，只校验结构；不要自己编一个目标值。
3. **下载被 kill 过就整包重下**。`-C -` 会把错位固定死。

## 四、何时才用 HF + 代理

只有当上面两处都探不到时（确实是国外作者的新文件）。命令带卡死检测，避免半死连接挂着：

```bash
curl -L -C - --speed-limit 30000 --speed-time 30 --retry 0 -m 3600 -o "<out>" "<url>"
```

代理：`export https_proxy=http://127.0.0.1:7897 http_proxy=http://127.0.0.1:7897`。
**每个命令开头先 `unset https_proxy http_proxy` 再查本机端口**，否则残留变量会把 `127.0.0.1:8188` 转给代理，返回 502 / 0 字节，看着像服务崩了。

## 五、模型落盘位置

| 类型 | 目录 |
|---|---|
| 主干 UNET（fl2va / ref2va / hybrid） | `M:/comfyui/models/diffusion_models/` |
| LoRA | `M:/comfyui/models/loras/` |
| VAE（video / audio） | `M:/comfyui/models/vae/` |
| 文本编码器 | `M:/comfyui/models/text_encoders/` |
| latent 放大权重 | `M:/comfyui/models/latent_upscale_models/` |

M 盘经 `ComfyUI/extra_model_paths.yaml` 挂载，**只在启动时读一次**，改完必须重启服务。
检查 ComfyUI 实际扫到什么用 `/models/<folder>`（如 `/models/latent_upscale_models`），它比 `object_info` 的 COMBO 快照更及时。
