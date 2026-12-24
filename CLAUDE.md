# AGENTS.md: build and maintain quran-wbw-data

You are an AI coding agent working in this repo. Read this whole file before acting. It is
the single source of truth for what to build, which sources are allowed, and how to check
the result. `SOURCES.md` has the evidence behind each licence decision (checked Dec 21, 2026).

## 1. Goal

Produce accurate Quran data for an iOS app (Swift/SwiftUI) aimed at Bangla speakers who
cannot read Arabic. Each ayah is shown as a reel. For every ayah and every word we want:

| Layer | Field | Status |
|---|---|---|
| Arabic Uthmani (ayah + words) | `arabic` | Built by `scripts/build.py` from Tanzil |
| Bangla ayah translation | `translation.bn` | Built from QuranEnc `bengali_rwwad` |
| English ayah translation | `translation.en` | Built from QuranEnc `english_saheeh` |
| Bangla word meaning | `words[].bn` | **Blocked on permission**: see §4 and SOURCES.md |
| English word meaning | `words[].en` | **Blocked on permission** (or GPL corpus): see §4 |
| Latin transliteration per word | `words[].translit_en` | Blocked on permission (QUL/QF) |
| Bangla uccharon per word and per ayah | `words[].uccharon_bn`, `uccharon_bn` | Only from an existing source with permission: see §6 |

The repo is **public** so the app can read it without a token. Therefore only data whose
licence allows public redistribution may be committed.

## 2. Hard rules (do not break)

1. **Never alter Quran text.** Arabic is copied verbatim from Tanzil. Never "fix", normalise or
   re-diacritise it. Translations from QuranEnc are copied verbatim (no edits, additions, deletions).
2. **Only commit data whose licence allows public redistribution.** Today that is Tanzil and
   QuranEnc. Anything else needs written permission recorded in `sources/wbw/_layers.json`.
3. **Never commit Quran Foundation (quran.com) API content.** Its developer terms forbid public
   repos, packages and data files. It may only be used inside the app via Content Sync (§7).
4. **Do not scrape** quran.com, quranwbw.com, qul.tarteel.ai or any site whose terms forbid it
   or that needs sign-in. **No Playwright/Puppeteer is needed**: every allowed source has an
   official download or API. Use a headless browser only for a source that (a) has no download
   or API, (b) explicitly allows automated access, and (c) has a licence that allows this use.
   Record that check in `SOURCES.md` before writing any scraper.
5. Never sign up, accept terms or request API keys on the owner's behalf. Ask the owner.
6. Never invent, generate or transliterate word meanings or uccharon. Every value comes from a
   named source with a recorded licence or permission (§6).

## 3. Repo layout

```
quran-wbw-data/
  AGENTS.md  CLAUDE.md (copy of AGENTS.md)  README.md  SOURCES.md
  manifest.json            # version + sha256 of every data file (app reads this first)
  validation-report.json   # written by build.py; errors must be []
  data/surahs/001.json…114.json
  data/quran.json          # all surahs in one file
  dist/quran-wbw-data.zip  # bundle; uploaded to GitHub Releases, not committed
  sources/tanzil/quran-uthmani.txt          # downloaded once by the owner (verbatim, keep licence lines)
  sources/quranenc/<key>/NNN.json, _meta.json  # API responses cache (committed)
  sources/wbw/<layer>.json, _layers.json    # licensed word layers + their source/licence
  scripts/build.py  scripts/add_wbw_layer.py
  ios/QuranDataUpdater.swift  QuranStore.swift  AyahView.swift  # app updater, loader, example views
  LICENSE.md               # terms of each part
  .github/workflows/rebuild.yml             # weekly + manual rebuild
  tests/fixtures/
```

## 4. Sources and exact access

### 4.1 Tanzil (Arabic). Allowed.
- Page: https://tanzil.net/download. Choose Quran type **Uthmani**, output **Text (with aya
  numbers)** → lines `sura|aya|text`. Include pause marks, sajdah and rub-el-hizb signs.
- Downloading requires ticking Tanzil's terms box: the **owner** does this once and saves the
  file to `sources/tanzil/quran-uthmani.txt`. Do not automate the agreement.
- Licence: verbatim copy, credit Tanzil with a link. Keep the licence comment lines in the file.
- Note: Bismillah is part of 1:1 only. For other surahs (except 9) the app shows it as a header.

### 4.2 QuranEnc (translations). Allowed with conditions.
- No key. Be polite: one request at a time, ≥300 ms apart, retry with backoff (build.py does this).
- List + versions: `GET https://quranenc.com/api/v1/translations/list/{bn|en}` → `translations[]`
  with `key`, `title`, `version`, `last_update`.
- Per surah: `GET https://quranenc.com/api/v1/translation/sura/{key}/{1..114}` →
  `result[]` with `sura`, `aya`, `arabic_text`, `translation`, `footnotes`.
- Keys used: `bengali_rwwad`, `english_saheeh`. (`bengali_zakaria` was used in the first plan but
  QuranEnc no longer listed it on Dec 24, 2026; the owner chose Rowwad.) Confirm the
  key exists in the list response before a full build; stop if it changed.
- Conditions: no edits; credit QuranEnc and the translator; show the version; **keep updated**
  (the weekly workflow does this); no inappropriate ads next to the translation.

### 4.3 Word-by-word meanings. Blocked until one of these is done by the owner.
- **QUL resource 94 (Bengali wbw)**: https://qul.tarteel.ai/resources/translation/94. Licence:
  "Permission required, all rights reserved"; data originates from QuranWBW. Owner must get
  written permission (QUL GitHub issues: https://github.com/TarteelAI/quranic-universal-library/issues)
  and download it while signed in. Then: `python3 scripts/add_wbw_layer.py bn <file> --source "QUL resource 94 / QuranWBW" --license "<link to permission>"`.
  Same for the English wbw and the English wbw transliteration (`english-wbw-transliteration`).
- **Quranic Arabic Corpus** English glosses: GPL v3. Only if the owner accepts GPL for the app.
- **hablullah/data-quran**: CC BY-NC-ND 4.0. Only if the app is free with no ads/IAP. Check
  whether `word-translation/` has Bengali before proposing it.
- Otherwise the app gets word meanings from Quran Foundation at runtime (§7).

### 4.4 Second sources for spot checks (read-only, do not commit)
- QuranEnc `arabic_text` field, Al Quran Cloud `GET https://api.alquran.cloud/v1/ayah/{s}:{a}/quran-uthmani`.

## 5. Data schema (one file per surah)

```json
{
  "surah": 1,
  "ayah_count": 7,
  "ayat": [
    {
      "ayah": 1,
      "key": "1:1",
      "arabic": "بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ",
      "translation": { "bn": "…Rowwad text verbatim…", "en": "…Saheeh text verbatim…" },
      "footnotes": { "bn": "…" },
      "uccharon_bn": "বিসমিল্লা-হির রাহমা-নির রাহীম",
      "words": [
        { "position": 1, "arabic": "بِسْمِ", "bn": "নামে", "en": "In (the) name", "uccharon_bn": "বিসমি", "translit_en": "bis'mi" },
        { "position": 2, "arabic": "ٱللَّهِ", "bn": "আল্লাহর", "en": "(of) Allah", "uccharon_bn": "ল্লা-হি", "translit_en": "l-lahi" }
      ]
    }
  ]
}
```
Rules: `position` starts at 1 and matches `surah:ayah:word` keys used by QUL/QF. Stand-alone
pause marks (ۖ ۗ ۚ ۛ …), ۞ and ۩ are not words: build.py attaches them to a word in `marks`.
Fields from layers you do not have are omitted. The word values in the example are
placeholders to show the shape, not checked data.

## 6. Bangla uccharon: existing trusted sources only (no generation)

The owner decided (Dec 21, 2026): **never generate or transliterate uccharon** with an AI, a
script or any rule table. Uccharon comes only from an existing trusted source whose owner has
given written permission. No such permission exists yet, so the `uccharon_bn` layer stays empty.

Owner decision (Dec 24, 2026): until a Bangla uccharon source gives permission, the app shows the
Latin transliteration (`words[].translit_en`) in Bangla mode too. Never put it in `uccharon_bn`.

Permission checklist (fetch nothing from these until the owner records a yes in
`sources/wbw/_layers.json` with a link to the permission):

| Source | What it has | Status | Contact route |
|---|---|---|---|
| Quran Bangla app (TopOfStack), https://apps.apple.com/us/app/-/id961978206 | Bangla pronunciation, ayah level | Permission needed | App Store developer page |
| Quran Mazid (IRD), https://quranmazid.com | Word-by-word; Bangla uccharon unconfirmed | Permission needed | quranmazid.com |
| Greentech Apps Foundation, https://gtaf.org | Bangla word meanings in app | Permission needed | gtaf.org |
| QUL resource 94, https://qul.tarteel.ai/resources/translation/94 | Bangla word meanings | Permission needed | QUL GitHub issues |
| QuranWBW, https://github.com/marwan/quranwbw | Bangla word meanings | Permission needed | its GitHub issues |
| quranic_bangla, https://huggingface.co/datasets/mdrakibtrofder/quranic_bangla | Bangla word meanings (xlsx), tagged MIT, origin not stated | Confirm origin with author first | Hugging Face profile |
| quran.hadithbn.com | Bangla Quran site; uccharon unconfirmed | Check, then ask | its contact page |

Once a yes is recorded: download only the way the owner allows (official file or API, never a
scraper unless their permission says automated access is fine), then
`python3 scripts/add_wbw_layer.py uccharon_bn <file> --source "..." --license "<permission link>"`.
Ayah-level uccharon goes in `uccharon_bn` on the ayah; extend build.py to merge an ayah layer
the same way word layers are merged.

## 7. Word data inside the app (Quran Foundation)

Allowed path for word meanings without permission from QUL: the app (not this repo) calls the
Quran Foundation Content API with the owner's client credentials and keeps an offline copy
only via Content Sync, re-syncing at least every 7 days. Docs:
https://api-docs.quran.foundation/docs/tutorials/content-sync/getting-started/ and terms
https://api-docs.quran.foundation/legal/developer-terms/. Word translation resource ids
(check in the API): Bengali 99, English 59. Never copy these responses into the repo.

## 8. Build, validate, publish

```
python3 scripts/build.py              # fetch QuranEnc, build, validate, write manifest
python3 scripts/build.py --no-fetch   # rebuild from cache only
python3 scripts/build.py --surahs 1,112 --tanzil tests/fixtures/tanzil-sample.txt --no-fetch  # quick test
```
Validation (build.py writes `validation-report.json`; release only when all pass):
- 114 surahs, 6236 ayat, ayat per surah match the built-in table.
- Every ayah has non-empty `translation.bn` and `translation.en`.
- No empty Bangla/English ayah translations. For each word layer (incl. uccharon_bn): no empty values (`gaps` must be empty) and no layer has more words in an
  ayah than the Arabic split (`errors`). Total words should be about 77,429 (Quran.com count);
  investigate and document any ayah where the split differs from a layer.
- Spot-check 1:1–7, 2:255, 112:1–4 against §4.4 and record the result in the PR description.

Publishing an update the app will pick up:
1. Run the build; commit `data/`, `manifest.json`, `validation-report.json`, `sources/`.
2. Push to `main`. `manifest.json` gets a new `version` only when the content hash changes.
3. The workflow also creates GitHub Release `v<version>` with the zip.
4. The app (ios/QuranDataUpdater.swift) fetches `manifest.json` from
   `https://raw.githubusercontent.com/<owner>/quran-wbw-data/main/manifest.json`, compares
   `version`, downloads only files whose `sha256` changed, verifies each hash, then swaps.
5. Never change the schema without bumping `manifest.schema` and updating the Swift decoder.
