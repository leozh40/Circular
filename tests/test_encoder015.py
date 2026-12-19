"""Exercise the MPNet encoder without opening checkpoint or data files."""

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
import torch

from scripts import encoder015


class MPNetEncoderTests(unittest.TestCase):
    def test_load_uses_local_safetensors_and_freezes_cpu_float32_model(self):
        path = Path("synthetic-checkpoint")
        tokenizer = Mock()
        model = Mock(config=SimpleNamespace(model_type="mpnet", hidden_size=768))
        options = {"local_files_only": True, "trust_remote_code": False}
        with (
            patch("transformers.AutoTokenizer.from_pretrained", return_value=tokenizer) as load_tokens,
            patch("transformers.AutoModel.from_pretrained", return_value=model) as load_model,
            patch.object(torch, "set_num_threads") as set_threads,
        ):
            self.assertEqual(encoder015.load_mpnet(path), (tokenizer, model))

        set_threads.assert_called_once_with(2)
        load_tokens.assert_called_once_with(path, use_fast=True, **options)
        load_model.assert_called_once_with(path, use_safetensors=True, **options)
        model.to.assert_called_once_with(device="cpu", dtype=torch.float32)
        model.eval.assert_called_once_with()
        model.requires_grad_.assert_called_once_with(False)

    def test_load_rejects_unexpected_model_configuration(self):
        for model_type, hidden_size in [("bert", 768), ("mpnet", 384)]:
            with (
                self.subTest(model_type=model_type, hidden_size=hidden_size),
                patch("transformers.AutoTokenizer.from_pretrained"),
                patch("transformers.AutoModel.from_pretrained") as load_model,
                patch.object(torch, "set_num_threads"),
            ):
                load_model.return_value.config = SimpleNamespace(
                    model_type=model_type, hidden_size=hidden_size
                )
                with self.assertRaisesRegex(ValueError, "Unexpected MPNet model architecture"):
                    encoder015.load_mpnet(Path("synthetic-checkpoint"))

    def test_batches_preserve_order_and_pool_only_unmasked_tokens(self):
        names = ["wood", "café grounds", "straw"]

        def tokenize(batch, **options):
            self.assertEqual(options, dict(padding=True, truncation=True, max_length=256,
                                           return_tensors="pt", return_token_type_ids=False))
            ids = torch.tensor([[2 * names.index(name), 2 * names.index(name) + 1, 7]
                                for name in batch])
            return {"input_ids": ids, "attention_mask": ids.ne(7),
                    "token_type_ids": torch.zeros_like(ids)}

        def model(input_ids, attention_mask):
            self.assertTrue(torch.is_inference_mode_enabled())
            hidden = torch.nn.functional.one_hot(input_ids, 768).float()
            hidden *= torch.tensor([3.0, 4.0, 100.0])[None, :, None]
            return SimpleNamespace(last_hidden_state=hidden)

        tokenizer = Mock(side_effect=tokenize)
        vectors = encoder015.encode_mpnet(names, tokenizer, model, batch_size=2)

        self.assertEqual([call.args[0] for call in tokenizer.call_args_list],
                         [names[:2], names[2:]])
        expected = np.zeros((3, 768), dtype=np.float32)
        expected[np.arange(3), 2 * np.arange(3)] = 0.6
        expected[np.arange(3), 2 * np.arange(3) + 1] = 0.8
        self.assertEqual(vectors.dtype, np.float32)
        np.testing.assert_allclose(vectors, expected)

    def test_rejects_nonfinite_or_zero_vectors(self):
        tokenizer = Mock(return_value={"attention_mask": torch.ones((1, 1))})
        for fill in [float("nan"), float("inf"), 0.0]:
            with self.subTest(fill=fill):
                model = Mock(return_value=SimpleNamespace(
                    last_hidden_state=torch.full((1, 1, 768), fill)
                ))
                with self.assertRaisesRegex(ValueError, "invalid embeddings"):
                    encoder015.encode_mpnet(["wood"], tokenizer, model)

    def test_empty_input_returns_an_empty_matrix_without_calls(self):
        tokenizer = Mock()
        model = Mock()
        vectors = encoder015.encode_mpnet([], tokenizer, model)
        self.assertEqual(vectors.shape, (0, 768))
        self.assertEqual(vectors.dtype, np.float32)
        tokenizer.assert_not_called()
        model.assert_not_called()

    def test_rejects_nonpositive_batch_size(self):
        with self.assertRaisesRegex(ValueError, "Batch size must be positive"):
            encoder015.encode_mpnet([], Mock(), Mock(), batch_size=0)


if __name__ == "__main__":
    unittest.main()
