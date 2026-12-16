// Read a JSON array of input names and return revision and vectors in the same order.
import Foundation
import NaturalLanguage

struct Output: Encodable {
    let revision: Int
    let dimension: Int
    let vectors: [[Double]]
}

enum EncoderError: Error {
    case unavailable
    case missingVector(String)
}

func encode() throws {
    guard let model = NLEmbedding.sentenceEmbedding(for: .english) else {
        throw EncoderError.unavailable
    }
    let names = try JSONDecoder().decode([String].self, from: FileHandle.standardInput.readDataToEndOfFile())
    let vectors = try names.map { name in
        guard let vector = model.vector(for: name), vector.count == model.dimension else {
            throw EncoderError.missingVector(name)
        }
        return vector
    }
    let output = Output(revision: model.revision, dimension: model.dimension, vectors: vectors)
    FileHandle.standardOutput.write(try JSONEncoder().encode(output))
}

do {
    try encode()
} catch {
    FileHandle.standardError.write(Data("Apple NaturalLanguage encoder failed: \(error)\n".utf8))
    exit(EXIT_FAILURE)
}
