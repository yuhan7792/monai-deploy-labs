"""The JSON contract and consistency checks for the four-Operator example."""

import math
import re

from mednist_classifier_monaideploy import MEDNIST_CLASSES

THRESHOLD_DEFAULT = 0.8
MODEL_SHA_PATTERN = r"^[0-9a-f]{64}$"
MODEL_VERSION_PATTERN = r"^local-sha256-[0-9a-f]{12}$"
DEVICE_PATTERN = r"^(cpu|cuda:[0-9]+)$"
PROBABILITY = {"type": "number", "minimum": 0, "maximum": 1}
INFERENCE_FIELDS = {
    "image": {"type": "string", "minLength": 1},
    "prediction": {"enum": MEDNIST_CLASSES},
    "confidence": PROBABILITY,
    "model_version": {"type": "string", "pattern": MODEL_VERSION_PATTERN},
    "inference_time_ms": {"type": "number", "minimum": 0},
    "prediction_index": {"type": "integer", "minimum": 0, "maximum": len(MEDNIST_CLASSES) - 1},
    "class_probabilities": {
        "type": "object",
        "properties": {label: PROBABILITY for label in MEDNIST_CLASSES},
        "required": MEDNIST_CLASSES,
        "additionalProperties": False,
    },
    "device": {"type": "string", "pattern": DEVICE_PATTERN},
    "model_sha256": {"type": "string", "pattern": MODEL_SHA_PATTERN},
}
RESULT_FIELDS = {
    **INFERENCE_FIELDS,
    "confidence_threshold": PROBABILITY,
    "review_required": {"type": "boolean"},
}
RESULT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "MedNIST four-Operator result",
    "description": "Educational image-category classification result.",
    "type": "object",
    "properties": RESULT_FIELDS,
    "required": list(RESULT_FIELDS),
    "additionalProperties": False,
}


def probability(value, name):
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be a finite number between 0 and 1")
    return float(value)


def requires_review(confidence, threshold):
    return probability(confidence, "confidence") < probability(threshold, "confidence_threshold")


def model_version_for(sha256):
    return f"local-sha256-{sha256[:12]}"


def require_fields(record, fields):
    if not isinstance(record, dict):
        raise ValueError("Expected an object")
    if record.keys() != fields.keys():
        raise ValueError(f"Result fields differ: missing={sorted(fields.keys() - record.keys())}, "
                         f"unknown={sorted(record.keys() - fields.keys(), key=str)}")


def validate_inference(record):
    require_fields(record, INFERENCE_FIELDS)
    confidence = probability(record["confidence"], "confidence")
    image = record["image"]
    if not isinstance(image, str) or not image.strip():
        raise ValueError("image must be a nonempty filename")
    index = record["prediction_index"]
    if type(index) is not int or not 0 <= index < len(MEDNIST_CLASSES) or record["prediction"] != MEDNIST_CLASSES[index]:
        raise ValueError("prediction must match the official class index")
    scores = record["class_probabilities"]
    if not isinstance(scores, dict) or scores.keys() != set(MEDNIST_CLASSES):
        raise ValueError("class_probabilities must contain the six official classes")
    values = [probability(scores[label], label) for label in MEDNIST_CLASSES]
    if not math.isclose(math.fsum(values), 1.0, rel_tol=0, abs_tol=1e-12):
        raise ValueError("class_probabilities must sum to 1")
    if index != max(range(len(values)), key=values.__getitem__) or not math.isclose(
        confidence, values[index], rel_tol=0, abs_tol=1e-12
    ):
        raise ValueError("confidence and prediction must match the top probability")
    milliseconds = record["inference_time_ms"]
    if type(milliseconds) not in (int, float) or not 0 <= milliseconds < math.inf:
        raise ValueError("inference_time_ms must be finite and nonnegative")
    device, sha256 = record["device"], record["model_sha256"]
    if not isinstance(device, str) or not re.fullmatch(DEVICE_PATTERN, device):
        raise ValueError("device must be cpu or cuda:<index>")
    if not isinstance(sha256, str) or not re.fullmatch(MODEL_SHA_PATTERN, sha256):
        raise ValueError("model_sha256 must be 64 lowercase hexadecimal digits")
    if record["model_version"] != model_version_for(sha256):
        raise ValueError("model_version must identify the supplied model_sha256")


def validate_result(record):
    require_fields(record, RESULT_FIELDS)
    validate_inference({name: record[name] for name in INFERENCE_FIELDS})
    if record["review_required"] is not requires_review(record["confidence"], record["confidence_threshold"]):
        raise ValueError("review_required must be the boolean determined by confidence and threshold")
