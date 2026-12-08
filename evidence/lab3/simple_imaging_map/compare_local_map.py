"""Compare the actual Lab 1 baseline and Lab 3 outputs without modifying them."""
import argparse
from hashlib import file_digest
from importlib.metadata import PackageNotFoundError, version
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.metrics import structural_similarity

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
BASELINE = PROJECT / "evidence/lab1/baseline"
SIMPLE_APP = Path("upstream/monai-deploy-app-sdk/examples/apps/simple_imaging_app")
DATA_RANGE = 255
SSIM_OPTIONS = {"data_range": 255, "channel_axis": 2, "win_size": 7, "gaussian_weights": False,
                "use_sample_covariance": True, "K1": 0.01, "K2": 0.03}


def file_info(path):
    with path.open("rb") as contents:
        return {"path": str(path.relative_to(PROJECT)), "bytes": path.stat().st_size,
                "sha256": file_digest(contents, "sha256").hexdigest()}


def read_image(path):
    with Image.open(path) as source:
        source.verify()
    with Image.open(path) as source:
        source.load()
        return source.copy()


def versions(path):
    container = {row["name"].lower().replace("_", "-"): row["version"]
                 for row in json.loads(path.read_text())}
    result = {}
    for name in ("monai-deploy-app-sdk", "holoscan-cu12", "holoscan-cli", "scikit-image",
                 "numpy", "scipy", "pillow", "imageio", "setuptools", "monai", "torch"):
        try:
            local = version(name)
        except PackageNotFoundError:
            local = None
        result[name] = {"local": local, "map": container.get(name)}
    return result


def make_comparison(images):
    labels = ("Original Input Image", "Local Output", "MAP Output")
    width, height = 832, 1024
    margin, gap, header = 40, 48, 108
    canvas = Image.new("RGB", (2 * margin + 3 * width + 2 * gap, header + height + margin), "#ffffff")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    for index, (label, image) in enumerate(zip(labels, images, strict=True)):
        x = margin + index * (width + gap)
        draw.text((x + width / 2, header / 2), label, font=font, fill="#172132", anchor="mm")
        canvas.paste(image.resize((width, height), Image.Resampling.LANCZOS), (x, header))
    with (HERE / "local_vs_map_comparison.png").open("xb") as stream:
        canvas.save(stream, format="PNG", dpi=(300, 300))
    read_image(HERE / "local_vs_map_comparison.png")


parser = argparse.ArgumentParser()
parser.add_argument("--runner-suffix", default="")
parser.add_argument("--image-suffix", default="")
args = parser.parse_args()
local_input = BASELINE / "input/brain_mr_input.jpg"
runner_input = PROJECT / SIMPLE_APP / "input/brain_mr_input.jpg"
local_path = BASELINE / "output/final_output.png"
map_path = HERE / f"output{args.runner_suffix}" / "final_output.png"
local_input_info, runner_input_info = file_info(local_input), file_info(runner_input)
assert local_input_info["sha256"] == runner_input_info["sha256"]
local_file, map_file = file_info(local_path), file_info(map_path)
original, local, map_image = (read_image(path) for path in (local_input, local_path, map_path))
assert local.size == map_image.size and local.mode == map_image.mode == "RGB"
a, b = np.asarray(local), np.asarray(map_image)
assert a.dtype == b.dtype == np.uint8
difference = b.astype(np.float64) - a.astype(np.float64)
mse = float(np.mean(np.square(difference)))
spatial_difference = np.any(a != b, axis=2)
report = {
    "input": {"local": local_input_info, "runner": runner_input_info},
    "output": {"local": local_file, "map": map_file, "resolution": list(local.size),
               "color_mode": "RGB", "dtype": "uint8",
               "matching_sha256": local_file["sha256"] == map_file["sha256"],
               "pixel_arrays_identical": not spatial_difference.any()},
    "metrics": {
        "data_range": DATA_RANGE, "mae": float(np.mean(np.abs(difference))), "mse": mse,
        "psnr_db": 10 * math.log10(DATA_RANGE**2 / mse) if mse else "+inf",
        "psnr_infinity_encoding": '"+inf" denotes positive infinity when MSE is zero',
        "ssim": float(structural_similarity(a, b, **SSIM_OPTIONS)), "ssim_options": SSIM_OPTIONS,
        "max_absolute_channel_difference": int(np.max(np.abs(difference))),
        "different_pixels": int(spatial_difference.sum()), "total_pixels": spatial_difference.size,
        "different_pixel_percent": float(100 * spatial_difference.mean()),
        "pixel_difference_rule": "At least one RGB channel at a spatial pixel differs.",
    },
    "package_versions": versions(HERE / f"container_packages{args.image_suffix}.json"),
}
with (HERE / "local_vs_map_metrics.json").open("x", encoding="utf-8") as stream:
    json.dump(report, stream, indent=2, allow_nan=False)
    stream.write("\n")
make_comparison((original, local, map_image))
print(json.dumps(report, indent=2, allow_nan=False))
