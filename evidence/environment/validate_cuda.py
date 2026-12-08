import sys
import torch

print("Python:", sys.executable, flush=True)
print("PyTorch:", torch.__version__, flush=True)
print("torch.version.cuda:", torch.version.cuda, flush=True)
available = torch.cuda.is_available()
print("torch.cuda.is_available():", available, flush=True)
assert torch.version.cuda == "12.8"
assert available, "目前工作階段的 PyTorch 無法存取 CUDA 裝置"
print("GPU:", torch.cuda.get_device_name(0), flush=True)
tensor = torch.tensor([2, 3], device="cuda")
result = tensor.sum().item()
print(f"CUDA Tensor {tensor.device}: [2, 3] 的總和 = {result}", flush=True)
assert result == 5
