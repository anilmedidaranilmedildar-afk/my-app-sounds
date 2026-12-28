#!/usr/bin/env python3
"""Adds new sounds to sfx-library/ with earshot: sounds of sounds.txt that were never built before, as small mono .ogg.

ADD-ONLY. Uploads and deletions made with Dharmaraj Asset Manager are kept:
- no audio file is deleted or replaced, and no entry of sounds.json is changed or removed;
- a sound built before (listed in build_report.json) is never built again, so a deleted sound stays deleted.

    python sfx-library/tools/build.py

A sound that earshot cannot make, or that fails the checks (silent, clipped, too short, unreadable, a copy of
another one), is left out and listed in build_report.json. Nothing is ever replaced by a placeholder.
"""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, tempfile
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


def load(name):
    """The live file. A missing or broken one stops the build: starting from nothing would lose sounds."""
    try:
        return json.loads((ROOT / name).read_text("utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"{name} can't be read ({e}): nothing written")


def to_build(items, catalog, report):
    """The sounds of the list that are neither in the library nor were ever built before."""
    ids = {s["id"] for s in catalog["sounds"]}
    names = {(s["category"], s["name"].strip().lower()) for s in catalog["sounds"]}
    before = set(report["sources"]) | {x["id"] for x in report["left_out"]}
    return [i for i in items if i["id"] not in ids and i["id"] not in before
            and (i["category"], i["name"].strip().lower()) not in names and not (ROOT / i["file"]).exists()]


def add(catalog, report, done, kn):
    """Appends the good sounds to both files' data; everything already there stays as it is. Returns the added ones."""
    seen = {s["sha256"]: s["id"] for s in catalog["sounds"] if s.get("sha256")}
    added = []
    for d in done:
        if "error" not in d and d["sha256"] in seen:
            d["error"] = f"same audio as {seen[d['sha256']]}"
        if "error" in d:
            report["left_out"].append({k: d[k] for k in ("id", "source", "error")})
            print("LEFT OUT", d["id"], d["source"], d["error"])
            continue
        seen[d["sha256"]] = d["id"]
        report["sources"][d["id"]] = d["source"]
        tags = list(dict.fromkeys(d["tags"] + [w for t in d["tags"] for w in kn.get(t, [])]))
        catalog["sounds"].append({"id": d["id"], "name": d["name"], "category": d["category"], "file": d["file"],
                                  "duration_ms": d["duration_ms"], "size_kb": d["size_kb"], "loop": d["loop"],
                                  "tags": tags, "sha256": d["sha256"]})
        added.append(d)
    known = {c["id"] for c in catalog["categories"]}
    for c in dict.fromkeys(d["category"] for d in added):
        if c not in known:
            catalog["categories"].append({"id": c, "name": NAMES[c]})
    for c in catalog["categories"]:
        c["count"] = sum(s["category"] == c["id"] for s in catalog["sounds"])
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--earshot-commit", default="")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    a = ap.parse_args()
    catalog, report = load("sounds.json"), load("build_report.json")
    kn = json.loads((HERE / "keywords_kn.json").read_text("utf-8"))
    items = to_build(read_list(), catalog, report)
    if not items:
        print("No new sounds in sounds.txt: nothing to do.")
        return
    if "/releases/download/" in catalog["base_url"]:
        sys.exit("The library is in GitHub Releases now and this build writes into the repository: nothing written. "
                 "Add new sounds with Dharmaraj Asset Manager.")
    with tempfile.TemporaryDirectory() as tmp:
        with ProcessPoolExecutor(a.jobs) as pool:
            done = list(pool.map(render, [(i, tmp) for i in items]))
        added = add(catalog, report, done, kn)
        for d in added:
            dst = ROOT / d["file"]
            dst.parent.mkdir(exist_ok=True)
            with open(dst, "xb") as f:  # "x": fails instead of replacing a file
                f.write((Path(tmp) / d["file"]).read_bytes())
    report.update(earshot_commit=a.earshot_commit, asked=len(report["sources"]) + len(report["left_out"]),
                  made=len(report["sources"]))
    report["total_kb"] = round(report["total_kb"] + sum(d["size_kb"] for d in added), 1)
    dump = lambda name, x: (ROOT / name).write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", "utf-8")
    if added:
        catalog["updated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        dump("sounds.json", catalog)
    dump("build_report.json", report)
    print(f"{len(added)} of {len(items)} new sounds added, {len(catalog['sounds'])} in the library.")


if __name__ == "__main__":
    main()
