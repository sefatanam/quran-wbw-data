#!/usr/bin/env python3
"""Rebuild the quran-wbw-data JSON from its sources.

Layers this script builds (all allowed in a public repo, with credit):
  - Arabic Uthmani text, split into words      <- Tanzil (sources/tanzil/quran-uthmani.txt)
  - Bangla ayah translation (Rowwad Center)    <- QuranEnc API
  - English ayah translation (Saheeh Intl)     <- QuranEnc API
Optional word layers are merged by scripts/add_wbw_layer.py once you have
permission for them (see SOURCES.md). Uses only the Python standard library.

Usage:
  python3 scripts/build.py                 # fetch QuranEnc, build, validate
  python3 scripts/build.py --no-fetch      # rebuild from sources/quranenc cache
  python3 scripts/build.py --surahs 1,112  # partial build (skips total checks)
"""
import argparse, hashlib, json, os, re, sys, time, unicodedata, urllib.request, zipfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "sources")
DATA = os.path.join(ROOT, "data")
QURANENC = "https://quranenc.com/api/v1"
TRANSLATIONS = {"bn": "bengali_rwwad", "en": "english_saheeh"}
TOTAL_SURAHS, TOTAL_AYAT = 114, 6236
# Ayat per surah (Hafs, 6236 total), used to check every source.
AYAH_COUNTS = [7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,
 112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,
 18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,31,50,
 40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6]
assert len(AYAH_COUNTS) == 114 and sum(AYAH_COUNTS) == 6236

def is_mark_only(tok):
    """True for tokens made only of Quranic annotation signs (waqf marks, rub el hizb, sajdah)."""
    return all(unicodedata.category(c) in ("Mn", "Me", "So", "Po") or 0x06D6 <= ord(c) <= 0x06ED for c in tok)

def split_words(text):
    """Split an Uthmani ayah into words. Stand-alone pause/section marks are kept on a
    neighbouring word (field 'marks') so word positions line up with word-by-word data."""
    words, pending = [], []
    for tok in text.split():
        if is_mark_only(tok):
            if tok == "\u06DE" or not words:      # rub el hizb opens an ayah -> next word
                pending.append(tok)
            else:
                words[-1]["marks"].append(tok)
            continue
        words.append({"arabic": tok, "marks": pending}); pending = []
    return words

def has_bismillah_prefix(text):
    """True if the text starts with the Bismillah. Compares base letters only (95:1 and 97:1 carry a shadda)."""
    letters = "".join(c for c in text if unicodedata.category(c) == "Lo")
    return letters.startswith("\u0628\u0633\u0645\u0671\u0644\u0644\u0647\u0671\u0644\u0631\u062d\u0645")

def split_header(s, a, text):
    """Tanzil's text file puts the Bismillah in front of ayah 1 of every surah except 1 and 9.
    It is not part of that ayah (AGENTS.md 4.1), so return (had_header, ayah text); the rest stays verbatim."""
    if a == 1 and s not in (1, 9) and has_bismillah_prefix(text):
        parts = text.split(" ", 4)
        return True, parts[4] if len(parts) == 5 else ""
    return False, text

def write_tanzil_notice(path):
    """Tanzil's terms: its copyright notice must accompany files derived from the text."""
    with open(path, encoding="utf-8") as f:
        notice = "".join(line for line in f if line.startswith("#"))
    with open(os.path.join(DATA, "TANZIL-NOTICE.txt"), "w", encoding="utf-8") as f:
        f.write(notice)

def read_tanzil(path):
    ayat = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            s, a, text = line.split("|", 2)
            ayat[(int(s), int(a))] = text.lstrip("\ufeff")
    return ayat

def get_json(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "quran-wbw-data-build/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

def fetch_quranenc(surahs, fetch):
    versions = {}
    for lang, key in TRANSLATIONS.items():
        d = os.path.join(SRC, "quranenc", key); os.makedirs(d, exist_ok=True)
        meta_path = os.path.join(d, "_meta.json")
        if fetch:
            lst = get_json(f"{QURANENC}/translations/list/{lang}")
            meta = next((t for t in lst.get("translations", []) if t.get("key") == key), None)
            if meta is None:
                sys.exit(f"QuranEnc no longer lists '{key}' for {lang}; stop and check the source")
            json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            for s in surahs:
                res = get_json(f"{QURANENC}/translation/sura/{key}/{s}")
                json.dump(res, open(os.path.join(d, f"{s:03}.json"), "w", encoding="utf-8"), ensure_ascii=False)
                time.sleep(0.3)
        meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
        versions[lang] = {"key": key, "title": meta.get("title"), "version": meta.get("version"),
                          "last_update": meta.get("last_update"), "source": "QuranEnc.com"}
    return versions

def load_translation(key, s):
    res = json.load(open(os.path.join(SRC, "quranenc", key, f"{s:03}.json"), encoding="utf-8"))
    return {int(r["aya"]): r for r in res["result"]}

def load_word_layers():
    """Word layers merged earlier by add_wbw_layer.py live in sources/wbw/<layer>.json."""
    layers, wbw = {}, os.path.join(SRC, "wbw")
    if not os.path.isdir(wbw):   # git does not keep the empty folder in a fresh clone
        return layers
    for fn in sorted(os.listdir(wbw)):
        if fn.endswith(".json") and not fn.startswith("_"):
            layers[fn[:-5]] = json.load(open(os.path.join(SRC, "wbw", fn), encoding="utf-8"))
    return layers

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tanzil", default=os.path.join(SRC, "tanzil", "quran-uthmani.txt"))
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--surahs", help="comma list, e.g. 1,112 (partial build)")
    args = ap.parse_args()
    surahs = [int(x) for x in args.surahs.split(",")] if args.surahs else list(range(1, 115))
    full = len(surahs) == 114

    if not os.path.exists(args.tanzil):
        sys.exit(f"missing {args.tanzil}: the owner downloads it from https://tanzil.net/download (AGENTS.md 4.1)")
    arabic = read_tanzil(args.tanzil)
    versions = fetch_quranenc(surahs, not args.no_fetch)
    layers = load_word_layers()
    report = {"errors": [], "warnings": [], "gaps": {}}
    os.makedirs(os.path.join(DATA, "surahs"), exist_ok=True)
    total_words, total_ayat, headers, combined = 0, 0, 0, []
    write_tanzil_notice(args.tanzil)

    for s in surahs:
        trans = {lang: load_translation(key, s) for lang, key in TRANSLATIONS.items()}
        ayat = []
        for a in range(1, AYAH_COUNTS[s - 1] + 1):
            text = arabic.get((s, a))
            if text is None:
                report["errors"].append(f"{s}:{a} missing in Tanzil text"); continue
            had_header, text = split_header(s, a, text)
            headers += had_header
            words = split_words(text)
            if not words:
                report["errors"].append(f"{s}:{a} has no Arabic words"); continue
            for i, w in enumerate(words, 1):
                w_key = f"{s}:{a}:{i}"
                w_out = {"position": i, "arabic": w["arabic"]}
                if w["marks"]:
                    w_out["marks"] = w["marks"]
                for name, layer in layers.items():
                    v = layer.get(w_key)
                    w_out[name] = v
                    if not v:
                        report["gaps"].setdefault(name, []).append(w_key)
                words[i - 1] = w_out
            for name, layer in layers.items():   # layer has words beyond our split -> count mismatch
                if layer.get(f"{s}:{a}:{len(words) + 1}"):
                    report["errors"].append(f"{s}:{a} layer '{name}' has more words than the Arabic ({len(words)})")
            entry = {"ayah": a, "key": f"{s}:{a}", "arabic": text, "translation": {}, "footnotes": {}, "words": words}
            for lang, rows in trans.items():
                r = rows.get(a)
                if not r or not r.get("translation", "").strip():
                    report["errors"].append(f"{s}:{a} empty {lang} translation"); continue
                entry["translation"][lang] = r["translation"]
                if r.get("footnotes"):
                    entry["footnotes"][lang] = r["footnotes"]
            ayat.append(entry); total_words += len(words); total_ayat += 1
        for lang, rows in trans.items():
            if len(rows) != AYAH_COUNTS[s - 1]:
                report["errors"].append(f"surah {s}: {lang} has {len(rows)} ayat, expected {AYAH_COUNTS[s - 1]}")
        doc = {"surah": s, "ayah_count": AYAH_COUNTS[s - 1], "ayat": ayat}
        with open(os.path.join(DATA, "surahs", f"{s:03}.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        combined.append(doc)

    if full:
        if headers not in (0, 112):   # all or none; anything else means the source format changed
            report["errors"].append(f"Bismillah header found on {headers} surahs, expected 112")
        if total_ayat != TOTAL_AYAT:
            report["errors"].append(f"total ayat {total_ayat}, expected {TOTAL_AYAT}")
        if len(combined) != TOTAL_SURAHS:
            report["errors"].append(f"total surahs {len(combined)}, expected {TOTAL_SURAHS}")
        with open(os.path.join(DATA, "quran.json"), "w", encoding="utf-8") as f:
            json.dump({"surahs": combined}, f, ensure_ascii=False, separators=(",", ":"))

    # Manifest: the app downloads this first and only fetches files whose sha256 changed.
    files = []
    for fn in sorted(os.listdir(os.path.join(DATA, "surahs"))):
        p = os.path.join(DATA, "surahs", fn)
        files.append({"path": f"data/surahs/{fn}", "sha256": sha256(p), "bytes": os.path.getsize(p)})
    content_hash = hashlib.sha256("".join(f["sha256"] for f in files).encode()).hexdigest()[:16]
    mpath = os.path.join(ROOT, "manifest.json")
    old = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}
    now = datetime.now(timezone.utc)
    same = old.get("content_hash") == content_hash   # unchanged content -> identical manifest, no weekly commit
    version = old["version"] if same else now.strftime("%Y.%m.%d.%H%M")
    generated_at = old["generated_at"] if same else now.isoformat(timespec="seconds")
    bundle = os.path.join(ROOT, "dist", "quran-wbw-data.zip")
    if full:
        os.makedirs(os.path.dirname(bundle), exist_ok=True)
        with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files + [{"path": "data/TANZIL-NOTICE.txt"}]:
                info = zipfile.ZipInfo(f["path"])   # fixed date, so equal content gives an equal zip
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                with open(os.path.join(ROOT, f["path"]), "rb") as src:
                    z.writestr(info, src.read())
    manifest = {
        "schema": 1, "version": version, "content_hash": content_hash,
        "generated_at": generated_at,
        "counts": {"surahs": len(combined), "ayat": total_ayat, "words": total_words},
        "layers": {"arabic": {"source": "Tanzil Quran Text (Uthmani)", "url": "https://tanzil.net"},
                   "translation": versions,
                   "words": sorted(layers)},
        "files": files,
    }
    if full:
        manifest["bundle"] = {"path": "dist/quran-wbw-data.zip", "sha256": sha256(bundle), "bytes": os.path.getsize(bundle)}
    json.dump(manifest, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    report["counts"] = manifest["counts"]
    report["gaps"] = {k: {"count": len(v), "first": v[:20]} for k, v in report["gaps"].items()}
    json.dump(report, open(os.path.join(ROOT, "validation-report.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(report["counts"]), f"errors={len(report['errors'])}", f"version={version}")
    for e in report["errors"][:30]:
        print("ERROR", e)
    sys.exit(1 if report["errors"] else 0)

if __name__ == "__main__":
    main()
