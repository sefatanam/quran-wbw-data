# Use this data in an iOS app

Needs iOS 16 or later. The app ships with a copy of the data, so it works offline from the first
launch, and downloads newer data from this repo when there is any.

| File | What it does |
|---|---|
| `QuranDataUpdater.swift` | Downloads new data, checks each file's sha256, then swaps it in |
| `QuranStore.swift` | Data models; loads one surah at a time |
| `AyahView.swift` | Example ayah screen and the credits screen |

## 1. Add the data

1. Download `quran-wbw-data.zip` and `manifest.json` from the latest release and unzip.
2. Drag the `data` folder and `manifest.json` into Xcode and tick your app target.
3. Add `data` as a **folder reference** (blue folder). With a normal group, Xcode flattens the
   folders and the app cannot find the files.

## 2. Add the code

Drag the three Swift files from this folder into your project and tick your app target.

## 3. Show a surah

```swift
import SwiftUI

struct SurahScreen: View {
    let number: Int
    @AppStorage("language") private var language = AppLanguage.bn
    @State private var surah: Surah?
    @State private var bismillah: String?

    var body: some View {
        TabView {
            ForEach(surah?.ayat ?? []) { ayah in
                AyahView(surah: number, ayah: ayah, language: language, bismillah: bismillah)
            }
        }
        .tabViewStyle(.page)
        .task(id: number) {
            surah = try? QuranStore.surah(number)
            bismillah = try? QuranStore.surah(1).ayat.first?.arabic
        }
    }
}
```

## 4. Check for updates once a day

Put your main screen inside this view. Updates work only while this repo is public. New data appears
the next time a surah is opened.

```swift
import SwiftUI

struct UpdatingView<Content: View>: View {
    @AppStorage("lastCheck") private var lastCheck = 0.0
    @ViewBuilder let content: () -> Content

    var body: some View {
        content().task {
            let now = Date().timeIntervalSince1970
            guard now - lastCheck > 86_400 else { return }
            if (try? await QuranDataUpdater().updateIfNeeded()) != nil { lastCheck = now }
        }
    }
}
```

## 5. Show the credits (required)

Link to `QuranCreditsView()` from your settings or about screen. Tanzil and QuranEnc require credit.
Do not edit the Arabic or the translations, and show no inappropriate ads beside them. See
[LICENSE.md](../LICENSE.md).

## 6. What each word contains

| Field | Meaning | In the public data |
|---|---|---|
| `arabic` | Arabic word | Yes |
| `marks` | Stand-alone pause marks, ۞ and ۩ (only on some words) | Yes |
| `bn`, `en` | Bangla and English word meaning | Not yet: needs a licence or permission |
| `translit_en` | Latin-letter pronunciation, used in both languages for now | Not yet: licence decision pending |
| `uccharon_bn` | Bangla uccharon | Not yet: no licensed source |

Missing values are `nil`, and `AyahView` hides them. When a layer is added to this repo, the app
downloads it without an App Store update.

## 7. Test on a real iPhone

- 1:1: the Bismillah is the ayah itself, with no header
- 2:1: the Bismillah header is shown
- 9:1: no header
- 2:26: ۞ is in the ayah text
- 2:255: a long ayah scrolls and every mark is drawn. If not, choose a font made for Uthmani text
- Airplane mode on a fresh install: everything still opens
