import unittest

import numpy as np
from scripts.hybrid004 import hybrid_rankings


class HybridTest(unittest.TestCase):
    def test_skips_duplicate_frequency_outputs(self):
        ridge = np.array([[2, 4, 0, 3, 1, 5], [5, 4, 3, 2, 1, 0]])
        self.assertEqual(hybrid_rankings(ridge, 6).tolist(), [[0, 1, 2, 4, 3, 5], [0, 1, 2, 5, 4, 3]])
