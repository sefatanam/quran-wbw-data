// QuranStore.swift
// Reads one surah at a time: the downloaded copy if there is one, otherwise the copy in the app.
import Foundation

struct Surah: Codable, Sendable { let surah: Int; let ayahCount: Int; let ayat: [Ayah]
    enum CodingKeys: String, CodingKey { case surah, ayat, ayahCount = "ayah_count" }
}

struct Ayah: Codable, Sendable, Identifiable {
    let ayah: Int
    let key: String                     // "2:255"
    let arabic: String
    let translation: [String: String]   // "bn", "en"
    let footnotes: [String: String]
    let words: [Word]
    var id: String { key }
}

struct Word: Codable, Sendable, Identifiable {
    let position: Int
    let arabic: String
    let marks: [String]?                // stand-alone pause marks, ۞ and ۩
    // Licensed layers: nil until they are added to the data, and nil for a few single words.
    let bn: String?
    let en: String?
    let translitEn: String?
    let uccharonBn: String?
    var id: Int { position }

    enum CodingKeys: String, CodingKey {
        case position, arabic, marks, bn, en
        case translitEn = "translit_en", uccharonBn = "uccharon_bn"
    }
}

enum AppLanguage: String, CaseIterable, Sendable {
    case bn, en

    func meaning(of word: Word) -> String? { self == .bn ? word.bn : word.en }

    /// Bangla mode shows the Latin transliteration until a Bangla uccharon source is licensed.
    func pronunciation(of word: Word) -> String? {
        self == .bn ? (word.uccharonBn ?? word.translitEn) : word.translitEn
    }
}

enum QuranStore {
    static func surah(_ number: Int) throws -> Surah {
        try JSONDecoder().decode(Surah.self, from: Data(contentsOf: url("data/surahs/\(String(format: "%03d", number)).json")))
    }

    static func manifest() throws -> DataManifest {
        try JSONDecoder().decode(DataManifest.self, from: Data(contentsOf: url("manifest.json")))
    }

    /// The Bismillah is an ayah only in surah 1. Every other surah except 9 shows it as a header.
    static func showsBismillahHeader(surah: Int) -> Bool { surah != 1 && surah != 9 }

    private static func url(_ path: String) -> URL {
        let downloaded = QuranDataUpdater.dataDir.appendingPathComponent(path)
        if FileManager.default.fileExists(atPath: downloaded.path) { return downloaded }
        return Bundle.main.bundleURL.appendingPathComponent(path)
    }
}
