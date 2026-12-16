"""Exercise the frozen-encoder pipeline without downloading checkpoint files."""

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from scripts import encode003


class EncodeTests(unittest.TestCase):
    def test_masked_mean_pooling_produces_unit_vectors(self):
        hidden = torch.tensor([[[3.0, 0.0], [0.0, 4.0], [100.0, 100.0]]])
        mask = torch.tensor([[1, 1, 0]])
        torch.testing.assert_close(encode003.pool_embeddings(hidden, mask),
                                   torch.tensor([[0.6, 0.8]]))

    def test_batches_preserve_name_order_under_inference_mode(self):
        seen = []
        names = ["wood", "café grounds", "straw"]
        index = {name: position for position, name in enumerate(names)}

        def tokenize(batch, **options):
            seen.append(batch)
            self.assertEqual(options, dict(padding=True, truncation=True,
                                           max_length=256, return_tensors="pt"))
            ids = torch.tensor([[index[name]] for name in batch])
            return {"input_ids": ids, "attention_mask": torch.ones_like(ids)}

        def model(input_ids, attention_mask):
            self.assertTrue(torch.is_inference_mode_enabled())
            hidden = torch.nn.functional.one_hot(input_ids, encode003.EMBEDDING_WIDTH).float()
            return SimpleNamespace(last_hidden_state=hidden)

        embeddings = encode003.encode_names(names, tokenize, model, batch_size=2)
        self.assertEqual(seen, [names[:2], names[2:]])
        np.testing.assert_array_equal(embeddings, np.eye(3, encode003.EMBEDDING_WIDTH))
        self.assertEqual(embeddings.dtype, np.float32)

    def test_cli_archive_contains_sorted_input_keys_and_fingerprints(self):
        train = {"wood": {"heat"}, "ash": {"slurry"}}
        dev = {"café grounds": {"compost"}}
        expected_names = ["ash", "café grounds", "wood"]
        fingerprints = {"weights_sha256": "test-weights", "files_sha256": "test-files",
                        "pooling_sha256": "test-pooling"}
        vectors = np.eye(len(expected_names), encode003.EMBEDDING_WIDTH, dtype=np.float32)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "embeddings.npz"
            with (
                patch("sys.argv", ["encode003.py", "--output", str(output)]),
                patch.object(encode003, "load_split", return_value=(train, dev)),
                patch.object(encode003, "checkpoint_fingerprints", return_value=fingerprints),
                patch.object(encode003, "load_encoder", return_value=("tokenizer", "model")),
                patch.object(encode003, "encode_names", return_value=vectors) as encode_names,
                patch("builtins.print"),
            ):
                encode003.main()

            encode_names.assert_called_once_with(expected_names, "tokenizer", "model", 32)
            with np.load(output, allow_pickle=False) as archive:
                self.assertEqual(archive["names"].tolist(), expected_names)
                self.assertEqual(archive["model"].item(), encode003.MODEL_ID)
                np.testing.assert_array_equal(archive["embeddings"], vectors)
                for field, value in fingerprints.items():
                    self.assertEqual(archive[field].item(), value)

    def test_missing_safetensors_rejects_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory)
            (checkpoint / "pytorch_model.bin").touch()
            with self.assertRaisesRegex(ValueError, "model.safetensors"):
                encode003.checkpoint_fingerprints(checkpoint)

    def test_unpinned_safetensors_rejects_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory)
            for filename in ("model.safetensors", "config.json", "tokenizer.json"):
                (checkpoint / filename).touch()
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                encode003.checkpoint_fingerprints(checkpoint)


if __name__ == "__main__":
    unittest.main()
