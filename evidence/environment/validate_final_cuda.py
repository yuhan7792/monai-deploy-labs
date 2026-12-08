"""Validate CUDA device placement and numerical results for the final environment."""
import sys

import torch

mode = sys.argv[1]
device = torch.device("cuda:0")
assert torch.cuda.is_available()
print(f"torch={torch.__version__} cuda={torch.version.cuda} gpu={torch.cuda.get_device_name(device)}", flush=True)


def assert_cuda(*tensors):
    assert all(tensor.device == device for tensor in tensors)


if mode == "add":
    left = torch.tensor([1.0, 2.0, 3.0], device=device)
    right = torch.tensor([4.0, 5.0, 6.0], device=device)
    result = left + right
    assert_cuda(left, right, result)
    torch.cuda.synchronize(device)
    assert result.tolist() == [5.0, 7.0, 9.0]
    print(f"Addition result: {result}")
else:
    backend = torch.backends.cuda.preferred_linalg_library("cusolver")
    print(f"Linear algebra backend preference: {backend}", flush=True)
    a = torch.tensor([[4, 2, 2], [2, 5, 3], [2, 3, 6]], device=device, dtype=torch.float64)
    print(f"A={a}")
    if mode == "solve":
        b = torch.tensor([6, 1, 14], device=device, dtype=torch.float64)
        expected = torch.tensor([1, -2, 3], device=device, dtype=torch.float64)
        result = torch.linalg.solve(a, b)
        reconstructed = a @ result
        assert_cuda(a, b, expected, result, reconstructed)
        torch.cuda.synchronize(device)
        torch.testing.assert_close(result, expected, rtol=1e-12, atol=1e-12)
        torch.testing.assert_close(reconstructed, b, rtol=1e-12, atol=1e-12)
        print(f"b={b}\nx={result}\nmax |A@x-b|={(reconstructed - b).abs().max().item():.3g}")
    elif mode == "cholesky":
        expected = torch.tensor([[2, 0, 0], [1, 2, 0], [1, 1, 2]], device=device, dtype=torch.float64)
        result = torch.linalg.cholesky(a)
        reconstructed = result @ result.mT
        assert_cuda(a, expected, result, reconstructed)
        torch.cuda.synchronize(device)
        torch.testing.assert_close(result, expected, rtol=1e-12, atol=1e-12)
        torch.testing.assert_close(reconstructed, a, rtol=1e-12, atol=1e-12)
        print(f"L={result}\nmax |L@L.T-A|={(reconstructed - a).abs().max().item():.3g}")
    else:
        raise SystemExit(f"Unknown mode: {mode}")
    with open("/proc/self/maps", encoding="utf-8") as mappings:
        libraries = sorted({line.split()[-1] for line in mappings if "/libcusolver.so.11" in line})
    assert libraries, "cuSOLVER shared library was not mapped"
    print("Mapped cuSOLVER library:", *libraries)
