import json
import hashlib
from pathlib import Path

import pydicom

PROJECT = Path.home() / "projects/monai-deploy-labs"

EVIDENCE = PROJECT / "evidence/lab3/mednist_map"

LOCAL = PROJECT / "evidence/lab2/baseline/output"

MAP = EVIDENCE / "runner_output_retry"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def single_dicom(directory):
    files = sorted(directory.glob("*.dcm"))
    assert len(files) == 1, f"Expected one DICOM: {directory}"
    return files[0]


def extract_text(dataset):
    """遞迴擷取 DICOM SR 中的文字內容。"""
    results = []

    if hasattr(dataset, "TextValue"):
        results.append(str(dataset.TextValue))

    for item in getattr(dataset, "ContentSequence", []):
        results.extend(extract_text(item))

    return results


# JSON 分類結果比較
local_json = LOCAL / "output.json"
map_json = MAP / "output.json"

local_prediction = json.loads(local_json.read_text())
map_prediction = json.loads(map_json.read_text())

print("========== JSON COMPARISON ==========")

print("Local Prediction:", local_prediction)
print("MAP Prediction:", map_prediction)

print("Local SHA256:", sha256(local_json))
print("MAP SHA256:", sha256(map_json))

prediction_match = local_prediction == map_prediction
json_hash_match = sha256(local_json) == sha256(map_json)

print("Prediction Match:", prediction_match)
print("JSON SHA256 Match:", json_hash_match)


# DICOM SR 比較
local_dcm = single_dicom(LOCAL)
map_dcm = single_dicom(MAP)

local_ds = pydicom.dcmread(local_dcm)
map_ds = pydicom.dcmread(map_dcm)

local_text = extract_text(local_ds)
map_text = extract_text(map_ds)

local_modality = str(local_ds.Modality)
map_modality = str(map_ds.Modality)

local_sop = str(local_ds.SOPClassUID)
map_sop = str(map_ds.SOPClassUID)

text_match = bool(local_text) and local_text == map_text
modality_match = local_modality == map_modality == "SR"
sop_match = local_sop == map_sop

uid_match = (
    str(local_ds.SOPInstanceUID)
    == str(map_ds.SOPInstanceUID)
)

print("\n========== DICOM SR COMPARISON ==========")

print("Local File:", local_dcm.name)
print("MAP File:", map_dcm.name)

print("Local File Size:", local_dcm.stat().st_size)
print("MAP File Size:", map_dcm.stat().st_size)

print("Local SHA256:", sha256(local_dcm))
print("MAP SHA256:", sha256(map_dcm))

print("Local Modality:", local_modality)
print("MAP Modality:", map_modality)

print("Local SOP Class UID:", local_sop)
print("MAP SOP Class UID:", map_sop)

print("Local SR Text:", local_text)
print("MAP SR Text:", map_text)

print("SR Text Match:", text_match)
print("Modality Match:", modality_match)
print("SOP Class Match:", sop_match)
print("SOP Instance UID Match:", uid_match)


# 整體執行時間比較
local_time = 8.144

result_file = EVIDENCE / "runner_retry_result.txt"

map_time = float(
    next(
        line.split(":")[1].strip().split()[0]
        for line in result_file.read_text().splitlines()
        if line.startswith("Elapsed Time:")
    )
)

time_difference = map_time - local_time
time_increase = time_difference / local_time * 100

print("\n========== EXECUTION TIME ==========")

print("Local Time:", local_time, "seconds")
print("MAP Time:", map_time, "seconds")
print("Difference:", round(time_difference, 3), "seconds")
print("Increase:", round(time_increase, 2), "%")


# 整體驗證
passed = all([
    prediction_match,
    json_hash_match,
    text_match,
    modality_match,
    sop_match,
])

results = {
    "local_prediction": local_prediction,
    "map_prediction": map_prediction,
    "prediction_match": prediction_match,
    "json_sha256_match": json_hash_match,
    "local_json_sha256": sha256(local_json),
    "map_json_sha256": sha256(map_json),
    "local_dicom_sha256": sha256(local_dcm),
    "map_dicom_sha256": sha256(map_dcm),
    "local_sr_text": local_text,
    "map_sr_text": map_text,
    "sr_text_match": text_match,
    "modality_match": modality_match,
    "sop_class_match": sop_match,
    "sop_instance_uid_match": uid_match,
    "local_time_seconds": local_time,
    "map_time_seconds": map_time,
    "time_difference_seconds": round(time_difference, 3),
    "time_increase_percent": round(time_increase, 2),
    "comparison_passed": passed,
}

output = EVIDENCE / "local_map_comparison.json"

output.write_text(
    json.dumps(results, indent=4, ensure_ascii=False),
    encoding="utf-8"
)

print("\n========== FINAL RESULT ==========")

print("Comparison:", "PASS" if passed else "FAIL")
print("Saved:", output)

raise SystemExit(0 if passed else 1)

