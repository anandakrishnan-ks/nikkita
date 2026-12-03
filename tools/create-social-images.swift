// Export the reviewed image_gen artwork at exact social-sharing dimensions.
// Creative sources and prompts live in tools/; only optimized JPEGs are public.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

struct Export: Decodable {
    let source: String
    let name: String
    let width: Int
    let height: Int
    let aliases: [String]?
}

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let sources = root.appendingPathComponent("tools/social-image-masters")
let output = root.appendingPathComponent("assets/images/social")
let manifest = try Data(contentsOf: root.appendingPathComponent("tools/social-image-exports.json"))
let exports = try JSONDecoder().decode([Export].self, from: manifest)
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)

for item in exports {
    guard let source = CGImageSourceCreateWithURL(sources.appendingPathComponent(item.source) as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        fatalError("Missing reviewed artwork: \(item.source)")
    }
    let sourceWidth = CGFloat(image.width), sourceHeight = CGFloat(image.height)
    let scale = max(CGFloat(item.width) / sourceWidth, CGFloat(item.height) / sourceHeight)
    let cropWidth = CGFloat(item.width) / scale, cropHeight = CGFloat(item.height) / scale
    // Only trim a narrow edge to match the exact export ratio; never stretch.
    guard cropWidth * cropHeight / (sourceWidth * sourceHeight) > 0.9 else {
        fatalError("Export would crop too much artwork: \(item.name)")
    }
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    guard let context = CGContext(data: nil, width: item.width, height: item.height,
        bitsPerComponent: 8, bytesPerRow: item.width * 4, space: space,
        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else {
        fatalError("Bitmap context failed: \(item.name)")
    }
    context.interpolationQuality = .high
    context.setFillColor(CGColor(gray: 1, alpha: 1))
    context.fill(CGRect(x: 0, y: 0, width: CGFloat(item.width), height: CGFloat(item.height)))
    context.draw(image, in: CGRect(
        x: (CGFloat(item.width) - sourceWidth * scale) / 2,
        y: (CGFloat(item.height) - sourceHeight * scale) / 2,
        width: sourceWidth * scale, height: sourceHeight * scale))
    let target = output.appendingPathComponent(item.name)
    guard let rendered = context.makeImage(),
          let destination = CGImageDestinationCreateWithURL(target as CFURL, UTType.jpeg.identifier as CFString, 1, nil) else {
        fatalError("JPEG export failed: \(item.name)")
    }
    CGImageDestinationAddImage(destination, rendered, [kCGImageDestinationLossyCompressionQuality: 0.9] as CFDictionary)
    guard CGImageDestinationFinalize(destination) else { fatalError("JPEG write failed: \(item.name)") }
    let data = try Data(contentsOf: target)
    for name in item.aliases ?? [] {
        try data.write(to: output.appendingPathComponent(name))
    }
    print("\(item.name): \(item.width)×\(item.height), \(data.count) bytes")
}
