import Foundation
import Vision
import AppKit

func die(_ m: String) -> Never {
    FileHandle.standardError.write((m + "\n").data(using: .utf8)!)
    exit(2)
}

guard CommandLine.arguments.count >= 2 else { die("usage: ocr <png>") }
let path = CommandLine.arguments[1]
guard let img = NSImage(contentsOfFile: path) else { die("cannot load \(path)") }
var rect = NSRect(origin: .zero, size: img.size)
guard let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil) else { die("no cgImage") }

let w = cg.width, h = cg.height
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages = ["zh-Hans", "en-US"]
req.usesLanguageCorrection = true

do { try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req]) }
catch { die("vision: \(error)") }

var out: [[String: Any]] = []
for obs in (req.results ?? []) {
    guard let c = obs.topCandidates(1).first else { continue }
    let bb = obs.boundingBox
    out.append([
        "text": c.string,
        "conf": Double(c.confidence),
        "x": Int(Double(bb.origin.x) * Double(w)),
        "y": Int((1.0 - Double(bb.origin.y) - Double(bb.height)) * Double(h)),
        "w": Int(Double(bb.width) * Double(w)),
        "h": Int(Double(bb.height) * Double(h)),
    ])
}
out.sort { ($0["y"] as! Int) < ($1["y"] as! Int) }
let data = try JSONSerialization.data(withJSONObject: out, options: [])
print(String(data: data, encoding: .utf8)!)
