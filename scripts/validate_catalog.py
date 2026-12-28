#!/usr/bin/env python3
"""Validate catalog/index.json, sfx-library/sounds.json, catalog/settings.json and the sounds/ tree.

Sounds live in GitHub Releases ("url" + "asset"). Entries with "file" are still in the repository.

Standard library only. Run from the repository root:

    python3 scripts/validate_catalog.py

Exit code 0 = valid (warnings allowed), 1 = errors found.
"""

import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INDEX_PATH = os.path.join(ROOT, "catalog", "index.json")
SETTINGS_PATH = os.path.join(ROOT, "catalog", "settings.json")

SNAKE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
PART = re.compile(r"^part_([1-9][0-9]*)$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
LIBRARY_PATH = os.path.join(ROOT, "sfx-library", "sounds.json")
DOWNLOAD = "https://github.com/anilmedidaranilmedildar-afk/my-app-sounds/releases/download/"
RELEASE_FILE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*/[A-Za-z0-9._-]+\.(?:ogg|m4a|mp3|wav)$")
OVERFLOW = re.compile(r"-[0-9]+$")
ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")

SETTINGS_REQUIRED = {
    "maxFilesPerFolder": int,
    "maxSfxBytes": int,
    "maxMusicBytes": int,
    "allowedExtensions": list,
    "cdnBaseUrl": str,
}
INDEX_REQUIRED = {"version": int, "updatedAt": str, "baseUrl": str, "sounds": list}
SOUND_REQUIRED = {
    "id": str,
    "title": str,
    "type": str,
    "category": str,
    "file": str,
    "durationMs": int,
    "sizeBytes": int,
    "sha256": str,
    "license": str,
    "source": str,
    "tags": list,
}

# Patterns that look like credentials. The repo must never contain any.
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"gho_[A-Za-z0-9]{36}"),
    re.compile(r"ghs_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{60,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]
TEXT_EXTS = {".json", ".md", ".yml", ".yaml", ".py", ".txt", ".properties", ".xml", ".sh", ""}

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def load_json(path):
    rel = os.path.relpath(path, ROOT)
    if not os.path.isfile(path):
        err(f"{rel}: file is missing")
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        err(f"{rel}: invalid JSON ({exc})")
        return None


def check_fields(obj, required, where):
    ok = True
    for key, typ in required.items():
        if key not in obj:
            err(f"{where}: missing required field '{key}'")
            ok = False
        elif typ is int and (isinstance(obj[key], bool) or not isinstance(obj[key], int)):
            err(f"{where}: '{key}' must be an integer")
            ok = False
        elif typ is not int and not isinstance(obj[key], typ):
            err(f"{where}: '{key}' must be of type {typ.__name__}")
            ok = False
    return ok


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_settings(settings):
    if not isinstance(settings, dict):
        err("catalog/settings.json: top level must be an object")
        return None
    if not check_fields(settings, SETTINGS_REQUIRED, "catalog/settings.json"):
        return None
    for key in ("maxFilesPerFolder", "maxSfxBytes", "maxMusicBytes"):
        if settings[key] <= 0:
            err(f"catalog/settings.json: '{key}' must be > 0")
    exts = settings["allowedExtensions"]
    if not exts or not all(isinstance(e, str) and SNAKE.match(e) for e in exts):
        err("catalog/settings.json: 'allowedExtensions' must be lowercase strings without dots")
    if not settings["cdnBaseUrl"].startswith("https://") or not settings["cdnBaseUrl"].endswith("/"):
        err("catalog/settings.json: 'cdnBaseUrl' must start with https:// and end with /")
    return settings


def validate_index(index, settings):
    if not isinstance(index, dict):
        err("catalog/index.json: top level must be an object")
        return []
    if not check_fields(index, INDEX_REQUIRED, "catalog/index.json"):
        return []
    if index["version"] < 1:
        err("catalog/index.json: 'version' must be >= 1")
    if not ISO_UTC.match(index["updatedAt"]):
        err("catalog/index.json: 'updatedAt' must be an ISO-8601 UTC timestamp like 2026-01-31T12:00:00Z")
    for key in ("baseUrl", "fallbackBaseUrl"):
        url = index.get(key)
        if url is not None and (not url.startswith("https://") or not url.endswith("/")):
            err(f"catalog/index.json: '{key}' must start with https:// and end with /")
    if index["baseUrl"] != settings["cdnBaseUrl"]:
        warn("catalog/index.json 'baseUrl' differs from catalog/settings.json 'cdnBaseUrl'")

    allowed_types = settings.get("allowedTypes", ["sfx", "music"])
    allowed_exts = set(settings["allowedExtensions"])
    allowed_licenses = settings.get("allowedLicenses")
    limits = {"sfx": settings["maxSfxBytes"], "music": settings["maxMusicBytes"]}

    listed_files = []
    ids = Counter()
    hashes = defaultdict(list)
    files_seen = Counter()

    for i, item in enumerate(index["sounds"]):
        where = f"sounds[{i}]"
        if not isinstance(item, dict):
            err(f"{where}: must be an object")
            continue
        if "id" in item:
            where = f"sounds[{i}] (id={item['id']!r})"
        released = "url" in item
        required = {k: t for k, t in SOUND_REQUIRED.items() if not (released and k in ("file", "license"))}
        if not check_fields(item, required, where):
            continue
        if released:
            validate_released(item, where)
            ids[item["id"]] += 1
            hashes[item["sha256"]].append(item["id"])
            continue

        ids[item["id"]] += 1
        if not SNAKE.match(item["id"]):
            err(f"{where}: 'id' must be lowercase snake_case")
        if not item["title"].strip():
            err(f"{where}: 'title' must not be empty")

        typ, cat, rel = item["type"], item["category"], item["file"]
        if typ not in allowed_types:
            err(f"{where}: 'type' must be one of {allowed_types}")
        if not SNAKE.match(cat):
            err(f"{where}: 'category' {cat!r} must be lowercase snake_case")

        if allowed_licenses is not None and item["license"] not in allowed_licenses:
            err(f"{where}: 'license' {item['license']!r} not in settings allowedLicenses")
        elif item["license"] == "unknown":
            warn(f"{where}: license is 'unknown' - confirm and record it in CREDITS.md before Play Store release")

        if not all(isinstance(t, str) for t in item["tags"]):
            err(f"{where}: 'tags' must be a list of strings")
        if item["durationMs"] <= 0:
            err(f"{where}: 'durationMs' must be > 0")
        if item["sizeBytes"] <= 0:
            err(f"{where}: 'sizeBytes' must be > 0")

        sha = item["sha256"]
        if not SHA256.match(sha):
            err(f"{where}: 'sha256' must be 64 lowercase hex characters")
        hashes[sha].append(item["id"])

        # Path layout: sounds/<type>/<category>/part_N/<snake_name>.<ext>
        parts = rel.split("/")
        if " " in rel or "\\" in rel or rel.startswith("/") or ".." in parts:
            err(f"{where}: 'file' {rel!r} must be a clean relative path with no spaces")
            continue
        if len(parts) != 5 or parts[0] != "sounds":
            err(f"{where}: 'file' must look like sounds/<type>/<category>/part_N/<name>.<ext>")
            continue
        _, p_type, p_cat, p_part, fname = parts
        if p_type != typ:
            err(f"{where}: path type folder {p_type!r} does not match 'type' {typ!r}")
        if p_cat != cat:
            err(f"{where}: path category folder {p_cat!r} does not match 'category' {cat!r}")
        if not PART.match(p_part):
            err(f"{where}: shard folder {p_part!r} must be part_1, part_2, ...")
        stem, dot, ext = fname.rpartition(".")
        if not dot or not SNAKE.match(stem):
            err(f"{where}: filename {fname!r} must be lowercase snake_case")
        if ext not in allowed_exts:
            err(f"{where}: extension {ext!r} not in allowedExtensions {sorted(allowed_exts)}")

        files_seen[rel] += 1
        listed_files.append(rel)

        abs_path = os.path.join(ROOT, rel)
        if not os.path.isfile(abs_path):
            err(f"{where}: listed file does not exist: {rel}")
            continue
        actual_size = os.path.getsize(abs_path)
        if actual_size != item["sizeBytes"]:
            err(f"{where}: sizeBytes {item['sizeBytes']} != actual size {actual_size}")
        limit = limits.get(typ)
        if limit is not None and actual_size > limit:
            err(f"{where}: {typ} file is {actual_size} bytes, over the {limit}-byte limit")
        actual_sha = sha256_of(abs_path)
        if actual_sha != sha:
            err(f"{where}: sha256 does not match file contents (actual {actual_sha})")

    for dup_id, n in ids.items():
        if n > 1:
            err(f"duplicate id {dup_id!r} appears {n} times")
    for sha, owners in hashes.items():
        if len(owners) > 1:
            err(f"duplicate sha256 {sha[:12]}... shared by ids {owners}")
    for rel, n in files_seen.items():
        if n > 1:
            err(f"file {rel} is listed {n} times")
    return listed_files


def validate_released(item, where):
    url = item["url"]
    if not isinstance(url, str) or not url.startswith(DOWNLOAD) or not RELEASE_FILE.match(url[len(DOWNLOAD):]):
        err(f"{where}: 'url' {url!r} is not a release file of this repository")
    elif url.rsplit("/", 1)[1] != item.get("asset"):
        err(f"{where}: 'asset' is not the file name in 'url'")
    if item["type"] not in ("sfx", "music", "bgm"):
        err(f"{where}: unknown 'type' {item['type']!r}")
    if OVERFLOW.search(item["category"]):
        err(f"{where}: 'category' {item['category']!r} has a release number; use the plain name")
    if not SHA256.match(item["sha256"]):
        err(f"{where}: 'sha256' must be 64 lowercase hex characters")
    if item["durationMs"] <= 0 or item["sizeBytes"] <= 0:
        err(f"{where}: 'durationMs' and 'sizeBytes' must be > 0")


def validate_library():
    lib = load_json(LIBRARY_PATH)
    if not isinstance(lib, dict) or not isinstance(lib.get("sounds"), list):
        err("sfx-library/sounds.json: 'sounds' must be a list")
        return
    released = lib.get("base_url") == DOWNLOAD
    names = {c.get("id") for c in lib.get("categories", [])}
    ids = Counter(s.get("id") for s in lib["sounds"])
    for s in lib["sounds"]:
        where = f"sounds.json (id={s.get('id')!r})"
        if ids[s.get("id")] > 1:
            err(f"{where}: duplicate id")
        if s.get("category") not in names or OVERFLOW.search(str(s.get("category"))):
            err(f"{where}: category {s.get('category')!r} is not one of the categories")
        if not SHA256.match(str(s.get("sha256"))):
            err(f"{where}: 'sha256' must be 64 lowercase hex characters")
        file = str(s.get("file"))
        if released:
            if s.get("url") != DOWNLOAD + file or not RELEASE_FILE.match(file):
                err(f"{where}: base_url + 'file' must be the release link in 'url'")
        elif not os.path.isfile(os.path.join(ROOT, "sfx-library", file)):
            err(f"{where}: listed file does not exist: {file}")


def validate_tree(listed_files, settings):
    sounds_root = os.path.join(ROOT, "sounds")
    if not os.path.isdir(sounds_root):
        err("sounds/ folder is missing")
        return
    allowed_exts = set(settings["allowedExtensions"])
    max_files = settings["maxFilesPerFolder"]
    listed = set(listed_files)

    for dirpath, dirnames, filenames in os.walk(sounds_root):
        rel_dir = os.path.relpath(dirpath, ROOT).replace(os.sep, "/")
        depth = rel_dir.count("/")  # sounds=0, sounds/sfx=1, .../cat=2, .../part_N=3
        for d in dirnames:
            if depth == 0 and d not in settings.get("allowedTypes", ["sfx", "music"]):
                err(f"{rel_dir}/{d}: unknown type folder")
            elif depth == 1 and not SNAKE.match(d):
                err(f"{rel_dir}/{d}: category folder must be lowercase snake_case")
            elif depth == 2 and not PART.match(d):
                err(f"{rel_dir}/{d}: shard folder must be part_1, part_2, ...")
            elif depth >= 3:
                err(f"{rel_dir}/{d}: no sub-folders allowed inside part_N")

        audio = []
        for f in filenames:
            rel = f"{rel_dir}/{f}"
            if f == ".gitkeep":
                continue
            if rel not in listed:
                # Not used by the apps, e.g. waiting to be deleted after the move to the releases.
                warn(f"{rel}: file exists but is not listed in catalog/index.json")
                continue
            stem, dot, ext = f.rpartition(".")
            if " " in f or not dot or not SNAKE.match(stem) or ext != ext.lower():
                err(f"{rel}: filename must be lowercase snake_case with no spaces")
            if ext not in allowed_exts:
                err(f"{rel}: extension not in allowedExtensions")
                continue
            if depth != 3:
                err(f"{rel}: audio must live in sounds/<type>/<category>/part_N/")
            audio.append(f)

        if depth == 3:
            n = len(audio)
            if n > max_files:
                err(f"{rel_dir}: {n} files exceeds maxFilesPerFolder ({max_files}); move new files to the next part_N")
            elif n >= int(max_files * 0.9):
                warn(f"{rel_dir}: {n}/{max_files} files - nearly full, next uploads should go to the next part_N")


def scan_for_secrets():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "sounds")]
        for f in filenames:
            path = os.path.join(dirpath, f)
            if os.path.splitext(f)[1].lower() not in TEXT_EXTS:
                continue
            try:
                with open(path, encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
            except OSError:
                continue
            for pat in SECRET_PATTERNS:
                if pat.search(text):
                    err(f"{os.path.relpath(path, ROOT)}: looks like it contains a secret/token - remove it and revoke the token")
                    break


def main():
    settings = validate_settings(load_json(SETTINGS_PATH))
    index = load_json(INDEX_PATH)
    if settings is not None and index is not None:
        listed = validate_index(index, settings)
        validate_tree(listed, settings)
    validate_library()
    scan_for_secrets()

    for w in warnings:
        print(f"::warning::{w}" if os.environ.get("GITHUB_ACTIONS") else f"WARNING: {w}")
    for e in errors:
        print(f"::error::{e}" if os.environ.get("GITHUB_ACTIONS") else f"ERROR: {e}")
    count = len(index.get("sounds", [])) if isinstance(index, dict) else 0
    print(f"\nChecked {count} catalog entries: {len(errors)} error(s), {len(warnings)} warning(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
