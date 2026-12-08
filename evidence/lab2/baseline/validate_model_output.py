"""Run independent inference through the real SDK loader, model and transform."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace

import torch
from pydicom import dcmread

project = Path(__file__).resolve().parents[3]
example = project / "upstream/monai-deploy-app-sdk/examples/apps/mednist_classifier_monaideploy"
sys.path.insert(0, str(example))
from mednist_classifier_monaideploy import (  # noqa: E402
    LoadPILOperator, MEDNIST_CLASSES, MedNISTClassifierOperator,
)
from monai.deploy.core import AppContext, Application  # noqa: E402

input_path = Path(os.environ["HOLOSCAN_INPUT_PATH"])
model = Path(os.environ["HOLOSCAN_MODEL_PATH"])
output = Path(os.environ["HOLOSCAN_OUTPUT_PATH"])
baseline = Path(__file__).resolve().parent
official = json.loads((output / "output.json").read_text())
fragment = Application()
context = AppContext({"input": str(input_path), "model": str(model), "output": str(output)})

loaded_images = []


def emit(image, port):
    assert port == "image"
    loaded_images.append(image)


loader = LoadPILOperator(fragment, input_folder=input_path, name="diagnostic_loader")
loader.compute(None, SimpleNamespace(emit=emit), None)
image, = loaded_images
array = image.asnumpy()
classifier = MedNISTClassifierOperator(fragment, app_context=context, model_path=model, name="diagnostic_classifier")
assert context.models and classifier.model.model_type == "torch_script"
predictor = classifier.model.predictor
assert not predictor.training
head = predictor.class_layers.out
layer_graph = str(head.graph)
assert head.original_name == "Linear"
assert "torch.nn.functional.linear" in head.code or "aten::linear" in layer_graph
assert "softmax" not in str(predictor.graph).lower()
assert "softmax" not in str(predictor.class_layers.graph).lower()
print("Verified serialized classifier head is a final linear layer:", layer_graph)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
transformed = classifier.transform(array)
tensor = transformed[None].float().to(device)
parameter = next(predictor.parameters())
assert device.type == parameter.device.type == tensor.device.type
assert tensor.shape == (1, 1, 64, 64) and tensor.dtype == torch.float32
if tensor.is_cuda:
    torch.cuda.synchronize(tensor.device)
start = perf_counter()
with torch.no_grad():
    raw = classifier.model(tensor)
if tensor.is_cuda:
    torch.cuda.synchronize(tensor.device)
forward_ms = (perf_counter() - start) * 1000

assert raw.shape == (1, len(MEDNIST_CLASSES)) and raw.device == tensor.device
assert torch.isfinite(raw).all()
scores = torch.softmax(raw.to(torch.float64), dim=1)
assert torch.isfinite(scores).all() and (scores >= 0).all() and (scores <= 1).all()
torch.testing.assert_close(scores.sum(dim=1), torch.ones(1, dtype=scores.dtype, device=scores.device), rtol=0, atol=1e-12)
index = int(torch.argmax(raw[0]).item())
assert index == int(scores[0].argmax().item())
prediction = MEDNIST_CLASSES[index]
assert isinstance(official, str) and prediction == official

events = [json.loads(line) for line in (baseline / "operator_events.jsonl").read_text().splitlines()]
types = ("LoadPILOperator", "MedNISTClassifierOperator", "DICOMTextSRWriterOperator")
counts = {name: sum(event["operator_type"] == name for event in events) for name in types}
assert all(count == 1 for count in counts.values()), counts
classifier_event, = [event for event in events if event["operator_type"] == "MedNISTClassifierOperator"]
assert classifier_event["input_tensor"]["device"] == str(tensor.device)
assert classifier_event["output_tensor"]["shape"] == list(raw.shape)
dicom_path, = list(output.glob("*.dcm"))
dicom = dcmread(dicom_path)
assert dicom.Modality == "SR"

output_data = {
    "official_json": official, "official_operator_counts": counts,
    "official_classifier_event": classifier_event,
    "decoded_image": {"shape": list(array.shape), "dtype": str(array.dtype)},
    "post_transform": {"shape": list(transformed.shape), "dtype": str(transformed.dtype)},
    "model_input": {"shape": list(tensor.shape), "dtype": str(tensor.dtype), "device": str(tensor.device),
                    "min": float(tensor.min()), "max": float(tensor.max())},
    "model_output": {"type": "logits (verified final Linear head with no softmax)", "shape": list(raw.shape),
                     "dtype": str(raw.dtype), "device": str(raw.device)},
    "model_loading": {"format": "TorchScript via SDK ModelFactory", "in_eval_mode": not predictor.training,
                      "gradient_context": "torch.no_grad"},
    "classes": [
        {"index": i, "label": label, "logit": logit, "probability": probability}
        for i, (label, logit, probability) in enumerate(
            zip(MEDNIST_CLASSES, raw[0].tolist(), scores[0].tolist(), strict=True))
    ],
    "prediction_index": index, "prediction_label": prediction, "confidence": scores[0, index].item(),
    "probability_sum": scores.sum().item(), "finite_scores": True, "baseline_agreement": True,
    "diagnostic_single_forward_ms": forward_ms,
    "diagnostic_timing_method": "One forward, no warm-up; excludes model loading and preprocessing; CUDA synchronized before and after.",
    "dicom_sr": {"filename": dicom_path.name, "modality": dicom.Modality},
}
with (baseline / "model_output_validation.json").open("x", encoding="utf-8") as destination:
    json.dump(output_data, destination, indent=2, allow_nan=False)
    destination.write("\n")
print(json.dumps(output_data, indent=2, allow_nan=False))
for path in sorted(output.iterdir()):
    with path.open("rb") as contents:
        print(path.name, path.stat().st_size, file_digest(contents, "sha256").hexdigest())
