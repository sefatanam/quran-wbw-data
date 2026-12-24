#!/usr/bin/env python3
"""Add a word-by-word layer (e.g. bn, en, uccharon_bn, translit_en) from a file you are
licensed to use. Accepts:
  - QUL-style JSON: {"1:1:1": "text", ...}
  - JSON list of {"surah":1,"ayah":1,"word":1,"text":"..."}
  - SQLite with table columns surah_number, ayah_number, word_number, text (QUL export)
  - CSV with header surah,ayah,word,text
Writes sources/wbw/<layer>.json ({"s:a:w": text}); then run build.py --no-fetch.

  python3 scripts/add_wbw_layer.py bn path/to/bengali-wbw.json --source "..." --license "..."
"""
import argparse, csv, json, os, re, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load(path):
    if path.endswith((".db", ".sqlite", ".sqlite3")):
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        for t in tables:
            cols = [r[1] for r in con.execute(f'pragma table_info("{t}")')]
            if {"surah_number", "ayah_number", "word_number", "text"} <= set(cols):
                return {f"{s}:{a}:{w}": x for s, a, w, x in con.execute(
                    f'select surah_number, ayah_number, word_number, text from "{t}"')}
        sys.exit(f"no table with surah_number/ayah_number/word_number/text in {tables}")
    if path.endswith(".csv"):
        with open(path, encoding="utf-8") as f:
            return {f"{r['surah']}:{r['ayah']}:{r['word']}": r["text"] for r in csv.DictReader(f)}
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            if not re.fullmatch(r"\d+:\d+:\d+", k):
                continue
            out[k] = v.get("text") if isinstance(v, dict) else v
        return out
    return {f"{r['surah']}:{r['ayah']}:{r['word']}": r["text"] for r in data}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("layer", help="field name in each word, e.g. bn, en, uccharon_bn, translit_en")
    ap.add_argument("file")
    ap.add_argument("--source", required=True)
    ap.add_argument("--license", required=True, help="licence or written permission reference")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", a.layer):
        sys.exit("layer must be lowercase letters, digits, _")
    layer = load(a.file)
    clean = {k: (v or "").strip() for k, v in layer.items()}
    empty = [k for k, v in clean.items() if not v]
    os.makedirs(os.path.join(ROOT, "sources", "wbw"), exist_ok=True)
    json.dump(clean, open(os.path.join(ROOT, "sources", "wbw", f"{a.layer}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    meta_path = os.path.join(ROOT, "sources", "wbw", "_layers.json")
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    meta[a.layer] = {"source": a.source, "license": a.license, "entries": len(clean)}
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{a.layer}: {len(clean)} words, {len(empty)} empty")

if __name__ == "__main__":
    main()
