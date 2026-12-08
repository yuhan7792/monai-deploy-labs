"""Verify the measured clipping and create the three-version comparison figures."""
from hashlib import file_digest
from itertools import combinations
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage import filters, io
from skimage.metrics import structural_similarity

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "baseline"
MODIFIED = HERE.parent / "modified_filter"
PEAK = 255
SSIM = dict(data_range=PEAK, channel_axis=2, win_size=7, gaussian_weights=False,
            use_sample_covariance=True, K1=0.01, K2=0.03)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
OUTPUT = "output/final_output.png"


def load_image(path):
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    with Image.open(path) as image:
        file_format = image.format
        image.verify()
    with Image.open(path) as image:
        image.load()
        loaded = image.copy()
    info = {"format": file_format, "width": loaded.width, "height": loaded.height,
            "mode": loaded.mode, "bytes": path.stat().st_size, "sha256": digest}
    print(f"{path.name}: {json.dumps(info)} | decode PASS")
    return loaded, info


def measure(a, b):
    difference = b.astype(np.float64) - a.astype(np.float64)
    mse = float(np.mean(np.square(difference)))
    changed = np.any(difference != 0, axis=2)
    return {
        "mae": float(np.mean(np.abs(difference))), "mse": mse,
        "psnr_db": 10 * math.log10(PEAK**2 / mse) if mse else "+inf",
        "ssim": float(structural_similarity(a, b, **SSIM)),
        "different_pixels": int(changed.sum()), "total_pixels": changed.size,
        "different_pixel_percent": float(changed.mean() * 100),
        "max_absolute_channel_difference": float(np.abs(difference).max()),
    }


def describe(values):
    return {"shape": list(values.shape), "dtype": str(values.dtype),
            "min": float(values.min()), "max": float(values.max()),
            "mean": float(values.mean()), "std_population": float(values.std())}


def save_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def verify_pipeline(path, outputs, limits, runtime):
    original = io.imread(path)[:, :, :3]
    sobel = filters.sobel(original)
    median_a = filters.median(sobel)
    median_b = filters.median(sobel, footprint=np.ones((5, 5, 3), dtype=bool))
    clipped = np.clip(median_b, limits["lower"], limits["upper"])
    stages_c = {"read_image": describe(original), "sobel": describe(sobel), "median": describe(median_b),
                "clipping": describe(clipped)}
    np.testing.assert_equal(list(median_b.shape), runtime["shape"])
    assert str(median_b.dtype) == runtime["dtype"]
    np.testing.assert_equal(int(np.count_nonzero(median_b != clipped)), runtime["clipped_channel_elements"])
    for phase, stage in (("before", median_b), ("after", clipped)):
        for field, value in runtime[phase].items():
            np.testing.assert_allclose(describe(stage)[field], value, rtol=0, atol=1e-15)
    for version, values in (("A", median_a), ("B", median_b), ("C", clipped)):
        smooth = filters.gaussian(values, sigma=0.2, channel_axis=2)
        result = (smooth * PEAK).astype(np.uint8) if smooth.max() <= 1 else smooth
        np.testing.assert_array_equal(result, outputs[version])
        if version == "C":
            stages_c["gaussian_before_conversion"] = describe(smooth)
            stages_c["gaussian_out1"] = describe(result)
        print(f"Version {version}: reconstructed pixels match app output (PASS)")
    return stages_c


def save_png(canvas, path):
    with path.open("xb") as stream:
        canvas.save(stream, format="PNG", dpi=(300, 300))
    with Image.open(path) as image:
        image.verify()
    print(f"{path.name}: {canvas.width}×{canvas.height} px, 300 dpi, verify PASS")


def comparison_figure(images):
    titles = ("Original Input Image", "Version A: Baseline",
              "Version B: Modified Median Filter", "Version C: Extended Operator")
    width, height = images[0].width * 2, images[0].height * 2
    margin, gap, header = 40, 48, 108
    canvas = Image.new("RGB", (margin * 2 + width * len(images) + gap * (len(images) - 1),
                               header + height + margin), "#fff")
    draw = ImageDraw.Draw(canvas)
    heading = ImageFont.truetype(f"{FONT}-Bold.ttf", 36)
    for index, (label, image) in enumerate(zip(titles, images, strict=True)):
        x = margin + index * (width + gap)
        draw.text((x + width / 2, header / 2), label, anchor="mm", fill="#172132", font=heading)
        canvas.paste(image.resize((width, height), Image.Resampling.LANCZOS), (x, header))
    save_png(canvas, HERE / "extended_comparison.png")


def dataflow_figure(stages, info):
    def array_line(key):
        stage = stages[key]
        shape = " × ".join(str(value) for value in stage["shape"])
        return f'ndarray {stage["dtype"]}  |  {shape}  |  {stage["min"]:.8g} to {stage["max"]:.8g}'

    cards = (
        ("Input Image", "brain_mr_input.jpg  |  416 × 512 RGB",
         "File path passed to Sobel; this edge has no SDK input port", "read_image", "#fff", "#446178"),
        ("SobelOperator", "Read image and detect edges  |  CountCondition(self, 1)",
         "File Path → out1  |  out1 connects to Median in1", "sobel", "#fff", "#446178"),
        ("MedianOperator", "Local median  |  Version B footprint retained: 5 × 5 × 3",
         "in1 → out1  |  out1 connects to IntensityClipping in1", "median", "#fff5e4", "#945912"),
        ("IntensityClippingOperator", "NEW in Version C  |  Clamp to [0, 0.11370576795407478]",
         "in1 → out1  |  out1 connects to Gaussian in1", "clipping", "#e8f8f2", "#166650"),
        ("GaussianOperator", "Smooth and write PNG  |  sigma=0.2, channel_axis=2",
         "in1 → out1 (no downstream)  |  save the same uint8 array", "gaussian_out1", "#fff", "#446178"),
        ("Output Image", f'final_output.png  |  {info["width"]} × {info["height"]} RGB',
         "PNG written by GaussianOperator", "gaussian_out1", "#fff", "#446178"),
    )
    width, height = 1900, 2020
    canvas = Image.new("RGB", (width, height), "#f2f5f8")
    draw = ImageDraw.Draw(canvas)
    top_font = ImageFont.truetype(f"{FONT}-Bold.ttf", 61)
    title_font = ImageFont.truetype(f"{FONT}-Bold.ttf", 46)
    body_font = ImageFont.truetype(f"{FONT}.ttf", 34)
    label_color = "#192b3d"
    left, right, top, card_height, gap = 150, 1750, 145, 239, 66
    x_center = width // 2
    draw.text((x_center, 67), "Version C  |  Simple Imaging Dataflow",
              anchor="mm", fill=label_color, font=top_font)
    for index, (title, action, ports, stage, background, border) in enumerate(cards):
        y = top + index * (card_height + gap)
        draw.rounded_rectangle((left, y, right, y + card_height), radius=26,
                               fill=background, outline=border, width=4)
        draw.text((left + 50, y + 24), title, fill=border, font=title_font)
        for row, line in enumerate((action, ports, array_line(stage))):
            draw.text((left + 50, y + 91 + row * 45), line, fill=label_color, font=body_font)
        if index < len(cards) - 1:
            start, end = y + card_height + 8, y + card_height + gap - 10
            draw.line((x_center, start, x_center, end - 14), fill="#446178", width=8)
            draw.polygon(((x_center - 15, end - 17), (x_center + 15, end - 17), (x_center, end)), fill="#446178")
    save_png(canvas, HERE / "extended_dataflow.png")


input_path = BASELINE / "input/brain_mr_input.jpg"
paths = [input_path, BASELINE / OUTPUT, MODIFIED / OUTPUT, HERE / OUTPUT]
loaded = [load_image(path) for path in paths]
images = [item[0] for item in loaded]
assert all(image.mode == "RGB" and image.size == (416, 512) for image in images)
outputs = dict(zip("ABC", (np.asarray(image) for image in images[1:]), strict=True))
assert all(image.dtype == np.uint8 for image in outputs.values())

parameter_analysis = json.loads((HERE / "clipping_parameter_analysis.json").read_text())
limits = parameter_analysis["chosen_limits"]
prefix = "Clipping statistics: "
line, = [line for line in (HERE / "extended_stdout.log").read_text().splitlines() if line.startswith(prefix)]
runtime = json.loads(line.removeprefix(prefix))
assert runtime["lower"] == limits["lower"] and runtime["upper"] == limits["upper"]
assert runtime["above_upper"] == parameter_analysis["candidate_clipped_above"]
stages = verify_pipeline(input_path, outputs, limits, runtime)

pairs = {f"{a}_vs_{b}": measure(outputs[a], outputs[b]) for a, b in combinations("ABC", 2)}
previous = json.loads((MODIFIED / "image_metrics.json").read_text())
for key, value in pairs["A_vs_B"].items():
    previous_key = "max_absolute_component_difference" if key == "max_absolute_channel_difference" else key
    assert value == previous[previous_key], (key, value, previous[previous_key])
print("A vs B: all recomputed metrics match the saved Version B metrics (PASS).")
statistics_path = HERE / "clipping_statistics.json"
if statistics_path.exists():
    assert json.loads(statistics_path.read_text()) == runtime
else:
    save_json(statistics_path, runtime)
metrics = {
    "data_range": PEAK, "ssim_parameters": SSIM, "pixel_scale": [0, PEAK],
    "changed_pixel_definition": "At least one RGB channel differs at the same spatial position.",
    "pairs": pairs, "files": dict(zip(("input", "A", "B", "C"), (item[1] for item in loaded), strict=True)),
    "mean_channel_intensities": {label: float(data.mean()) for label, data in outputs.items()},
    "version_c_verified_stage_values": stages,
}
save_json(HERE / "three_version_metrics.json", metrics)
print(json.dumps(metrics, indent=2, allow_nan=False))
comparison_figure(images)
dataflow_figure(stages, loaded[-1][1])
