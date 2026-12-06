# -*- coding: utf-8 -*-
"""把 ComfyUI 的 UI 格式工作流（含 subgraph）展开成 API 图，可选直接提交。

为什么需要：/prompt 只收 API 格式，而别人发的工作流、从界面存下的都是 UI 格式。
子图展开靠四条规则（每一条都踩过）：
  1. 子图内部连线 origin_id==-10 → 本实例第 origin_slot 个输入；target_id==-20 → 输出
  2. 实例输入接哪根线，读实例节点自己的 inputs[s].link（子图定义里的 inputs 没 link）
  3. widget 名按 /object_info 的 required+optional 顺序取非 LINK 类型，"COMBO" 字符串也算
  4. mode==4（旁路）不建节点，把下游引用改指它的上游

用法:
    python ui2api.py <workflow.json>            # 只转换 + 预检
    python ui2api.py <workflow.json> --submit   # 转换 + 提交，打印 prompt_id
"""
import json, io, sys, uuid, urllib.request, urllib.error

BASE = "http://127.0.0.1:8188"
OP = urllib.request.build_opener(urllib.request.ProxyHandler({}))

LINK_TYPES = {"MODEL", "CLIP", "VAE", "LATENT", "CONDITIONING", "IMAGE", "MASK", "AUDIO",
              "VIDEO", "SIGMAS", "SAMPLER", "GUIDER", "NOISE", "CONTROL_NET", "CLIP_VISION",
              "UPSCALE_MODEL", "STYLE_MODEL", "GLIGEN", "WEBCAM", "POINT", "BBOX", "SEGS",
              "RESOLUTION_PREVIEW", "COMFY_AUTOGROW_V3", "LATENT_UPSCALE", "DEPTH_MAP", "FACES",
              "HOOKS", "VHS_BatchManager"}
SKIP = {"Note", "MarkdownNote", "Reroute", "PrimitiveNode"}


def is_widget(t):
    return isinstance(t, list) or t == "COMBO" or t in {"INT", "FLOAT", "STRING", "BOOLEAN"}


def widget_names(oi, cls):
    spec = oi[cls]["input"]
    out = []
    for sect in ("required", "optional"):
        for name, s in (spec.get(sect) or {}).items():
            if is_widget(s[0]):
                out.append(name)
    return out


def build(wf, oi, log):
    subs = {s["id"]: s for s in (wf.get("definitions", {}).get("subgraphs") or [])}
    top = {n["id"]: n for n in wf["nodes"]}
    tl = {l[0]: l for l in wf["links"]}          # 顶层连线是数组: [id, 源, 源槽, 目标, 目标槽, 类型]
    api = {}

    def src_of_top(link_id):
        """顶层连线 → (节点id, 槽)；源是旁路节点时继续回溯"""
        l = tl[link_id]
        nid, slot, ltype = l[1], l[2], l[5]
        n = top.get(nid)
        while n is not None and n.get("mode") == 4:
            hit = next((i for i in (n.get("inputs") or []) if i.get("link") is not None
                        and (i.get("type") == ltype or True)), None)
            if not hit:
                return None
            l = tl[hit["link"]]
            nid, slot = l[1], l[2]
            n = top.get(nid)
        return str(nid), slot

    # 实例输出映射: (实例id, 输出槽) -> (内部 api_id, 槽)
    inst_out = {}
    for iid, n in top.items():
        sg = subs.get(n.get("type"))
        if not sg:
            continue
        for lk in sg.get("links", []):
            if lk["target_id"] == -20:
                inst_out[(iid, lk["target_slot"])] = (f"{iid}:{lk['origin_id']}", lk["origin_slot"])

    for iid, n in top.items():
        sg = subs.get(n.get("type"))
        if not sg or n.get("mode") == 4:
            continue
        inst_w = n.get("widgets_values") or []
        inst_ins = n.get("inputs") or []
        for inode in sg.get("nodes", []):
            cls = inode["type"]
            if cls in SKIP or inode.get("mode") == 4:
                continue
            inputs = {}
            for name, val in zip(widget_names(oi, cls), inode.get("widgets_values") or []):
                inputs[name] = val
            for inp in (inode.get("inputs") or []):
                lid = inp.get("link")
                if lid is None:
                    continue
                lk = next((x for x in sg["links"] if x["id"] == lid), None)
                if lk is None:
                    continue
                if lk["origin_id"] == -10:
                    s = lk["origin_slot"]
                    top_link = inst_ins[s].get("link") if s < len(inst_ins) else None
                    if top_link is None:
                        if s < len(inst_w):          # 实例 widget 直接传进去的值
                            inputs[inp["name"]] = inst_w[s]
                        continue
                    r = src_of_top(top_link)
                    if not r:
                        continue
                    on = top.get(int(r[0])) if r[0].isdigit() else None
                    if on is not None and on.get("type") in subs:
                        rr = inst_out.get((on["id"], r[1]))
                        if rr:
                            inputs[inp["name"]] = list(rr)
                    else:
                        inputs[inp["name"]] = [r[0], r[1]]
                else:
                    inputs[inp["name"]] = [f"{iid}:{lk['origin_id']}", lk["origin_slot"]]
            api[f"{iid}:{inode['id']}"] = {
                "class_type": cls, "inputs": {k: v for k, v in inputs.items() if v is not None}}

    for nid, n in top.items():
        cls = n.get("type")
        if cls in subs or cls in SKIP or n.get("mode") == 4:
            continue
        inputs = {}
        for name, val in zip(widget_names(oi, cls), n.get("widgets_values") or []):
            inputs[name] = val
        for inp in (n.get("inputs") or []):
            lid = inp.get("link")
            if lid is None:
                continue
            r = src_of_top(lid)
            if not r:
                continue
            on = top.get(int(r[0])) if r[0].isdigit() else None
            if on is not None and on.get("type") in subs:
                rr = inst_out.get((on["id"], r[1]))
                if rr:
                    inputs[inp["name"]] = list(rr)
            else:
                inputs[inp["name"]] = [r[0], r[1]]
        api[str(nid)] = {"class_type": cls, "inputs": {k: v for k, v in inputs.items() if v is not None}}
    return api


def preflight(api, oi, log):
    bad = []
    for nid, node in api.items():
        spec = oi.get(node["class_type"])
        if not spec:
            bad.append(f"节点 {nid} 类型 {node['class_type']} 未注册")
            continue
        for name, s in (spec["input"].get("required") or {}).items():
            if name in node["inputs"]:
                continue
            if len(s) > 1 and isinstance(s[1], dict) and "default" in s[1]:
                node["inputs"][name] = s[1]["default"]
                log.append(f"补默认值 {nid}.{name} = {s[1]['default']}")
            else:
                bad.append(f"节点 {nid}({node['class_type']}) 缺必填 {name}")
    return bad


def main():
    path = sys.argv[1]
    wf = json.load(io.open(path, encoding="utf-8"))
    oi = json.load(OP.open(BASE + "/object_info", timeout=180))
    log = []
    api = build(wf, oi, log)
    bad = preflight(api, oi, log)
    for l in log:
        print(" ", l)
    print(f"  API 节点数 {len(api)}")
    if bad:
        print("  ✗ 预检不通过（这些错如果交给服务端会白跑）:")
        for b in bad[:20]:
            print("    -", b)
        sys.exit(2)
    out = path.replace(".json", "_API.json")
    io.open(out, "w", encoding="utf-8").write(json.dumps(api, ensure_ascii=False, indent=1))
    print(f"  ✓ 预检通过，已写 {out}")

    if "--submit" in sys.argv:
        payload = {"prompt": api, "client_id": str(uuid.uuid4())}
        req = urllib.request.Request(BASE + "/prompt", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            r = json.load(OP.open(req, timeout=180))
            print(f"  ✓ 已提交 prompt_id = {r.get('prompt_id')}")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            print(f"  ✗ HTTP {e.code}")
            try:
                j = json.loads(body)
                print("    error:", json.dumps(j.get("error"), ensure_ascii=False))
                for k, v in (j.get("node_errors") or {}).items():
                    print(f"    节点 {k}: {json.dumps(v, ensure_ascii=False)[:400]}")
            except Exception:
                print("   ", body[:1200])
            sys.exit(3)


if __name__ == "__main__":
    main()
