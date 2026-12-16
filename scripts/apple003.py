"""Encode experiment 003 input names with the locally installed Apple English sentence embedding."""

import argparse
import json
from pathlib import Path
import platform
from subprocess import PIPE, run
from tempfile import TemporaryDirectory

import numpy as np

if __package__:
    from .encode003 import file_sha256, write_embeddings
    from .split003 import load_split
else:
    from encode003 import file_sha256, write_embeddings
    from split003 import load_split


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/w2r.json"))
    parser.add_argument("--output", type=Path, default=Path("data/003_apple.npz"))
    args = parser.parse_args()
    if platform.system() != "Darwin":
        parser.error("Apple NaturalLanguage requires macOS")

    train, dev = load_split(args.source)
    names = sorted(train.keys() | dev.keys())
    source = Path(__file__).with_suffix(".swift")
    with TemporaryDirectory() as directory:
        runner = Path(directory) / "apple003"
        run(["swiftc", "-module-cache-path", str(Path(directory) / "module-cache"),
             str(source), "-o", str(runner)], check=True)
        result = run([str(runner)], input=json.dumps(names), text=True,
                     stdout=PIPE, check=True)
    payload = json.loads(result.stdout)
    embeddings = np.asarray(payload["vectors"], dtype=np.float32)
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    if embeddings.shape != (len(names), payload["dimension"]) or not (
        np.isfinite(norms).all() and (norms > 0).all()
    ):
        raise ValueError("Apple NaturalLanguage returned invalid sentence embeddings")
    embeddings /= norms
    model_id = f"Apple NaturalLanguage English sentence embedding (revision {payload['revision']})"
    write_embeddings(args.output, names, embeddings,
                     {"files_sha256": file_sha256(source), "macos": platform.mac_ver()[0]},
                     model_id=model_id)
    print(f"Encoded {len(names)} input names with {model_id} to {args.output}")


if __name__ == "__main__":
    main()
