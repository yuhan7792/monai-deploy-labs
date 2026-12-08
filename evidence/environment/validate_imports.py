import importlib
import sys
from importlib.metadata import version
from pathlib import Path

print("Python executable:", sys.executable, flush=True)
print("Python prefix:", sys.prefix, flush=True)
assert Path(sys.prefix).resolve() == Path(".venv").resolve()

expected = {
    "monai-deploy-app-sdk": "3.5.0",
    "holoscan-cu12": "3.10.0",
    "holoscan-cli": "3.10.0",
    "monai": "1.5.1",
    "torch": "2.8.0+cu128",
    "setuptools": "81.0.0",
}
for distribution, wanted in expected.items():
    actual = version(distribution)
    print(f"{distribution}=={actual}", flush=True)
    assert actual == wanted

for module in (
    "pkg_resources", "holoscan", "holoscan_cli", "monai", "torch",
    "matplotlib", "PIL", "skimage", "pydicom", "highdicom", "SimpleITK",
):
    imported = importlib.import_module(module)
    print(f"import {module} 通過 ({imported.__file__})", flush=True)

from monai.deploy.core import Application
from monai.deploy.operators.dicom_text_sr_writer_operator import DICOMTextSRWriterOperator

print("MONAI Deploy Application 與 DICOMTextSRWriterOperator 匯入通過", flush=True)
