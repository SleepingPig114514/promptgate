# -*- coding: utf-8 -*-
"""上传一次，多次提问（追问带历史，视频字节不重传）。

配合 SKILL.md「硬规矩」使用；用 C:/Python314/python.exe 跑，不要用 py。

用法：
  python vask.py --video D:/x/zombie.mp4 --ask "问题1" --ask "问题2"
  python vask.py --video <mp4> --oss oss://... --ask "只追问"     # 复用已上传地址
  python vask.py --video <mp4> --ask-file questions.txt           # 一行一问

产出：<video>.vask.json（含 oss 地址、每轮问答、usage），同问题自动跳过，可断点续问。
状态：首轮（上传+提问）已实测；多轮历史拼接按 API 约定实现，尚未端到端实测。
"""
import argparse
import json
import os
import sys
import time

import dashscope
from dashscope import MultiModalConversation
from dashscope.utils.oss_utils import upload_file


def read_key():
    p = os.path.join(os.environ["LOCALAPPDATA"], "hermes", ".env")
    for line in open(p, encoding="utf-8", errors="ignore"):
        if line.startswith("DASHSCOPE_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("没找到 DASHSCOPE_API_KEY")


def upload(model, path, key, cache_path):
    """本地文件 -> oss://；同目录 .oss.txt 已存过就复用（48h 内有效）。"""
    if os.path.exists(cache_path):
        old = open(cache_path, encoding="utf-8").read().strip()
        if old.startswith("oss://"):
            print("[复用] %s" % old, flush=True)
            return old
    if not path.isascii():
        print("[警告] 路径含非 ASCII，SDK 会报 The file ... is not exists；先复制成 ASCII 名", flush=True)
    uri = "file:///" + os.path.abspath(path).replace("\\", "/")
    t0 = time.time()
    url = upload_file(model, uri, key)
    if not url or not str(url).startswith("oss://"):
        raise SystemExit("上传失败：upload_file 返回 %r（检查 file:/// 前缀与路径是否存在）" % (url,))
    open(cache_path, "w", encoding="utf-8").write(url)
    print("[上传] %s  (%.0fs, %.1f MB)" % (url, time.time() - t0, os.path.getsize(path) / 1048576), flush=True)
    return url


def call(model, messages):
    t0 = time.time()
    r = MultiModalConversation.call(model=model, messages=messages, timeout=1800)
    if r.status_code != 200:
        return None, {"code": r.status_code, "message": str(getattr(r, "message", ""))}
    c = r.output.get("choices", [{}])[0].get("message", {}).get("content", "")
    if isinstance(c, list):
        c = "\n".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
    return c, {"usage": dict(r.usage) if getattr(r, "usage", None) else None,
               "request_id": getattr(r, "request_id", None), "seconds": round(time.time() - t0)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--oss", default=None)
    ap.add_argument("--model", default=os.environ.get("ASK_MODEL", "qwen3.8-omni-flash"))
    ap.add_argument("--ask", action="append", default=[])
    ap.add_argument("--ask-file", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    dashscope.api_key = read_key()
    out_path = a.out or (a.video + ".vask.json")
    state = {"video": a.video, "model": a.model, "oss": None, "turns": []}
    if os.path.exists(out_path):
        state = json.load(open(out_path, encoding="utf-8"))
        print("[续跑] 已有 %d 轮" % len(state["turns"]), flush=True)

    oss = a.oss or state.get("oss") or upload(a.model, a.video, dashscope.api_key, a.video + ".oss.txt")
    state["oss"] = oss

    asks = list(a.ask)
    if a.ask_file:
        asks += [l.strip() for l in open(a.ask_file, encoding="utf-8") if l.strip()]
    if not asks:
        raise SystemExit("没给问题（--ask / --ask-file）")

    for q in asks:
        if any(t["q"] == q for t in state["turns"]):
            print("[跳过] 问过：%s" % q[:30], flush=True)
            continue
        # 首轮带视频；追问带历轮问答 + 同一 oss 地址（不重传字节）
        msgs = []
        for i, t in enumerate(state["turns"]):
            content = ([{"video": oss}] if i == 0 else []) + [{"text": t["q"]}]
            msgs.append({"role": "user", "content": content})
            msgs.append({"role": "assistant", "content": [{"text": t["a"]}]})
        content = ([{"video": oss}] if not state["turns"] else []) + [{"text": q}]
        msgs.append({"role": "user", "content": content})

        print("\n=== 问：%s" % q[:60], flush=True)
        ans, meta = call(a.model, msgs)
        if ans is None:
            print("[失败] %s" % meta, flush=True)
            state["turns"].append({"q": q, "a": None, "error": meta})
        else:
            print(ans, flush=True)
            print("[用时 %ss]" % meta["seconds"], flush=True)
            state["turns"].append({"q": q, "a": ans, **meta})
        json.dump(state, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("\n已存 %s（%d 轮）" % (out_path, len(state["turns"])), flush=True)


if __name__ == "__main__":
    main()
