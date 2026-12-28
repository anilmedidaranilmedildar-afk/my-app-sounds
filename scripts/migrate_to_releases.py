#!/usr/bin/env python3
"""Moves every audio file listed in the two catalogs from the repository to GitHub Releases.

Run by .github/workflows/migrate-audio-to-releases.yml, one step after the other:

    todo     prints work=true while there is audio to move or to delete, else work=false
    plan     writes the backup: old path, old URL, sha256 and new URL of every sound
    upload   adds the files to the releases
    verify   downloads every release file and checks HTTP 200 and its sha256
    link     verify again, then the new links in the two lists; no file is deleted
    clean    verify again, then deletes the audio files no list uses any more

Every step can be run again. It stops before changing anything when one single file does not match.
Needs the GitHub CLI (gh), signed in. Nothing secret is read or written by this script.
"""
import datetime, hashlib, json, re, subprocess, sys, time, urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "anilmedidaranilmedildar-afk/my-app-sounds"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
DOWNLOAD = f"https://github.com/{REPO}/releases/download/"
LIBRARY, CATALOG = ROOT / "sfx-library/sounds.json", ROOT / "catalog/index.json"
BACKUP = ROOT / "catalog/backup/before_releases.json"
AUDIO = {".ogg", ".m4a", ".mp3", ".wav", ".opus", ".flac", ".aac"}
LIMIT = 950  # GitHub allows 1,000 files in one release
TYPES = {".ogg": "audio/ogg", ".m4a": "audio/mp4", ".mp3": "audio/mpeg"}


def read(p): return json.loads(p.read_text("utf-8"))
def write(p, x, indent): p.write_text(json.dumps(x, ensure_ascii=False, indent=indent) + "\n", "utf-8")
def sha(b): return hashlib.sha256(b).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def gh(*args):
    try:
        r = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise RuntimeError("GitHub did not answer in 2 minutes")
    if r.returncode: raise RuntimeError((r.stdout + r.stderr).strip()[:400])
    return json.loads(r.stdout) if r.stdout.strip() else None


def release(tag, create=False):
    try:
        return gh(f"repos/{REPO}/releases/tags/{tag}")
    except RuntimeError as e:
        if "404" not in str(e): raise
        if not create: return None
    return gh("-X", "POST", f"repos/{REPO}/releases", "-f", f"tag_name={tag}", "-f", f"name={tag}",
              "-f", "body=Audio files for the Dharmaraj apps. Managed by Dharmaraj Asset Manager.",
              "-f", "target_commitish=main", "-f", "make_latest=false")


def assets(rel):
    out, page = {}, 1
    while True:
        part = gh(f"repos/{REPO}/releases/{rel['id']}/assets?per_page=100&page={page}")
        out.update({a["name"]: a for a in part})
        if len(part) < 100: return out
        page += 1


def plan():
    rows, saved = [], read(BACKUP) if BACKUP.exists() else None
    for s in read(LIBRARY)["sounds"]:
        if s.get("url"): continue  # already in a release
        rows.append(("sfx-library/sounds.json", s["id"], "sfx-library/" + s["file"],
                     "sfx-" + s["category"].replace("_", "-"), s["sha256"]))
    for s in read(CATALOG)["sounds"]:
        if not s.get("file"): continue  # already in a release
        long = s["type"] in ("music", "bgm")
        rows.append(("catalog/index.json", s["id"], s["file"],
                     "bgm-" + s["category"].replace("_", "-") if long else "sfx-legacy", s["sha256"]))
    if not rows: return print("Nothing left to move.")
    # Files of an earlier run and files uploaded with the app count too: a release is never overfilled.
    count, names, out = Counter(), set(), []
    known = {(r["list"], r["id"], r["sha256"]): r for r in (saved or {}).get("files", [])}
    taken = {}
    for lst, sid, path, base, h in rows:
        data = (ROOT / path).read_bytes()
        assert sha(data) == h, f"{path}: does not match its sha256"
        name = path.rsplit("/", 1)[1]
        if (lst, sid, h) in known and known[lst, sid, h]["path"] == path:
            tag = known[lst, sid, h]["tag"]
        else:
            n = 1
            while True:
                tag = base if n == 1 else f"{base}-{n}"
                if tag not in taken:
                    rel = release(tag)
                    taken[tag] = {k: v.get("digest") for k, v in assets(rel).items()} if rel else {}
                    count[tag] = len(taken[tag])
                if taken[tag].get(name) == f"sha256:{h}": break
                if count[tag] < LIMIT and name not in taken[tag]:
                    count[tag] += 1
                    break
                n += 1
        assert (tag, name) not in names, f"{tag}/{name} is there twice"
        names.add((tag, name))
        out.append({"list": lst, "id": sid, "path": path, "old_url": RAW + path, "sha256": h, "bytes": len(data),
                    "tag": tag, "asset": name, "new_url": f"{DOWNLOAD}{tag}/{name}"})
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    BACKUP.parent.mkdir(exist_ok=True)
    write(BACKUP, {"note": "Where every sound was before it moved to GitHub Releases. The old files stay in the Git history at this commit.",
                   "created": saved["created"] if saved else now(), "commit": saved["commit"] if saved else commit,
                   "files": [r for r in (saved or {}).get("files", []) if (r["list"], r["id"], r["sha256"]) not in
                             {(o["list"], o["id"], o["sha256"]) for o in out}] + out}, 1)
    print(len(out), dict(Counter(r["tag"] for r in out)))


def upload():
    groups = defaultdict(list)
    for r in read(BACKUP)["files"]: groups[r["tag"]].append(r)
    for tag, rows in groups.items():
        rel = release(tag, True)
        have = assets(rel)
        todo = []
        for r in rows:
            a = have.get(r["asset"])
            if a and a["state"] == "uploaded" and a["size"] == r["bytes"]: continue
            if a and a["state"] != "uploaded": gh("-X", "DELETE", f"repos/{REPO}/releases/assets/{a['id']}")
            elif a: sys.exit(f"{tag}/{r['asset']}: another file has this name")
            todo.append(r)

        def one(r):
            for wait in (10, 30, 60, 120, 300, None):  # GitHub limits how many files are added per hour
                try:
                    a = gh("-X", "POST", "-H", "Content-Type: " + TYPES[Path(r["path"]).suffix],
                           f"https://uploads.github.com/repos/{REPO}/releases/{rel['id']}/assets?name={r['asset']}",
                           "--input", str(ROOT / r["path"]))
                    assert a["name"] == r["asset"] and a["size"] == r["bytes"], a
                    time.sleep(1)
                    return
                except RuntimeError as e:
                    if "already_exists" in str(e): return  # checked by verify
                    if wait is None or "not permitted" in str(e): raise
                    print("retry", r["asset"], str(e)[:120], flush=True)
                    time.sleep(wait)
        with ThreadPoolExecutor(2) as pool: list(pool.map(one, todo))
        print(tag, "uploaded", len(todo), "already there", len(rows) - len(todo), flush=True)


def check(r):
    """Reads the public link without signing in, exactly as the apps do."""
    err = ""
    for i in range(6):
        try:
            with urllib.request.urlopen(r["new_url"], timeout=60) as f:
                if f.status == 200 and sha(f.read()) == r["sha256"]: return None
                err = f"HTTP {f.status} or wrong sha256"
        except Exception as e: err = str(e)
        time.sleep(5 * (i + 1))
    return f"{r['new_url']}: {err}"


def verify():
    rows = read(BACKUP)["files"]
    with ThreadPoolExecutor(8) as pool: bad = [x for x in pool.map(check, rows) if x]
    print(f"{len(rows) - len(bad)} of {len(rows)} release files answer 200 and match their sha256")
    if bad: sys.exit("\n".join(bad))


def link():
    verify()
    by = {(r["list"], r["id"], r["sha256"]): r for r in read(BACKUP)["files"]}
    lib, cat = read(LIBRARY), read(CATALOG)
    moved = 0
    for s in lib["sounds"]:
        if s.get("url"): continue
        r = by["sfx-library/sounds.json", s["id"], s["sha256"]]  # KeyError: the list changed, start again
        # base_url + file is the full link, so apps that are already installed keep working.
        s["file"], s["url"] = f"{r['tag']}/{r['asset']}", r["new_url"]
        moved += 1
    assert all(DOWNLOAD + s["file"] == s["url"] for s in lib["sounds"])
    if moved: lib["base_url"], lib["version"], lib["updated_at"] = DOWNLOAD, lib["version"] + 1, now()
    old = 0
    for i, s in enumerate(cat["sounds"]):
        if not s.get("file"): continue
        r = by["catalog/index.json", s["id"], s["sha256"]]
        new = {}
        for k, v in s.items():
            if k == "file": new.update(url=r["new_url"], asset=r["asset"])
            else: new[k] = v
        cat["sounds"][i] = new
        old += 1
    if old: cat["version"], cat["updatedAt"] = cat["version"] + 1, now()
    for s in lib["sounds"] + cat["sounds"]:
        assert not re.search(r"-\d+$", s["category"]), f"{s['id']}: category {s['category']} has a release number"
    if moved: write(LIBRARY, lib, 1)
    if old: write(CATALOG, cat, 2)
    print(f"{moved} + {old} links changed")


def audio_files():
    """Audio in the repository. The .zip packs in dharmaraj-lab/ are not sounds of the apps."""
    return [p for p in subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
            if Path(p).suffix.lower() in AUDIO and (ROOT / p).exists()]


def todo():
    listed = any(not s.get("url") for s in read(LIBRARY)["sounds"]) or any(s.get("file") for s in read(CATALOG)["sounds"])
    moved = {r["path"] for r in read(BACKUP)["files"]} if BACKUP.exists() else set()
    print("work=" + ("true" if listed or moved & set(audio_files()) else "false"))


def clean():
    verify()
    lib, cat = read(LIBRARY), read(CATALOG)
    used = {"sfx-library/" + s["file"] for s in lib["sounds"] if not s.get("url")} | {s["file"] for s in cat["sounds"] if s.get("file")}
    moved = {r["path"]: r["sha256"] for r in read(BACKUP)["files"]}
    for p in audio_files():
        if p in moved and p not in used and sha((ROOT / p).read_bytes()) == moved[p]: (ROOT / p).unlink()
    left = audio_files()
    print(f"{len(left)} audio files left in the repository", *left, sep="\n")


if __name__ == "__main__":
    {"todo": todo, "plan": plan, "upload": upload, "verify": verify, "link": link, "clean": clean}[sys.argv[1]]()
