// Local OCR for page images using Apple's Vision framework (macOS only).
// Nothing leaves the machine.
//
// Usage:
//   swift scripts/ocr_vision.swift <output_dir> <image1.jpg> [image2.jpg ...]
//
// Writes one <image-name>.txt per input into <output_dir>. Output is a
// derivative: uncorrected machine text, never a substitute for the page image.

import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count >= 3 else {
    FileHandle.standardError.write("usage: ocr_vision.swift <output_dir> <images...>\n".data(using: .utf8)!)
    exit(2)
}
let outDir = URL(fileURLWithPath: args[1], isDirectory: true)
try FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)

for path in args[2...] {
    let url = URL(fileURLWithPath: path)
    guard let image = NSImage(contentsOf: url),
          let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        FileHandle.standardError.write("cannot read \(path)\n".data(using: .utf8)!)
        continue
    }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false  // keep original spellings, numbers and names
    request.recognitionLanguages = ["en-US"]
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do { try handler.perform([request]) } catch {
        FileHandle.standardError.write("OCR failed \(path): \(error)\n".data(using: .utf8)!)
        continue
    }
    // Sort observations top-to-bottom (Vision's origin is bottom-left).
    let obs = (request.results ?? []).sorted { $0.boundingBox.midY > $1.boundingBox.midY }
    let lines = obs.compactMap { $0.topCandidates(1).first?.string }
    let name = url.deletingPathExtension().lastPathComponent + ".txt"
    try lines.joined(separator: "\n").write(to: outDir.appendingPathComponent(name), atomically: true, encoding: .utf8)
    print("\(url.lastPathComponent): \(lines.count) lines")
}
