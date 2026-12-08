"""Verify the official and modified outputs and compare their decoded RGB values."""
from hashlib import file_digest
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage import filters, io
from skimage.metrics import structural_similarity

EVIDENCE = Path(__file__).resolve().parent
BASELINE = EVIDENCE.parent / "baseline"


def load_image(path):
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    with Image.open(path) as image:
        file_format = image.format
        image.verify()
    with Image.open(path) as image:
        image.load()
        loaded = image.copy()
    print(f"{path.relative_to(EVIDENCE.parent)} | {file_format} | {loaded.width}×{loaded.height} {loaded.mode}"
          f" | {path.stat().st_size} bytes | SHA-256={digest} | Decode: PASS")
    return loaded


def describe(array):
    return {"shape": list(array.shape), "dtype": str(array.dtype),
            "min": float(np.min(array)), "max": float(np.max(array))}


def verify_pipeline(image_path, output_a, output_b):
    original = io.imread(image_path)[:, :, :3]
    sobel = filters.sobel(original)
    ranges = {"decoded_input": describe(original), "sobel_out1": describe(sobel)}
    for version, output, median in (
        ("version_a", output_a, filters.median(sobel)),
        ("version_b", output_b, filters.median(sobel, footprint=np.ones((5, 5, 3), dtype=bool))),
    ):
        gaussian = filters.gaussian(median, sigma=0.2, channel_axis=2)
        emitted = (gaussian * 255).astype(np.uint8) if gaussian.max() <= 1 else gaussian
        np.testing.assert_array_equal(emitted, output)
        ranges[version] = {
            "median_out1": describe(median),
            "gaussian_before_conversion": describe(gaussian),
            "gaussian_out1": describe(emitted),
        }
        print(f"{version}: verified in-memory pipeline matches every pixel of the app output.")
    return ranges


def compare(a, b):
    difference = b.astype(np.float64) - a.astype(np.float64)
    mse = float(np.mean(np.square(difference)))
    changed = np.any(difference != 0, axis=2)
    peak = 255
    ssim_parameters = {
        "data_range": peak, "channel_axis": 2, "win_size": 7,
        "gaussian_weights": False, "use_sample_covariance": True, "K1": 0.01, "K2": 0.03,
    }
    return {
        "width": a.shape[1], "height": a.shape[0], "color_mode": "RGB", "dtype": str(a.dtype),
        "value_scale": [0, peak], "difference_direction": "Version B minus Version A",
        "mae": float(np.mean(np.abs(difference))), "mse": mse,
        "psnr_db": 10 * math.log10(peak**2 / mse) if mse else "+inf",
        "psnr_data_range": peak,
        "ssim": float(structural_similarity(a, b, **ssim_parameters)),
        "ssim_parameters": ssim_parameters,
        "different_pixels_rule": "A spatial pixel differs if at least one of its RGB components differs.",
        "different_pixels": int(changed.sum()), "total_pixels": int(changed.size),
        "different_pixel_ratio": float(changed.mean()),
        "different_pixel_percent": 100 * float(changed.mean()),
        "version_a_mean_component_value": float(a.mean()),
        "version_b_mean_component_value": float(b.mean()),
        "version_b_lower_component_percent": 100 * float(np.mean(difference < 0)),
        "max_absolute_component_difference": float(np.max(np.abs(difference))),
    }


def make_comparison(images, destination):
    labels = ("Original Input Image", "Version A: Baseline", "Version B: Modified Median Filter")
    panel_width, panel_height = images[0].width * 2, images[0].height * 2
    margin, gap, heading = 40, 48, 108
    canvas = Image.new("RGB", (margin * 2 + panel_width * 3 + gap * 2,
                               heading + panel_height + margin), "#ffffff")
    drawing = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    for index, (label, image) in enumerate(zip(labels, images, strict=True)):
        x = margin + index * (panel_width + gap)
        drawing.text((x + panel_width / 2, heading / 2), label, anchor="mm", font=font, fill="#172132")
        display = image.resize((panel_width, panel_height), Image.Resampling.LANCZOS)
        canvas.paste(display, (x, heading))
    with destination.open("xb") as stream:
        canvas.save(stream, format="PNG", dpi=(300, 300))


original = BASELINE / "input/brain_mr_input.jpg"
images = [load_image(path) for path in (
    original, BASELINE / "output/final_output.png", EVIDENCE / "output/final_output.png",
)]
if not all(image.size == images[0].size and image.mode == "RGB" for image in images):
    raise ValueError("Comparison requires the same resolution and RGB color mode.")
a, b = (np.asarray(image) for image in images[1:])
if a.dtype != np.uint8 or b.dtype != np.uint8:
    raise ValueError("Comparison requires matching uint8 RGB scales.")
ranges = verify_pipeline(original, a, b)
metrics = compare(a, b)
metrics["verified_pipeline_ranges"] = ranges
with (EVIDENCE / "image_metrics.json").open("x", encoding="utf-8") as stream:
    json.dump(metrics, stream, indent=2, ensure_ascii=False, allow_nan=False)
    stream.write("\n")
print(json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False))
comparison = EVIDENCE / "modified_comparison.png"
make_comparison(images, comparison)
print("Three-column comparison at 2× display scale; original image files did not change.")
load_image(comparison)
