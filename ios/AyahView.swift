// AyahView.swift
// Example views (iOS 16+): one ayah with its words, and the credits the sources require.
import SwiftUI

struct AyahView: View {
    let surah: Int
    let ayah: Ayah
    let language: AppLanguage
    var bismillah: String?              // pass the text of 1:1

    var body: some View {
        ScrollView {
            VStack(spacing: 24) {
                if ayah.ayah == 1, QuranStore.showsBismillahHeader(surah: surah), let bismillah {
                    Text(verbatim: bismillah).font(.title2)
                }
                Text(verbatim: ayah.arabic)
                    .font(.largeTitle)
                    .multilineTextAlignment(.center)
                    .environment(\.layoutDirection, .rightToLeft)

                LazyVGrid(columns: [GridItem(.adaptive(minimum: 90), alignment: .top)], spacing: 16) {
                    ForEach(ayah.words) { word in
                        VStack(spacing: 4) {
                            Text(verbatim: word.arabic).font(.title)
                            if let text = language.pronunciation(of: word) {
                                Text(verbatim: text).font(.caption).foregroundStyle(.secondary)
                            }
                            if let text = language.meaning(of: word) {
                                Text(verbatim: text).font(.footnote)
                            }
                        }
                        .multilineTextAlignment(.center)
                        .accessibilityElement(children: .combine)
                    }
                }
                .environment(\.layoutDirection, .rightToLeft)   // first word on the right

                Text(verbatim: ayah.translation[language.rawValue] ?? "")
                if let note = ayah.footnotes[language.rawValue] {
                    Text(verbatim: note).font(.footnote).foregroundStyle(.secondary)
                }
            }
            .padding()
        }
    }
}

struct QuranCreditsView: View {
    private let translations = (try? QuranStore.manifest())?.layers?.translation ?? [:]
    private let notice = Bundle.main.url(forResource: "TANZIL-NOTICE", withExtension: "txt", subdirectory: "data")
        .flatMap { try? String(contentsOf: $0, encoding: .utf8) }

    var body: some View {
        List {
            Section("Quran text") {
                Link("Tanzil Project", destination: URL(string: "https://tanzil.net")!)
                if let notice { Text(verbatim: notice).font(.caption2) }
            }
            Section("Translations") {
                Link("QuranEnc.com", destination: URL(string: "https://quranenc.com")!)
                Text(verbatim: "Bangla: Rowwad Translation Center, version \(translations["bn"]?.version ?? "-")")
                Text(verbatim: "English: Saheeh International (Noor International Center), version \(translations["en"]?.version ?? "-")")
            }
        }
    }
}
