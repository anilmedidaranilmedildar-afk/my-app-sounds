# my-app-sounds

Zero-cost audio backend for two Android apps, served by the free **jsDelivr CDN** straight from this public GitHub repo:

1. **Sound Effects app** – SFX tab (`type: "sfx"`) and Music tab (`type: "music"`)
2. **Dharmaraj Smart Screen Record** – screen recorder & video editor (background music + SFX)

Both apps read `catalog/index.json` at runtime. New sounds and new categories show up without a Play Store update.

> **No tokens, passwords or keys may ever be committed here.** This repo is public. The validation workflow fails the build if anything that looks like a GitHub token or private key is added.

---

## Where the audio is: GitHub Releases

Audio is kept in **GitHub Releases**, not in the repository. The lists stay in the repository.

| Release tag | Sounds | Listed in |
|---|---|---|
| `sfx-<category>` (`sfx-comedy`, `sfx-ui-tech`, ...) | SFX library | `sfx-library/sounds.json` |
| `sfx-legacy` | older sound effects | `catalog/index.json` (`url` + `asset`) |
| `bgm-<category>` | music over 60 seconds | `catalog/index.json` (`url` + `asset`) |
| `audio-assets` | the first music upload | `catalog/index.json` |

- A release holds at most 1,000 files. From 950 files on, new ones go to `<tag>-2`, `<tag>-3` and so on. The number is **only** in the tag: `category` always stays the plain name.
- In `sounds.json` the link is `base_url` + `file`; `url` holds the same full link.
- `version` goes up by one with every change of a list.
- `catalog/backup/before_releases.json` lists every sound's old path, old link and sha256. It is written by the workflow **Move audio to GitHub Releases** (started by hand), which deletes the old files only after every release file was checked.

The notes below about `sounds/` folders and `part_N` describe the older layout, before the move.

## Repository layout

```
catalog/
  index.json        # single source of truth: every sound, both apps read this
  settings.json     # non-secret rules for the uploader app (limits, extensions, URLs)
sounds/
  sfx/<category>/part_1/<file>.mp3     # short sound effects, max 1 MB each
  music/<category>/part_1/<file>.mp3   # background music (5–6 min), max 8 MB each
scripts/
  validate_catalog.py                  # run by CI and locally
.github/workflows/validate.yml         # runs the validator on every push / pull request
CREDITS.md                             # license + source of every sound
```

Rules (enforced by CI):

- `<type>` is `sfx` or `music`.
- `<category>` and file names are lowercase `snake_case`: `a-z`, `0-9` and `_` only, no spaces.
- Audio lives only in `sounds/<type>/<category>/part_N/`. No other sub-folders.
- Allowed extensions: `mp3`, `m4a`, `ogg`.
- SFX ≤ 1 MB (1,048,576 bytes). Music ≤ 8 MB (8,388,608 bytes). Music is recommended at **96–128 kbps MP3**: a 6-minute track at 128 kbps is about 5.8 MB.
- At most 1,000 files per `part_N` folder.
- Do **not** use Git LFS. jsDelivr and raw GitHub would serve LFS pointer stubs instead of the audio.

---

## How the apps fetch sounds

| What | URL |
|---|---|
| Catalog (CDN) | `https://cdn.jsdelivr.net/gh/anilmedidaranilmedildar-afk/my-app-sounds@main/catalog/index.json` |
| Catalog (fallback) | `https://raw.githubusercontent.com/anilmedidaranilmedildar-afk/my-app-sounds/main/catalog/index.json` |
| A sound | `baseUrl + file`, e.g. `https://cdn.jsdelivr.net/gh/anilmedidaranilmedildar-afk/my-app-sounds@main/sounds/sfx/comedy/part_1/comedy_funny_link_3.mp3` |

Recommended app behaviour (tuned for 3–4 GB RAM phones):

1. Download `index.json` and keep the last good copy on disk. If the network fails, use the cached copy.
2. Build categories dynamically by grouping `sounds` on `type` + `category`. Never hard-code category lists.
3. Download a sound only when the user previews or uses it. Save it in the app cache under its `sha256` and re-download only if `sha256` changes.
4. Play from the cached file (stream for music). Don't load whole music files into memory.
5. If a `baseUrl` request fails (or returns 403 / "package size exceeded"), retry with `fallbackBaseUrl`.
6. Ignore unknown fields and unknown `type` values, so older app versions keep working when the schema grows.

**Cache freshness:** jsDelivr caches `@main` URLs for up to ~12 hours, so a new upload may take a while to appear. To make the catalog update immediately after an upload, the uploader can call the free purge URL: `https://purge.jsdelivr.net/gh/anilmedidaranilmedildar-afk/my-app-sounds@main/catalog/index.json`. Audio files never change once uploaded (a new file gets a new name), so they never need purging.

**Size limit warning:** jsDelivr is reported not to serve GitHub repos larger than **50 MB** in total, or single files over **20 MB**. Check the current limits in jsDelivr's documentation. A growing music library will exceed 50 MB quickly (about 6–8 tracks). When that happens, the apps must use `fallbackBaseUrl` (raw.githubusercontent.com). That host is free but has no CDN and is rate-limited, which is fine for moderate traffic with on-device caching. Larger catalogs may need music split into its own repo, or GitHub Releases. Because every URL is built from `baseUrl`/`fallbackBaseUrl` in `index.json`, switching hosts needs no app update.

---

## `catalog/index.json` schema (v1)

```json
{
  "version": 1,
  "updatedAt": "2026-12-21T05:36:37Z",
  "baseUrl": "https://cdn.jsdelivr.net/gh/anilmedidaranilmedildar-afk/my-app-sounds@main/",
  "fallbackBaseUrl": "https://raw.githubusercontent.com/anilmedidaranilmedildar-afk/my-app-sounds/main/",
  "sounds": [
    {
      "id": "comedy_funny_link_3",
      "title": "Comedy Funny Link",
      "type": "sfx",
      "category": "comedy",
      "file": "sounds/sfx/comedy/part_1/comedy_funny_link_3.mp3",
      "durationMs": 1306,
      "sizeBytes": 21230,
      "sha256": "c4dadbc0…",
      "license": "unknown",
      "source": "…",
      "tags": ["comedy", "funny"]
    }
  ]
}
```

| Field | Rule |
|---|---|
| `version` | Integer, goes up by one with every change. |
| `updatedAt` | ISO-8601 UTC time of the last catalog change, e.g. `2026-12-21T05:36:37Z`. |
| `id` | Unique, lowercase `snake_case`. Normally the file name without its extension. |
| `type` | `sfx` or `music`. |
| `category` | Logical category, lowercase `snake_case`. **The same value for every `part_N` shard.** |
| `file` | Relative path `sounds/<type>/<category>/part_N/<name>.<ext>`. |
| `durationMs`, `sizeBytes` | Integers. `sizeBytes` must match the real file size. |
| `sha256` | Lowercase hex SHA-256 of the file bytes. Must be unique across the catalog. |
| `license` | One of `settings.json` → `allowedLicenses` (`original`, `cc0`, `cc_by`, `pixabay`, `licensed`, `unknown`). |
| `source` | Where the sound came from (URL, author, "recorded by me"…). |
| `tags` | List of strings for search. |

---

## Uploader App Contract

The future private **Uploader Android app** is the only thing that writes to this repo. It must follow these rules.

### 1. Authentication

- Use a **fine-grained personal access token** with **Repository access: only `my-app-sounds`** and **Permissions → Contents: Read and write**. Grant nothing else.
- The token is stored **only inside the uploader app**: in Android Keystore-backed encrypted storage, unlocked with a **biometric prompt**. Never write it to this repo, a JSON file, logs, crash reports, or the two public apps.
- Give the token an expiry date and rotate it. If it ever leaks, revoke it immediately in GitHub → Settings → Developer settings.
- All writes go through the **GitHub Contents API**: `PUT /repos/anilmedidaranilmedildar-afk/my-app-sounds/contents/{path}` with a base64 `content`, a `message` and the `branch` (`main`).

### 2. Read config before every upload

1. `GET /contents/catalog/settings.json` → apply `maxFilesPerFolder`, `maxSfxBytes`, `maxMusicBytes`, `allowedExtensions`, `allowedLicenses`.
2. `GET /contents/catalog/index.json` → decode it and **save the returned `sha`** of the file. This sha is needed to update the catalog safely.

### 3. Validate the file on the phone

1. Extension must be in `allowedExtensions`.
2. Size must be ≤ `maxSfxBytes` (sfx) or ≤ `maxMusicBytes` (music). Reject larger files; suggest re-encoding music at 96–128 kbps.
3. Compute **`sizeBytes`**, **`durationMs`** (e.g. `MediaMetadataRetriever`) and **`sha256`** of the exact bytes being uploaded.
4. **Reject duplicates:** if any entry in `index.json` already has the same `sha256`, stop and show that entry.
5. Require a `license` and `source`, and add them to `CREDITS.md`.

### 4. Dynamic categories

- Sanitize whatever the user types: lowercase → replace any run of characters outside `a-z0-9` with `_` → trim leading/trailing `_`. Example: `"Funny Sounds!!"` → `funny_sounds`. Reject an empty result.
- Sanitize the file name the same way, keeping the extension (lowercase). Example: `"Boom Hit 01.MP3"` → `boom_hit_01.mp3`.
- A new category needs no setup. Uploading to `sounds/<type>/<category>/part_1/<filename>` creates the folders. Categories in the apps come from `index.json`, so they appear automatically.

### 5. Auto-sharding (`part_N`)

1. Find the highest existing shard: `GET /contents/sounds/<type>/<category>` and list the `part_N` folders (404 = new category → `part_1`).
2. Count audio files in the highest `part_N` (`GET /contents/sounds/<type>/<category>/part_N`). Ignore `.gitkeep`.
3. If the count is **≥ `maxFilesPerFolder` (1000)**, target `part_(N+1)`. Otherwise use `part_N`.
4. The catalog entry keeps the **same logical `category`**. Only the `file` path changes, e.g. `sounds/sfx/comedy/part_2/new_laugh.mp3` still has `"category": "comedy"`.
5. If the target file path already exists, add a numeric suffix (`_2`, `_3`…) to the file name. Never overwrite audio.

### 6. Upload order (audio first, catalog last)

1. `PUT` the audio file to its final path (no `sha` field, because it is a new file).
2. Append the new entry to `sounds`, set `updatedAt` to the current UTC time, and `PUT catalog/index.json` **with the `sha` saved in step 2**. Write JSON with 2-space indentation, UTF-8, `\n` line endings.
3. If GitHub answers **409 Conflict** (or 422 sha mismatch), someone else changed the catalog. Re-`GET index.json`, re-apply the new entry to the fresh copy (re-check duplicate `sha256`), and retry with the new `sha`. **Never** retry blindly with the old content, which would erase the other change.
4. Optionally purge the jsDelivr cache for `catalog/index.json` (see above).
5. If the catalog update finally fails, the uploaded audio is just an unlisted file (CI shows a warning). Retrying the catalog step fixes it.

### 7. Editing and deleting

- Edits (title, tags, license) follow the same rule: read `index.json` + `sha`, modify, write with that `sha`.
- Deleting a sound should first remove it from `index.json`, then delete the file (`DELETE /contents/{path}` with the file's own `sha`). The uploader should require confirmation for deletes.

### 8. CI is the safety net

Every push runs `.github/workflows/validate.yml`, which checks:

- `catalog/index.json` and `catalog/settings.json` are valid JSON with all required fields
- every listed file exists, and its `sizeBytes` and `sha256` match the real bytes
- category, folder and file names are lowercase `snake_case` with no spaces, in `sounds/<type>/<category>/part_N/`
- no duplicate `sha256` or `id`
- sfx ≤ 1 MB and music ≤ 8 MB
- no `part_N` folder holds more than 1,000 files (warning at 90%)
- no tokens or private keys are committed

A red ❌ on the repo's Actions tab means the last upload broke a rule. Fix it before the apps pick it up.

Run it locally with `python3 scripts/validate_catalog.py` (Python 3, no extra packages).

---

## Backup

The older repo `Myappsounds` is kept untouched as a backup. Its `comedy_funny_link_3.mp3` was copied here byte-for-byte (same sha256).
