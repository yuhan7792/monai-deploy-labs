"""Record successful returns from the official Operators without modifying them."""
import json
import os
from pathlib import Path
import sys

if observe_path := os.environ.get("LAB2_OPERATOR_EVENTS"):
    tool = 3
    monitoring = sys.monitoring
    monitoring.use_tool_id(tool, "MedNIST baseline observation")

    def record_return(code, offset, result):
        if code.co_name != "compute":
            return
        if not code.co_filename.endswith(("mednist_classifier_monaideploy.py", "dicom_text_sr_writer_operator.py")):
            return
        state = sys._getframe(1).f_locals
        operator = state["self"]
        event = {"operator_type": type(operator).__name__, "name": operator.name}
        if "image_tensor" in state and "outputs" in state:
            for label, key in (("input_tensor", "image_tensor"), ("output_tensor", "outputs")):
                tensor = state[key]
                event[label] = {"shape": list(tensor.shape), "dtype": str(tensor.dtype), "device": str(tensor.device)}
        with Path(observe_path).open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event) + "\n")

    monitoring.register_callback(tool, monitoring.events.PY_RETURN, record_return)
    monitoring.set_events(tool, monitoring.events.PY_RETURN)
