"""Render the Lab 2 report figures from the saved image, JSON and model diagnostics."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import PercentFormatter
import numpy as np
from PIL import Image

base = Path(__file__).resolve().parent
metrics = json.loads((base / "model_output_validation.json").read_text())
label = json.loads((base / "baseline_output.json").read_text())
assert label == metrics["prediction_label"] and metrics["baseline_agreement"]
device = metrics["official_classifier_event"]["input_tensor"]["device"]
with Image.open(base / "input/AbdomenCT_007000.jpeg") as image:
    pixels = np.asarray(image)

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "#192f43", "axes.labelcolor": "#192f43"})
figure = plt.figure(figsize=(13, 6.4), facecolor="#ffffff")
figure.text(.055, .93, "MedNIST  |  Official SDK 3.5.0 Baseline", fontsize=25, weight="bold")
figure.text(.055, .877, f"Official JSON prediction: {label}    |    Observed inference device: {device}", fontsize=14)
image_ax = figure.add_axes([.06, .20, .32, .60])
image_ax.imshow(pixels, cmap="gray", interpolation="nearest", vmin=0, vmax=255)
image_ax.axis("off")
figure.text(.22, .145, "AbdomenCT_007000.jpeg  ·  64 × 64 grayscale", ha="center", fontsize=11)

plot = figure.add_axes([.50, .20, .42, .59])
rows = metrics["classes"]
probability = [row["probability"] for row in rows]
colors = ["#13766f" if row["label"] == label else "#8ba7be" for row in rows]
y = np.arange(len(rows))
plot.barh(y, probability, height=.60, color=colors, zorder=3)
plot.set_yticks(y, [row["label"] for row in rows], fontsize=11)
plot.invert_yaxis()
plot.set_xlim(0, .25)
plot.set_xticks(np.arange(0, .251, .05))
plot.xaxis.set_major_formatter(PercentFormatter(xmax=1))
plot.set_title("Independent softmax probabilities", loc="left", fontsize=14, fontweight="bold", pad=12)
plot.grid(axis="x", color="#dce5ec", zorder=0)
plot.tick_params(length=0, pad=7)
for spine in plot.spines.values():
    spine.set_visible(False)
for index, score in enumerate(probability):
    plot.text(score + .004, index, f"{score:.2%}", va="center", fontsize=10)
figure.text(.50, .115, f"Independent top-class probability: {metrics['confidence']:.4%}", fontsize=11, weight="bold")
figure.text(.055, .055, "Class probabilities come from a separate inference run. The official JSON contains only the class label.", fontsize=10)
figure.savefig(base / "baseline_result.png", dpi=300)
plt.close(figure)

figure, ax = plt.subplots(figsize=(11.5, 9.0), facecolor="#f4f8fb")
ax.set(xlim=(0, 12), ylim=(0, 10))
ax.axis("off")
ax.text(6, 9.72, "MedNIST Baseline  |  Official dataflow", ha="center", va="center", fontsize=21, weight="bold")
cards = [
    ("Input image", "AbdomenCT_007000.jpeg  |  64 × 64 grayscale  |  Path passed to loader"),
    ("LoadPILOperator  |  executed once", "Pillow convert('L') → uint8 ndarray → SDK Image  |  output port image"),
    ("MedNISTClassifierOperator  |  executed once", "image → channel-first → scale [0,1] → batch → float32 (1,1,64,64) on cuda:0"),
    ("TorchScript DenseNet121 → class label", "float32 logits (1,6) on cuda:0 → argmax 0 → AbdomenCT  |  result_text"),
    ("Baseline outputs", 'Classifier writes output.json ("AbdomenCT")  |  result_text → text'),
    ("DICOMTextSRWriterOperator  |  executed once", "text → DICOM SR file  |  copy_tags=False  |  study_selected_series_list optional"),
]
for index, (heading, description) in enumerate(cards):
    top = 9.15 - index * 1.48
    special = index in (2, 3)
    panel = FancyBboxPatch((.5, top - 1.06), 11, 1.06, boxstyle="round,pad=.08",
                           facecolor="#e5f3f1" if special else "white",
                           edgecolor="#13766f" if special else "#7191a7", linewidth=1.4)
    ax.add_patch(panel)
    ax.text(.8, top - .32, heading, fontsize=14, weight="bold", va="center")
    ax.text(.8, top - .75, description, fontsize=10.5, va="center")
    if index < len(cards) - 1:
        ax.add_patch(FancyArrowPatch((6, top - 1.12), (6, top - 1.42), arrowstyle="-|>",
                                    mutation_scale=14, color="#52718a", linewidth=1.2))
figure.subplots_adjust(left=.04, right=.96, top=.97, bottom=.03)
figure.savefig(base / "baseline_dataflow.png", dpi=300)
plt.close(figure)

for name in ("baseline_result.png", "baseline_dataflow.png"):
    with Image.open(base / name) as image:
        size = image.size
        image.verify()
    print(f"{name}: {size[0]} × {size[1]} px (300 dpi); PNG verification PASS")
