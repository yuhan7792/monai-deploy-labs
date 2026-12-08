# SPDX-License-Identifier: Apache-2.0

import json
import math

import numpy as np

from monai.deploy.core import Fragment, Operator, OperatorSpec


def _statistics(data: np.ndarray) -> dict[str, float]:
    return {
        "min": float(data.min()),
        "max": float(data.max()),
        "mean": float(data.mean()),
        "std_population": float(data.std()),
    }


class IntensityClippingOperator(Operator):
    """Clip a finite float64 image array to configurable intensity limits."""

    def __init__(self, fragment: Fragment, *args, lower: float, upper: float, **kwargs):
        if not (math.isfinite(lower) and math.isfinite(upper) and lower < upper):
            raise ValueError("Clipping limits must be finite and lower must be less than upper.")
        self.lower = float(lower)
        self.upper = float(upper)
        self.index = 0
        super().__init__(fragment, *args, **kwargs)

    def setup(self, spec: OperatorSpec):
        spec.input("in1")
        spec.output("out1")

    def compute(self, op_input, op_output, context):
        data_in = op_input.receive("in1")
        if not isinstance(data_in, np.ndarray) or data_in.dtype != np.float64:
            raise TypeError("IntensityClippingOperator expects a float64 ndarray.")
        # 拒絕空陣列與非有限值，確保統計值及下游輸出有效。
        if data_in.size == 0 or not np.isfinite(data_in).all():
            raise ValueError("Input must be non-empty and contain no NaN or Inf.")

        # 不指定 out，保留上游陣列並送出相同形狀及型別的新陣列。
        data_out = np.clip(data_in, self.lower, self.upper)
        below = int(np.count_nonzero(data_in < self.lower))
        above = int(np.count_nonzero(data_in > self.upper))
        count = below + above
        statistics = {
            "lower": self.lower,
            "upper": self.upper,
            "shape": list(data_in.shape),
            "dtype": str(data_in.dtype),
            "before": _statistics(data_in),
            "after": _statistics(data_out),
            "total_channel_elements": data_in.size,
            "below_lower": below,
            "above_upper": above,
            "clipped_channel_elements": count,
            "clipped_ratio": count / data_in.size,
        }
        self.index += 1
        print(f"Number of times operator {self.name} whose class is defined in {__name__} called: {self.index}")
        print(f"Clipping statistics: {json.dumps(statistics, allow_nan=False)}")
        op_output.emit(data_out, "out1")
