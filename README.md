# quran-wbw-data

Quran data for a Bangla reel-style Quran app: every ayah with Arabic (Uthmani), Bangla and
English translations, split into words so word-by-word layers (Bangla meaning, English
meaning, Bangla uccharon) can be added as licences allow.

- `data/surahs/001.json … 114.json`: one file per surah (schema in AGENTS.md)
- `data/quran.json`: everything in one file
- `manifest.json`: version, sha256 of every file. The app reads this to update itself
- `dist/quran-wbw-data.zip`: full bundle (also attached to each GitHub Release)
- `scripts/build.py`: rebuilds everything and writes `validation-report.json`
- `scripts/add_wbw_layer.py`: adds a licensed word-by-word layer
- `ios/`: updater, data loader and example ayah and credits views for the iOS app
- `SOURCES.md`: every source checked, with licences

## Run it on your computer

1. Install Python 3.9+, git and the GitHub CLI (`brew install python git gh`).
2. Download the Arabic from https://tanzil.net/download: Quran type **Uthmani**, tick pause marks,
   sajdah and rub-el-hizb signs, output **Text (with aya numbers)**, tick the terms box yourself.
   Save it as `sources/tanzil/quran-uthmani.txt` with Tanzil's licence lines kept at the end.
3. Build all 114 surahs (downloads both QuranEnc translations, about 230 requests):
   ```bash
   python3 scripts/build.py
   ```
4. Check the counts: 114 surahs, 6236 ayat, `errors=0`:
   ```bash
   python3 -c "import json;r=json.load(open('validation-report.json'));print(r['counts'],len(r['errors']))"
   ```
5. Create the public repo and push:
   ```bash
   git init && git add . && git commit -m "First data build"
   gh repo create quran-wbw-data --public --source . --push
   ```
6. Follow `ios/README.md`. In short: in the iOS app add the files in `ios/`, plus the `data` folder from the release zip and
   `manifest.json` for first launch.
7. Publish an update: run the build, commit, push. `manifest.json` changes version only when the
   data changed. The weekly GitHub Action does the same automatically.
   ```bash
   python3 scripts/build.py && git add -A && git commit -m "Data update" && git push
   ```
8. Add a word or uccharon layer only after its owner gives written permission (AGENTS.md §6):
   ```bash
   python3 scripts/add_wbw_layer.py bn path/to/file.json --source "..." --license "link to permission"
   python3 scripts/build.py --no-fetch
   ```
9. To hand work to an AI agent, open this folder in Claude Code and say "Read AGENTS.md and continue".

## Licences

See `LICENSE.md`. The Quran text and translations keep their own terms.

## Credits

- Quran text: Tanzil Project, https://tanzil.net (Uthmani, verbatim).
- Translations: QuranEnc.com. Bangla: Rowwad Translation Center. English: Saheeh International.
  Versions are recorded in `manifest.json`.
- Word-by-word layers, when present, are credited in `sources/wbw/_layers.json`.
