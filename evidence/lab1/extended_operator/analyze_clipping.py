"""Measure Version B's actual operators before choosing the Version C bounds."""
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.filters import gaussian

from median_operator import MedianOperator
from monai.deploy.core import Application
from sobel_operator import SobelOperator

EVIDENCE = Path(__file__).resolve().parent
INPUT = EVIDENCE.parent / "baseline/input/brain_mr_input.jpg"
REFERENCE = EVIDENCE.parent / "modified_filter/output/final_output.png"


class InputPort:
    def __init__(self, data):
        self.data = data

    def receive(self, port):
        assert port == "in1"
        return self.data


class OutputPort:
    def emit(self, data, port):
        assert port == "out1"
        self.data = data


app = Application()
sobel_output = OutputPort()
median_output = OutputPort()
SobelOperator(app, input_path=INPUT, name="probe_sobel").compute(None, sobel_output, None)
MedianOperator(app, name="probe_median").compute(InputPort(sobel_output.data), median_output, None)
values = median_output.data
assert values.shape == (512, 416, 3) and values.dtype == np.float64 and np.isfinite(values).all()
reconstructed = gaussian(values, sigma=0.2, channel_axis=2)
assert reconstructed.max() <= 1
with Image.open(REFERENCE) as image:
    np.testing.assert_array_equal((reconstructed * 255).astype(np.uint8), np.asarray(image))
percentiles = (0, 25, 50, 75, 90, 95, 99, 100)
upper = float(np.percentile(values, 95, method="linear"))
lower = 0.0
candidate = np.clip(values, lower, upper)
assert np.isfinite(upper) and lower < upper < values.max()
assert candidate.min() < candidate.max() and np.any(candidate != values)
with INPUT.open("rb") as stream:
    digest = file_digest(stream, "sha256").hexdigest()

result = {
    "input_sha256": digest, "shape": list(values.shape), "dtype": str(values.dtype),
    "total_channel_elements": values.size, "nonzero_channel_elements": int(np.count_nonzero(values)),
    "mean": float(values.mean()), "std_population": float(values.std()),
    "percentiles_linear": {str(p): float(np.percentile(values, p, method="linear")) for p in percentiles},
    "positive_percentiles_linear": {
        str(p): float(np.percentile(values[values > 0], p, method="linear")) for p in percentiles
    },
    "chosen_limits": {"lower": lower, "upper": upper},
    "candidate_clipped_above": int(np.count_nonzero(values > upper)),
    "candidate_input_equals_upper": int(np.count_nonzero(values == upper)),
    "candidate_output_min": float(candidate.min()), "candidate_output_max": float(candidate.max()),
    "reconstructed_version_b_matches_png": True,
}
print(json.dumps(result, indent=2, allow_nan=False))
with (EVIDENCE / "clipping_parameter_analysis.json").open("x", encoding="utf-8") as stream:
    json.dump(result, stream, indent=2, allow_nan=False)
    stream.write("\n")
