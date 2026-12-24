// QuranDataUpdater.swift
// Keeps the app's Quran data in sync with the quran-wbw-data GitHub repo.
// 1) Ship a copy of data/ + manifest.json inside the app bundle (works offline on first launch).
// 2) On launch (at most once a day), fetch manifest.json from the repo.
// 3) If its version differs, download only files whose sha256 changed, verify, then swap.
import Foundation
import CryptoKit

struct DataManifest: Codable {
    struct FileEntry: Codable { let path: String; let sha256: String; let bytes: Int }
    let schema: Int
    let version: String
    let files: [FileEntry]
}

actor QuranDataUpdater {
    // Replace OWNER with your GitHub user name. jsDelivr mirrors public repos with a CDN:
    // "https://cdn.jsdelivr.net/gh/OWNER/quran-wbw-data@main/" also works.
    static let baseURL = URL(string: "https://raw.githubusercontent.com/OWNER/quran-wbw-data/main/")!
    private let fm = FileManager.default

    var dataDir: URL {
        fm.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("QuranData", isDirectory: true)
    }

    func localManifest() -> DataManifest? {
        let url = dataDir.appendingPathComponent("manifest.json")
        let fallback = Bundle.main.url(forResource: "manifest", withExtension: "json")
        guard let data = try? Data(contentsOf: fm.fileExists(atPath: url.path) ? url : fallback!) else { return nil }
        return try? JSONDecoder().decode(DataManifest.self, from: data)
    }

    /// Returns true when new data was installed.
    func updateIfNeeded() async throws -> Bool {
        let (mData, _) = try await URLSession.shared.data(from: Self.baseURL.appendingPathComponent("manifest.json"))
        let remote = try JSONDecoder().decode(DataManifest.self, from: mData)
        let local = localManifest()
        guard remote.schema == 1, remote.version != local?.version else { return false }

        let known = Dictionary(uniqueKeysWithValues: (local?.files ?? []).map { ($0.path, $0.sha256) })
        let staging = dataDir.deletingLastPathComponent().appendingPathComponent("QuranData.staging", isDirectory: true)
        try? fm.removeItem(at: staging)
        try fm.createDirectory(at: staging, withIntermediateDirectories: true)

        for file in remote.files {
            let dest = staging.appendingPathComponent(file.path)
            try fm.createDirectory(at: dest.deletingLastPathComponent(), withIntermediateDirectories: true)
            let current = dataDir.appendingPathComponent(file.path)
            if known[file.path] == file.sha256, fm.fileExists(atPath: current.path) {
                try fm.copyItem(at: current, to: dest)          // unchanged: reuse
                continue
            }
            let (bytes, _) = try await URLSession.shared.data(from: Self.baseURL.appendingPathComponent(file.path))
            let hash = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
            guard hash == file.sha256 else { throw URLError(.cannotDecodeContentData) }
            try bytes.write(to: dest, options: .atomic)
        }
        try mData.write(to: staging.appendingPathComponent("manifest.json"), options: .atomic)
        if fm.fileExists(atPath: dataDir.path) {
            _ = try fm.replaceItemAt(dataDir, withItemAt: staging)
        } else {
            try fm.moveItem(at: staging, to: dataDir)
        }
        return true
    }
}
