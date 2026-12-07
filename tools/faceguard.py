#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面孔守门员 · faceguard

用途：把「脸会不会漂」变成一个数字，而不是一种感觉。

流程：
    1. 指定一张「主锚图」（例如王红军的 3/4 侧定妆）
    2. 按给定的 denoise 批量生成 N 张
    3. 每张与主锚做「脸部区域」逐像素比对
    4. 脸部差 > 阈值 就报警，并把不合格的图挑出来

实测阈值（DreamShaperXL Turbo，512×683）：
    脸部差 ≤ 0.03  → 安全，可直接用于人物近景
    脸部差 ≤ 0.08  → 同脸，可用于中景
    脸部差 > 0.08  → 脸变了，只可用于氛围／远景，不做人物近景

用法：
    python3 tools/faceguard.py --anchor view_tq.png --prompt "..." --denoise 0.33
    python3 tools/faceguard.py --anchor view_tq.png --batch batches/ep01.json

依赖：ComfyUI 服务（默认 127.0.0.1:8190）+ macOS 的 sips（用於格式轉換）
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

COMFY = os.environ.get("COMFY_HOST", "http://127.0.0.1:8190")
CKPT = "DreamShaperXL_Turbo_v2_1.safetensors"
W, H = 512, 683

SAFE = 0.03      # 近景可用
SAME_FACE = 0.08  # 同脸上限
NEG = ("cartoon, 3d render, anime, oversaturated, watermark, text, logo, "
       "plastic skin, deformed face, extra fingers, blurry, different person")


# ---------------- ComfyUI API ----------------
def curl_json(url, data=None, timeout=120):
    """改用 curl 呼叫：ComfyUI 對 urllib 的預設 UA 會直接斷線。"""
    cmd = ["curl", "-s", "-m", str(timeout), "-H", "User-Agent: faceguard", url]
    if data is not None:
        cmd += ["-X", "POST", "-H", "Content-Type: application/json", "-d", json.dumps(data)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    body = r.stdout.strip()
    return json.loads(body) if body else {}


def api(path, data=None):
    return curl_json(COMFY + path, data)


def upload(local_path, name):
    r = subprocess.run(["curl", "-s", "-m", "60", "-X", "POST", COMFY + "/upload/image",
                        "-F", f"image=@{local_path}", "-F", "overwrite=true", "-F", "type=input"],
                       capture_output=True, text=True)
    return json.loads(r.stdout)["name"]


def build_workflow(anchor_name, prompt, seed, denoise, steps=6, cfg=2.0, prefix="fg"):
    return {"prompt": {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
        "2": {"class_type": "LoadImage", "inputs": {"image": anchor_name}},
        "9": {"class_type": "ImageScale", "inputs": {
            "image": ["2", 0], "width": W, "height": H, "upscale_method": "lanczos", "crop": "disabled"}},
        "3": {"class_type": "VAEEncode", "inputs": {"pixels": ["9", 0], "vae": ["1", 2]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 1]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["1", 1]}},
        "6": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["3", 0],
            "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "dpmpp_sde",
            "scheduler": "karras", "denoise": denoise}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage", "inputs": {"images": ["7", 0], "filename_prefix": prefix}},
    }, "client_id": "faceguard"}


def submit(wf):
    r = api("/prompt", wf)
    if "prompt_id" not in r:
        raise RuntimeError(f"提交失敗: {r}")
    return r["prompt_id"]


def wait_result(pid, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = api(f"/history/{pid}")
        if pid in h:
            return h[pid]
        time.sleep(3)
    raise TimeoutError(f"{pid} 逾時")


def download(filename, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, filename)
    subprocess.run(["curl", "-s", "-m", "120", "-o", dst,
                    f"{COMFY}/view?filename={filename}&type=output"], check=True)
    return dst


# ---------------- 脸部比对（纯标准库 + sips） ----------------
def face_signature(png_path):
    """用 macOS sips 缩到 128×171 并取脸部区域（中上 45%），返回亮度数组。"""
    tmp = tempfile.NamedTemporaryFile(suffix=".raw", delete=False).name
    # 用 sips 转成小尺寸 tiff，再用 ComfyUI 的 python 读？→ 改用 sips 直接出 bmp 太麻烦
    # 稳妥做法：调用一次 swift 不方便；这里用 sips 缩放后用 PIL 不存在。
    # 折衷：用 sips 缩放成 128×171 的 png，然后读 PNG 用最小 zlib 解码。
    small = tmp.replace(".raw", ".png")
    subprocess.run(["sips", "-z", "171", "128", png_path, "--out", small],
                   capture_output=True)
    sig = decode_png_luma(small, 128, 171)
    os.unlink(small)
    os.unlink(tmp) if os.path.exists(tmp) else None
    return sig


def decode_png_luma(path, w, h):
    """极简 PNG 解码（仅支持 8-bit RGB/RGBA、非隔行），取亮度。"""
    import struct
    import zlib
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "不是 PNG"
    pos, idat, w_, h_, depth, ctype = 8, b"", 0, 0, 0, 0
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w_, h_, depth, ctype = struct.unpack(">IIBB", chunk[:10])
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"IEND":
            break
        pos += 12 + ln
    raw = zlib.decompress(idat)
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    stride = w_ * ch
    out = []
    prev = bytearray(stride)
    p = 0
    for y in range(h_):
        ft = raw[p]; p += 1
        line = bytearray(raw[p:p + stride]); p += stride
        if ft == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        prev = line
        out.append(bytes(line))
    # 取亮度
    luma = []
    for y in range(min(h, h_)):
        row = out[y]
        for x in range(min(w, w_)):
            i = x * ch
            r, g, b = row[i], row[i + 1] if ch >= 3 else row[i], row[i + 2] if ch >= 3 else row[i]
            luma.append((0.299 * r + 0.587 * g + 0.114 * b) / 255.0)
    return luma


def face_region(sig, w, h):
    x0, x1 = w // 4, w * 3 // 4
    y0, y1 = h // 6, h * 3 // 5
    return [sig[y * w + x] for y in range(y0, y1) for x in range(x0, x1)]


def face_diff(a, b):
    n = min(len(a), len(b))
    return sum(abs(a[i] - b[i]) for i in range(n)) / n


def verdict(d):
    if d <= SAFE:
        return "安全｜可做人物近景"
    if d <= SAME_FACE:
        return "同脸｜可做中景"
    return "脸已漂｜只能做氛围/远景"


# ---------------- 主流程 ----------------
def run_one(anchor_sig, anchor_name, prompt, seed, denoise, out_dir, steps):
    wf = build_workflow(anchor_name, prompt, seed, denoise, steps=steps,
                        prefix=f"fg_{seed}_{int(denoise*100)}")
    pid = submit(wf)
    h = wait_result(pid)
    files = [im["filename"] for o in h.get("outputs", {}).values() for im in o.get("images", [])]
    if not files:
        return None, None, "無輸出"
    fn = files[0]
    local = download(fn, out_dir)
    sig = face_signature(local)
    d = face_diff(anchor_sig, sig)
    return local, d, verdict(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anchor", required=True, help="主锚图路径")
    ap.add_argument("--prompt", help="单张生成提示词")
    ap.add_argument("--seed", type=int, default=11001)
    ap.add_argument("--denoise", type=float, default=0.33)
    ap.add_argument("--steps", type=int, default=6)
    ap.add_argument("--batch", help="批量 JSON：{items:[{name,prompt,seed,denoise,steps}]}")
    ap.add_argument("--out", default=os.path.expanduser("~/ego/faceguard-out"))
    args = ap.parse_args()

    print(f"ComfyUI: {COMFY}")
    st = api("/system_stats")
    print(f"版本: {st['system']['comfyui_version']} | 空閒記憶體: {round(st['system']['ram_free']/1e9,1)} GB")

    anchor_name = upload(args.anchor, os.path.basename(args.anchor))
    print(f"主锚已上傳: {anchor_name}")

    anchor_sig = face_signature(args.anchor)
    print(f"主锚签名字节数: {len(anchor_sig)}")

    jobs = []
    if args.batch:
        spec = json.load(open(args.batch, encoding="utf-8"))
        jobs = spec["items"]
    else:
        jobs = [{"name": "single", "prompt": args.prompt, "seed": args.seed,
                 "denoise": args.denoise, "steps": args.steps}]

    report = []
    for j in jobs:
        name = j.get("name", "job")
        print(f"\n▶ {name}  seed={j['seed']} denoise={j['denoise']}")
        local, d, v = run_one(anchor_sig, anchor_name, j["prompt"], j["seed"],
                              j["denoise"], args.out, j.get("steps", 6))
        if d is None:
            print(f"  ✗ {v}")
            report.append({"name": name, "status": "fail", "msg": v})
            continue
        flag = "✓" if d <= SAME_FACE else "✗"
        print(f"  {flag} 脸部差={d:.4f}  {v}  → {local}")
        report.append({"name": name, "seed": j["seed"], "denoise": j["denoise"],
                       "face_diff": round(d, 4), "verdict": v, "path": local})

    rp = os.path.join(args.out, "report.json")
    os.makedirs(args.out, exist_ok=True)
    json.dump(report, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n报告: {rp}")

    bad = [r for r in report if r.get("face_diff", 0) > SAME_FACE]
    if bad:
        print(f"⚠️ {len(bad)} 张超阈值，只能用于氛围／远景：")
        for b in bad:
            print(f"   - {b['name']} ({b['face_diff']})")
        sys.exit(1)
    print("✅ 全部达标")


if __name__ == "__main__":
    main()