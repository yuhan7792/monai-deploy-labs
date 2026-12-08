# SPDX-License-Identifier: Apache-2.0
"""Four-Operator MedNIST teaching example, based on the SDK 3.5.0 baseline."""

from hashlib import file_digest
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter_ns
from types import SimpleNamespace

import numpy as np
import torch
from monai.deploy.conditions import CountCondition
from monai.deploy.core import Application, Operator
from monai.transforms import Compose, EnsureChannelFirst, EnsureType, ScaleIntensity

from mednist_classifier_monaideploy import LoadPILOperator, MEDNIST_CLASSES
from result_contract import THRESHOLD_DEFAULT, model_version_for, probability, requires_review, validate_inference, validate_result


class LoaderOperator(LoadPILOperator):
    """Reuse the official JPEG loader and attach source metadata to the SDK Image."""

    def __init__(self, fragment, *args, input_path, **kwargs):
        if not input_path.is_file() or input_path.suffix.lower() not in {".jpg", ".jpeg"}:
            raise ValueError("Expected one JPEG input file")
        super().__init__(fragment, *args, input_folder=input_path, **kwargs)

    def compute(self, op_input, op_output, context):
        def emit(image, port):
            array = image.asnumpy()
            if array.shape != (64, 64) or array.dtype != np.uint8:
                raise ValueError("Expected the official grayscale 64 × 64 uint8 input")
            op_output.emit({"image": image, "name": self.input_path.name,
                            "mode": "L", "shape": list(array.shape)}, port)

        super().compute(op_input, SimpleNamespace(emit=emit), context)
        print("OPERATOR_COMPLETED LoaderOperator", flush=True)


class InferenceOperator(Operator):
    """Produce a typed prediction payload from the official TorchScript weights."""

    def __init__(self, fragment, *args, app_context, **kwargs):
        self.device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        with Path(app_context.model_path).open("rb") as stream:
            self.model_sha256 = file_digest(stream, "sha256").hexdigest()
        if not app_context.models:
            raise ValueError("The SDK did not recognize the supplied model")
        model = app_context.models.get()
        if model.model_type != "torch_script":
            raise ValueError("Expected the MedNIST TorchScript model")
        self.predictor = model.predictor.to(self.device).eval()
        # Keep the pinned official preprocessing order and defaults.
        self.transform = Compose([EnsureChannelFirst(channel_dim="no_channel"), ScaleIntensity(), EnsureType()])
        super().__init__(fragment, *args, **kwargs)

    def setup(self, spec):
        spec.input("image")
        spec.output("inference")

    def compute(self, op_input, op_output, context):
        payload = op_input.receive("image")
        tensor = self.transform(payload["image"].asnumpy())[None].float().to(self.device)
        if tensor.shape != (1, 1, 64, 64) or tensor.dtype != torch.float32:
            raise ValueError("Invalid MedNIST input tensor contract")
        with torch.no_grad():
            if tensor.is_cuda:
                torch.cuda.synchronize(tensor.device)
            start = perf_counter_ns()
            logits = self.predictor(tensor)
            if tensor.is_cuda:
                torch.cuda.synchronize(tensor.device)
            milliseconds = (perf_counter_ns() - start) / 1_000_000

        if (logits.shape != (1, len(MEDNIST_CLASSES)) or logits.dtype != torch.float32
                or logits.device != tensor.device or not torch.isfinite(logits).all().item()):
            raise ValueError("Invalid MedNIST logits contract")
        # Float64 softmax matches the earlier independent Baseline diagnostic.
        scores = torch.softmax(logits.to(torch.float64), dim=1)[0].tolist()
        index = int(logits.argmax(dim=1).item())
        result = {
            "image": payload["name"],
            "prediction": MEDNIST_CLASSES[index],
            "confidence": scores[index],
            "model_version": model_version_for(self.model_sha256),
            "inference_time_ms": milliseconds,
            "prediction_index": index,
            "class_probabilities": dict(zip(MEDNIST_CLASSES, scores, strict=True)),
            "device": str(tensor.device),
            "model_sha256": self.model_sha256,
        }
        validate_inference(result)
        print("INFERENCE " + json.dumps({
            "image_metadata": {key: payload[key] for key in ("name", "mode", "shape")},
            "input": {"shape": list(tensor.shape), "dtype": str(tensor.dtype), "device": str(tensor.device)},
            "output": {"shape": list(logits.shape), "dtype": str(logits.dtype), "device": str(logits.device)},
            "classes": MEDNIST_CLASSES,
            "logits": logits[0].tolist(), "probabilities": scores,
            "probability_sum": sum(scores), **result,
        }, allow_nan=False), flush=True)
        op_output.emit(result, "inference")
        print("OPERATOR_COMPLETED InferenceOperator", flush=True)


class ConfidenceCheckOperator(Operator):
    """Add a review flag while preserving the inference payload."""

    def __init__(self, fragment, *args, threshold=THRESHOLD_DEFAULT, **kwargs):
        self.threshold = probability(threshold, "confidence_threshold")
        super().__init__(fragment, *args, **kwargs)

    def setup(self, spec):
        spec.input("inference")
        spec.output("reviewed_result")

    def compute(self, op_input, op_output, context):
        result = op_input.receive("inference")
        validate_inference(result)
        op_output.emit({**result, "confidence_threshold": self.threshold,
                        "review_required": requires_review(result["confidence"], self.threshold)}, "reviewed_result")
        print("OPERATOR_COMPLETED ConfidenceCheckOperator", flush=True)


class ResultWriterOperator(Operator):
    """Validate and publish one JSON result without overwriting existing output."""

    def __init__(self, fragment, *args, output_folder, **kwargs):
        self.output_folder = output_folder
        super().__init__(fragment, *args, **kwargs)

    def setup(self, spec):
        spec.input("reviewed_result")

    def compute(self, op_input, op_output, context):
        result = op_input.receive("reviewed_result")
        validate_result(result)
        text = json.dumps(result, indent=2, allow_nan=False) + "\n"
        self.output_folder.mkdir(parents=True, exist_ok=True)
        destination = self.output_folder / "output.json"
        # Publish the complete file exclusively; a previous result cannot be replaced.
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.output_folder) as staged:
            staged.write(text)
            staged.flush()
            os.link(staged.name, destination)
        print(f"Output: {destination}", flush=True)
        print("OPERATOR_COMPLETED ResultWriterOperator", flush=True)


class App(Application):
    def compose(self):
        context = Application.init_app_context(self.argv)
        threshold = float(os.environ.get("MEDNIST_CONFIDENCE_THRESHOLD", THRESHOLD_DEFAULT))
        loader = LoaderOperator(self, CountCondition(self, 1), input_path=Path(context.input_path), name="loader")
        inference = InferenceOperator(self, app_context=context, name="inference")
        check = ConfidenceCheckOperator(self, threshold=threshold, name="confidence_check")
        writer = ResultWriterOperator(self, output_folder=Path(context.output_path), name="result_writer")
        self.add_flow(loader, inference, {("image", "image")})
        self.add_flow(inference, check, {("inference", "inference")})
        self.add_flow(check, writer, {("reviewed_result", "reviewed_result")})


if __name__ == "__main__":
    App().run()
