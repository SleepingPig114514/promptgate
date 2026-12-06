#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""对差一个 ComfyUI 工作流与当前正在运行的服务 / 本机磁盘。

用途：拿到别人的 UI 或 API 工作流、装完包和下完模型之后，一眼看出「还差什么」。
它同时回答三个问题：
  1. 节点类型齐不齐（含子图内部的节点）
  2. 模型文件在不在（含子图内部的 loader）
  3. 哪些节点被旁路了（mode=4），因为「图里有这个节点」不等于它在起作用

用法：
  py verify_workflow_deps.py <workflow.json>
  py verify_workflow_deps.py <workflow.json> --server http://127.0.0.1:8188
  py verify_workflow_deps.py <workflow.json> --models-root M:/comfyui/models --models-root D:/.../ComfyUI/models

退出码：0 = 全部就位；1 = 有缺失（缺失项逐行打印）。
"""
import argparse
import glob
import json
import os
import sys
import urllib.request

# 节点类型 -> (widgets_values 中文件名的下标, models 下的子目录)
MODEL_NODES = {
    "UNETLoader": (0, "diffusion_models"),
    "CheckpointLoaderSimple": (0, "checkpoints"),
    "CLIPLoader": (0, "text_encoders"),
    "DualCLIPLoader": (0, "text_encoders"),
    "VAELoader": (0, "vae"),
    "LoraLoader": (0, "loras"),
    "LoraLoaderModelOnly": (0, "loras"),
}
# 有些节点的模型目录不是按 loader 名能推的，按类名覆盖
DIR_OVERRIDE = {"VedaSparseAttention": "veda"}
SKIP_TYPES = {"Note", "MarkdownNote", "Reroute", "PrimitiveNode", "PrimitiveInt",
              "PrimitiveFloat", "PrimitiveString", "PrimitiveStringMultiline",
              "PrimitiveBoolean", "SetNode", "GetNode"}


def iter_nodes(wf):
    """顶层节点 + 子图内部节点，附带一个来源标签。"""
    for n in wf.get("nodes") or []:
        yield "顶层", n
    for sg in (wf.get("definitions") or {}).get("subgraphs") or []:
        for n in sg.get("nodes") or []:
            yield sg.get("name") or sg.get("id", "?"), n
    # API 格式：{node_id: {class_type, inputs}}
    if isinstance(wf, dict) and "nodes" not in wf:
        for nid, n in wf.items():
            if isinstance(n, dict) and "class_type" in n:
                yield "API", {"id": nid, "type": n["class_type"],
                              "inputs": [{"name": k} for k in n.get("inputs", {})],
                              "widgets_values": [v for v in n.get("inputs", {}).values()
                                                 if isinstance(v, (str, int, float))]}


def fetch_object_info(server):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 本机必须绕开代理
    with op.open(server.rstrip("/") + "/object_info", timeout=60) as r:
        return json.load(r)


def find_model(roots, subdir, name):
    base = name.replace("\\", "/").split("/")[-1]
    for root in roots:
        hits = glob.glob(os.path.join(root, subdir, "**", base), recursive=True)
        if hits:
            return hits[0], os.path.getsize(hits[0])
    return None, 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow")
    ap.add_argument("--server", default="http://127.0.0.1:8188")
    ap.add_argument("--models-root", action="append", default=None)
    a = ap.parse_args()

    with open(a.workflow, encoding="utf-8") as f:
        wf = json.load(f)

    roots = a.models_root or [
        "M:/comfyui/models",
        os.path.join(os.path.dirname(os.path.abspath(a.workflow)), "..", "models"),
    ]

    try:
        oi = fetch_object_info(a.server)
    except Exception as e:
        print(f"  ! 取不到 object_info（{e}），只能查模型")
        oi = None

    subgraph_ids = {sg.get("id") for sg in (wf.get("definitions") or {}).get("subgraphs") or []}

    missing_nodes, bypassed, models = [], [], []
    for where, n in iter_nodes(wf):
        t = n.get("type") or n.get("class_type")
        if not t:
            continue
        if n.get("mode") == 4:
            bypassed.append((where, n.get("id"), t))
        if t in subgraph_ids or t in SKIP_TYPES:
            continue
        if oi is not None and t not in oi:
            missing_nodes.append((where, n.get("id"), t,
                                  (n.get("properties") or {}).get("aux_id") or "?"))
        if t in MODEL_NODES or t in DIR_OVERRIDE:
            idx, sub = MODEL_NODES.get(t, (0, DIR_OVERRIDE.get(t)))
            wv = n.get("widgets_values") or []
            if len(wv) > idx and isinstance(wv[idx], str) and wv[idx]:
                models.append((sub, wv[idx], t))

    print(f"  工作流 {os.path.basename(a.workflow)}")
    print(f"  服务端节点总数 {len(oi) if oi else '未知'}")

    print("\n  === 缺节点 ===")
    if not missing_nodes:
        print("   无")
    for where, nid, t, aux in missing_nodes:
        print(f"   ✗ [{where}][{nid}] {t}   aux_id={aux}")

    print("\n  === 缺模型 ===")
    seen, miss_model = set(), []
    for sub, name, t in models:
        if (sub, name) in seen:
            continue
        seen.add((sub, name))
        path, size = find_model(roots, sub, name)
        if path:
            print(f"   ✓ {sub:<17} {name[:56]:<56} {size/1073741824:.2f} GiB")
        else:
            print(f"   ✗ {sub:<17} {name[:56]:<56} 缺（{t}）")
            miss_model.append(name)

    if bypassed:
        print("\n  === 被旁路的节点（mode=4，图里有但不起作用）===")
        for where, nid, t in bypassed:
            print(f"   · [{where}][{nid}] {t}")

    bad = bool(missing_nodes or miss_model)
    print(f"\n  结论：{'✗ 还差东西，先补齐再跑' if bad else '✓ 节点与模型全部就位'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
