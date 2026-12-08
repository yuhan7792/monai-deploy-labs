"""Exercise the new Holoscan Operator through its real setup and compute methods."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import numpy as np

from app import CLIPPING_LOWER, CLIPPING_UPPER
from intensity_clipping_operator import IntensityClippingOperator
from monai.deploy.core import Application


class ClippingOperatorTests(unittest.TestCase):
    def setUp(self):
        self.fragment = Application()

    def operator(self, lower=CLIPPING_LOWER, upper=CLIPPING_UPPER):
        return IntensityClippingOperator(self.fragment, lower=lower, upper=upper, name="test_clipping")

    def test_setup_ports(self):
        spec = Mock(spec=["input", "output"])
        self.operator().setup(spec)
        spec.input.assert_called_once_with("in1")
        spec.output.assert_called_once_with("out1")
        print("Ports expected and observed: input in1, output out1")

    def test_clips_and_preserves_array(self):
        low, high = CLIPPING_LOWER, CLIPPING_UPPER
        original = np.array([[[-0.2, low, high / 2], [high, high + 0.1, 0.04]]], dtype=np.float64)
        before = original.copy()
        expected = np.array([[[low, low, high / 2], [high, high, 0.04]]], dtype=np.float64)
        receive = Mock(return_value=original)
        emit = Mock()
        self.operator().compute(SimpleNamespace(receive=receive), SimpleNamespace(emit=emit), None)
        receive.assert_called_once_with("in1")
        emit.assert_called_once()
        actual, port = emit.call_args.args
        self.assertEqual(port, "out1")
        print(f"Input={before.tolist()} expected={expected.tolist()} actual={actual.tolist()}")
        print(f"Expected shape={before.shape} dtype={before.dtype}; actual shape={actual.shape} dtype={actual.dtype}")
        np.testing.assert_array_equal(actual, expected)
        np.testing.assert_array_equal(original, before)
        self.assertEqual(actual.shape, before.shape)
        self.assertEqual(actual.dtype, before.dtype)
        self.assertFalse(np.shares_memory(actual, original))
        print("Upstream input is unchanged and output storage is independent.")

    def test_invalid_limits_rejected(self):
        for lower, upper in ((0.5, 0.2), (0.2, 0.2), (np.nan, 1), (0, np.inf), (-np.inf, 1)):
            with self.subTest(lower=lower, upper=upper):
                with self.assertRaisesRegex(ValueError, "finite and lower must be less") as error:
                    self.operator(lower, upper)
                print(f"Limits {(lower, upper)} expected ValueError; actual {error.exception}")

    def test_nan_and_infinities_rejected_without_emitting(self):
        for invalid in (np.nan, np.inf, -np.inf):
            with self.subTest(invalid=invalid):
                data = np.array([[[0.04, invalid, 0.01]]], dtype=np.float64)
                emit = Mock()
                with self.assertRaisesRegex(ValueError, "no NaN or Inf") as error:
                    self.operator().compute(SimpleNamespace(receive=Mock(return_value=data)),
                                            SimpleNamespace(emit=emit), None)
                emit.assert_not_called()
                np.testing.assert_array_equal(data, np.array([[[0.04, invalid, 0.01]]]))
                print(f"Input={data.tolist()} expected ValueError and no emission; actual {error.exception}")

    def test_empty_and_incompatible_dtype_rejected(self):
        for data, error_type in ((np.array([], dtype=np.float64), ValueError),
                                 (np.array([1], dtype=np.float32), TypeError)):
            with self.subTest(shape=data.shape, dtype=data.dtype):
                emit = Mock()
                with self.assertRaises(error_type) as error:
                    self.operator().compute(SimpleNamespace(receive=Mock(return_value=data)),
                                            SimpleNamespace(emit=emit), None)
                emit.assert_not_called()
                print(f"Input shape={data.shape}, dtype={data.dtype} expected {error_type.__name__}; actual {error.exception}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
