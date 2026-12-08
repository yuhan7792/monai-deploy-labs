"""Validate the two saved runs and render figures from the measured evidence."""
from collections import Counter
from hashlib import file_digest
import json
import math
from pathlib import Path
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import PercentFormatter
import numpy as np
from PIL import Image

from result_contract import INFERENCE_FIELDS, MEDNIST_CLASSES, RESULT_SCHEMA, validate_result

BASE = Path(__file__).resolve().parent
BASELINE = BASE.parent / "baseline"
LABELS = ("LoaderOperator", "InferenceOperator", "ConfidenceCheckOperator", "ResultWriterOperator")
ABS_TOL, REL_TOL = 1e-6, 1e-5


def read_json(path):
    return json.loads(path.read_text())


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify_case(name, threshold, requires_review, official):
    folder = BASE / name
    result = read_json(folder / "output.json")
    validate_result(result)
    assert result["confidence_threshold"] == threshold and result["review_required"] is requires_review
    assert result["prediction"] == official["official_json"] and result["prediction_index"] == official["prediction_index"]
    metadata = read_json(BASE.parent / "assets/asset_provenance.json")
    assert result["model_sha256"] == metadata["model"]["sha256"]
    assert result["image"] == Path(metadata["image"]["path"]).name
    assert result["device"] == official["model_input"]["device"] == "cuda:0"

    stdout = (folder / "stdout.log").read_text().splitlines()
    prefix = "INFERENCE "
    event, = (json.loads(line.removeprefix(prefix)) for line in stdout if line.startswith(prefix))
    completed = [line.split()[1] for line in stdout if line.startswith("OPERATOR_COMPLETED ")]
    assert completed == list(LABELS)
    assert all(event[field] == result[field] for field in INFERENCE_FIELDS)
    assert event["classes"] == MEDNIST_CLASSES
    assert event["input"] == {"shape": official["model_input"]["shape"],
                              "dtype": official["model_input"]["dtype"], "device": "cuda:0"}
    assert event["output"] == {"shape": official["model_output"]["shape"],
                               "dtype": official["model_output"]["dtype"], "device": "cuda:0"}
    assert math.isclose(event["probability_sum"], 1, abs_tol=1e-12)
    differences = {}
    for key, evidence_name in (("logits", "logit"), ("probabilities", "probability")):
        baseline_values = [row[evidence_name] for row in official["classes"]]
        np.testing.assert_allclose(event[key], baseline_values, rtol=REL_TOL, atol=ABS_TOL)
        differences[key] = max(abs(a - b) for a, b in zip(event[key], baseline_values, strict=True))
    execution = (folder / "execution.log").read_text()
    exit_code = int(re.search(r"^Exit Code: (\d+)$", execution, re.M)[1])
    assert exit_code == 0
    elapsed = float(re.search(r"^Wall clock: ([\d.]+) seconds", execution, re.M)[1])
    cuda_error = "failed with 'CUDA driver version is insufficient for CUDA runtime version' (35)" in execution
    return {
        "application_time_s": elapsed, "exit_code": exit_code,
        "operator_counts": dict(Counter(completed)), "cuda_error_35": cuda_error,
        "output_sha256": sha256(folder / "output.json"),
        "max_absolute_difference_from_baseline": differences, "inference_event": event, "result": result,
    }


def draw_dataflow(result):
    figure, axes = plt.subplots(figsize=(11.7, 7.8), facecolor="#f3f7fb")
    axes.set(xlim=(0, 12), ylim=(0, 8))
    axes.axis("off")
    axes.text(6, 7.72, "MedNIST  |  Four-Operator dataflow", ha="center", fontsize=22, weight="bold")
    items = (
        ("1   LoaderOperator", "JPEG Path → Pillow grayscale → image out",
         "image · SDK Image + metadata · uint8 (64, 64)"),
        ("2   InferenceOperator", "image in → official transforms → DenseNet121 → inference out",
         f'float32 (1, 1, 64, 64) → logits (1, 6) · {result["device"]} · {result["prediction"]} {result["confidence"]:.6f}'),
        ("3   ConfidenceCheckOperator", "inference in → confidence < threshold → reviewed_result out",
         "Python dict · 0.8 → true · 0.1 → false"),
        ("4   ResultWriterOperator", "reviewed_result in → validated JSON → output.json",
         "Python dict → UTF-8 file · identical schema for both review states"),
    )
    for index, (title, line, data) in enumerate(items):
        y = 5.98 - index * 1.78
        color = "#e4f4ef" if index == 2 else "#ffffff"
        panel = FancyBboxPatch((.55, y), 10.9, 1.30, boxstyle="round,pad=.09",
                               facecolor=color, edgecolor="#4a7894", linewidth=1.3)
        axes.add_patch(panel)
        axes.text(.88, y + .97, title, va="center", fontsize=15, weight="bold")
        axes.text(.88, y + .60, line, va="center", fontsize=11)
        axes.text(.88, y + .25, data, va="center", fontsize=10, color="#314b62")
        if index < len(items) - 1:
            axes.add_patch(FancyArrowPatch((6, y - .06), (6, y - .40), arrowstyle="-|>",
                                           mutation_scale=14, color="#52718a", linewidth=1.3))
    figure.subplots_adjust(left=.03, right=.97, top=.97, bottom=.03)
    figure.savefig(BASE / "refactored_dataflow.png", dpi=300)
    plt.close(figure)


def draw_comparison(cases):
    colors = ["#136e63"] + ["#8ba7be"] * (len(MEDNIST_CLASSES) - 1)
    figure = plt.figure(figsize=(15, 6.5), facecolor="white")
    figure.text(.04, .92, "MedNIST  |  Same scores, two review thresholds", fontsize=25, weight="bold")
    figure.text(.04, .87, "Official sample  ·  Two independent GPU runs on cuda:0", fontsize=13)
    with Image.open(BASELINE / "input/AbdomenCT_007000.jpeg") as source:
        pixels = np.asarray(source)
    image = figure.add_axes([.045, .22, .235, .53])
    image.imshow(pixels, cmap="gray", interpolation="nearest", vmin=0, vmax=255)
    image.axis("off")
    figure.text(.16, .17, "AbdomenCT_007000.jpeg", ha="center", fontsize=11)

    chart = figure.add_axes([.365, .22, .34, .53])
    scores = cases["threshold_080"]["inference_event"]["probabilities"]
    chart.barh(MEDNIST_CLASSES, scores, height=.59, color=colors, zorder=3)
    chart.invert_yaxis()
    chart.set_xlim(0, .25)
    chart.set_xticks(np.arange(0, .251, .05))
    chart.xaxis.set_major_formatter(PercentFormatter(1))
    chart.set_title("Measured softmax probabilities", loc="left", pad=12, weight="bold", fontsize=13)
    chart.grid(axis="x", color="#dce5ec", zorder=0)
    for spine in chart.spines.values():
        spine.set_visible(False)
    chart.tick_params(length=0, pad=6)
    for index, score in enumerate(scores):
        chart.text(score + .004, index, f"{score:.4%}", fontsize=9, va="center")

    panel = figure.add_axes([.75, .19, .225, .58])
    panel.axis("off")
    for index, case in enumerate(cases.values()):
        row = case["result"]
        top = .96 - .43 * index
        panel.add_patch(FancyBboxPatch((.015, top - .36), .97, .36, boxstyle="round,pad=.008",
                                       facecolor=("#fff2df" if row["review_required"] else "#e6f4f0"), linewidth=0))
        panel.text(.07, top - .08, f'Threshold {row["confidence_threshold"]:.1f}', fontsize=13, weight="bold")
        panel.text(.07, top - .18, f'review_required = {str(row["review_required"]).lower()}', fontsize=10)
        panel.text(.07, top - .28, f'{row["prediction"]}  |  confidence {row["confidence"]:.4%}', fontsize=9)
    figure.text(.04, .066, "Both runs produced identical logits and probabilities. The 0.1 threshold serves only to test the review path.",
                fontsize=10)
    figure.savefig(BASE / "confidence_comparison.png", dpi=300)
    plt.close(figure)


official = read_json(BASELINE / "model_output_validation.json")
assert official["official_json"] == read_json(BASELINE / "baseline_output.json")
assert RESULT_SCHEMA == read_json(BASE / "json_schema.json")
cases = {name: verify_case(name, threshold, needed, official) for name, threshold, needed in (
    ("threshold_080", 0.8, True), ("threshold_010", 0.1, False),
)}
result1, result2 = (case["result"] for case in cases.values())
assert result1.keys() == result2.keys()
assert result1["class_probabilities"] == result2["class_probabilities"]
metadata = {
    "baseline_prediction": official["official_json"], "baseline_confidence": official["confidence"],
    "baseline_device": official["model_input"]["device"],
    "baseline_independent_logits": [row["logit"] for row in official["classes"]],
    "baseline_independent_probabilities": [row["probability"] for row in official["classes"]],
    "baseline_app_seconds": float(re.search(r"Wall clock: ([\d.]+)", (BASELINE / "baseline_timing.txt").read_text())[1]),
    "comparison_tolerance": {"atol": ABS_TOL, "rtol": REL_TOL}, "cases": cases,
}
report = BASE / "baseline_vs_refactored.json"
if report.exists():
    assert read_json(report) == metadata
else:
    with report.open("x") as destination:
        json.dump(metadata, destination, indent=2, allow_nan=False)
        destination.write("\n")
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "#192f43"})
draw_dataflow(result1)
draw_comparison(cases)
for file in ("refactored_dataflow.png", "confidence_comparison.png"):
    with Image.open(BASE / file) as image:
        size = image.size
        image.verify()
    print(f"{file}: {size}, PNG verification PASS")
for name, case in cases.items():
    print(name, "schema, threshold, execution, and baseline agreement PASS",
          case["max_absolute_difference_from_baseline"])
