#!/usr/bin/env python3
"""Renders sfx-library/ with earshot: every sound of sounds.txt as a small mono .ogg, then sounds.json.

    python sfx-library/tools/build.py --base-url https://raw.githubusercontent.com/<owner>/<repo>/<branch>/sfx-library/

A sound that earshot cannot make, or that fails the checks (silent, clipped, too short, unreadable, a copy of
another one), is left out and listed in build_report.json. Nothing is ever replaced by a placeholder.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAMES = {"content_creator": "Content Creator", "comedy": "Comedy", "horror": "Horror",
         "cinematic": "Cinematic", "ui_tech": "UI & Tech"}
RATE = 44100
MIN_S, MAX_S, MAX_KB = 0.04, 30.0, 400


def read_list():
    items, cat, ids = [], None, set()
    for n, line in enumerate((HERE / "sounds.txt").read_text("utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            cat = line.strip("[]")
            assert cat in NAMES, f"line {n}: unknown category {cat}"
            continue
        source, name, tags = [p.strip() for p in line.split(";")]
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        sid = f"{cat}_{slug}"
        assert sid not in ids, f"line {n}: {sid} is there twice"
        ids.add(sid)
        items.append({"id": sid, "name": name, "category": cat, "file": f"{cat}/{slug}.ogg",
                      "source": source, "tags": tags.split()})
    return items


def render(job):
    """One sound: earshot -> wav -> checks -> ogg -> the ogg decoded and checked again."""
    item, out = job
    try:
        from earshot import api
        with tempfile.TemporaryDirectory() as tmp:
            wav, src = os.path.join(tmp, "a.wav"), item["source"]
            what = {"recipe": src[7:]} if src.startswith("recipe:") else {"sound": src}
            take = api.make(out=wav, mono=True, sr=RATE, seed=1, **what)["takes"][0]
            dst = Path(out) / item["file"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-ar", str(RATE), "-map_metadata", "-1",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "3", str(dst)],
                           check=True, capture_output=True, text=True)
            raw, _ = sf.read(wav)
        y, sr = sf.read(dst)
        peak = float(np.abs(y).max()) if len(y) else 0.0
        secs, kb = len(y) / sr, dst.stat().st_size / 1024
        bad = []
        if y.ndim != 1 or sr != RATE: bad.append("not mono 44.1 kHz")
        if not MIN_S <= secs <= MAX_S: bad.append(f"length {secs:.2f} s")
        if peak < 0.1: bad.append(f"too quiet (peak {peak:.3f})")
        if np.mean(np.abs(raw) > 0.999) > 0.0005: bad.append("clipped")
        if abs(float(y.mean())) > 0.02: bad.append("DC offset")
        if kb > MAX_KB: bad.append(f"{kb:.0f} KB")
        checks = take.get("checks") or {}
        if checks.get("ok") is False: bad.append("earshot's own audit: " + json.dumps(checks, default=str)[:300])
        if bad:
            dst.unlink()
            return {**item, "error": "; ".join(bad)}
        return {**item, "duration_ms": round(secs * 1000), "size_kb": round(kb, 1), "loop": bool(take.get("loop")),
                "sha256": hashlib.sha256(dst.read_bytes()).hexdigest()}
    except Exception as e:
        return {**item, "error": f"{type(e).__name__}: {e}"[:400]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--earshot-commit", default="")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    a = ap.parse_args()
    items = read_list()
    kn = json.loads((HERE / "keywords_kn.json").read_text("utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        with ProcessPoolExecutor(a.jobs) as pool:
            done = list(pool.map(render, [(i, tmp) for i in items]))
        good, failed, seen = [], [], {}
        for d in done:
            if "error" not in d and d["sha256"] in seen:
                d["error"] = f"same audio as {seen[d['sha256']]}"
            if "error" in d:
                failed.append({k: d[k] for k in ("id", "source", "error")})
                print("LEFT OUT", d["id"], d["source"], d["error"])
            else:
                seen[d["sha256"]] = d["id"]
                good.append(d)
        if len(good) < 0.8 * len(items):
            sys.exit(f"only {len(good)} of {len(items)} sounds were made: nothing written")
        for c in NAMES:
            shutil.rmtree(ROOT / c, ignore_errors=True)
        for d in good:
            (ROOT / d["file"]).parent.mkdir(exist_ok=True)
            shutil.copyfile(Path(tmp) / d["file"], ROOT / d["file"])
    sounds = []
    for d in good:
        tags = list(dict.fromkeys(d["tags"] + [w for t in d["tags"] for w in kn.get(t, [])]))
        sounds.append({"id": d["id"], "name": d["name"], "category": d["category"], "file": d["file"],
                       "duration_ms": d["duration_ms"], "size_kb": d["size_kb"], "loop": d["loop"], "tags": tags,
                       "sha256": d["sha256"]})
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    catalog = {"version": 1, "updated_at": now, "base_url": a.base_url,
               "categories": [{"id": c, "name": n, "count": sum(s["category"] == c for s in sounds)}
                              for c, n in NAMES.items()],
               "sounds": sounds}
    dump = lambda name, x: (ROOT / name).write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", "utf-8")
    dump("sounds.json", catalog)
    dump("build_report.json", {"earshot_commit": a.earshot_commit, "asked": len(items), "made": len(good),
                               "total_kb": round(sum(s["size_kb"] for s in sounds), 1), "left_out": failed,
                               "sources": {d["id"]: d["source"] for d in good}})
    print(json.dumps(catalog["categories"]), f"{len(good)}/{len(items)} sounds,",
          f"{sum(s['size_kb'] for s in sounds) / 1024:.2f} MB")


if __name__ == "__main__":
    main()
