"""Non-mutating CUDA probes with isolated torch, Holoscan and ctypes processes."""
import ctypes
from importlib.metadata import version
from pathlib import Path
import sys


def mapped_cuda_libraries():
    lines = Path("/proc/self/maps").read_text().splitlines()
    paths = sorted({line.split()[-1] for line in lines if "/" in line and any(
        term in line for term in ("/libcuda.", "/libcudart.", "/libdxcore.", "/libd3d12.", "/libgxf_cuda.")
    )})
    for path in paths:
        print(f"mapped: {path}")


def probe_torch():
    import torch
    print("PyTorch:", torch.__version__, "build CUDA:", torch.version.cuda)
    print("torch.cuda.is_available():", torch.cuda.is_available())
    print("torch.cuda.device_count():", torch.cuda.device_count())
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA tensor probe unavailable in this process")
    print("GPU name:", torch.cuda.get_device_name(0))
    value = torch.tensor([1.0, 2.0, 3.0], device="cuda:0") + torch.tensor([4.0, 5.0, 6.0], device="cuda:0")
    torch.cuda.synchronize()
    assert value.is_cuda and value.tolist() == [5, 7, 9]
    print("CUDA tensor:", value)
    mapped_cuda_libraries()


def probe_holoscan():
    import holoscan
    from holoscan.core import Application, Operator, _core
    from holoscan.conditions import CountCondition

    class ProbeOperator(Operator):
        def compute(self, op_input, op_output, context):
            print("Holoscan graph probe executed once.")
            mapped_cuda_libraries()

    class ProbeApp(Application):
        def compose(self):
            self.probe = ProbeOperator(self, CountCondition(self, 1), name="gpu_probe")
            self.add_operator(self.probe)

    print("Holoscan:", version("holoscan-cu12"), holoscan.__file__)
    print("Holoscan native core:", _core.__file__)
    ProbeApp().run()
    mapped_cuda_libraries()


def check_count(library, count_fn, version_fn, error_fn):
    library = ctypes.CDLL(library)
    count, cuda_version = ctypes.c_int(-1), ctypes.c_int(-1)
    get_version = getattr(library, version_fn)
    get_version.argtypes = [ctypes.POINTER(ctypes.c_int)]
    get_version.restype = ctypes.c_int
    get_count = getattr(library, count_fn)
    get_count.argtypes = [ctypes.POINTER(ctypes.c_int)]
    get_count.restype = ctypes.c_int
    if count_fn == "cuDeviceGetCount":
        init = library.cuInit
        init.argtypes = [ctypes.c_uint]
        init.restype = ctypes.c_int
        print("cuInit(0):", init(0))
    print(f"{version_fn} status={get_version(ctypes.byref(cuda_version))} version={cuda_version.value}")
    code = get_count(ctypes.byref(count))
    print(f"{count_fn} status={code} count={count.value}")
    if error_fn:
        message = getattr(library, error_fn)
        message.argtypes = [ctypes.c_int]
        message.restype = ctypes.c_char_p
        print("CUDA runtime status description:", message(code))
    mapped_cuda_libraries()


mode = sys.argv[1]
if mode == "torch":
    probe_torch()
elif mode == "holoscan":
    probe_holoscan()
elif mode == "driver":
    check_count("libcuda.so.1", "cuDeviceGetCount", "cuDriverGetVersion", None)
elif mode == "runtime":
    check_count("libcudart.so.12", "cudaGetDeviceCount", "cudaRuntimeGetVersion", "cudaGetErrorString")
else:
    raise SystemExit(f"Unknown probe: {mode}")
