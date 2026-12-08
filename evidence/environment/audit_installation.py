"""Verify the pinned Holoscan wheel and audit installed package files."""
import argparse
import base64
import csv
import hashlib
import io
import re
from importlib.metadata import distributions
from pathlib import Path
from shutil import copyfile
from urllib.parse import urldefrag, urlsplit
from zipfile import ZipFile

ROOT = Path.cwd()
CACHE = ROOT / ".cache"
WHEELS = CACHE / "monai-wheels"


def verified_wheel():
    refs = (WHEELS / "resolved-requirements.txt").read_text().splitlines()
    ref = next(line.split(" @ ", 1)[1] for line in refs if line.startswith("holoscan-cu12 @ "))
    url, expected = urldefrag(ref)
    wheel = WHEELS / Path(urlsplit(url).path).name
    key = hashlib.sha224(url.encode()).hexdigest()
    original = CACHE.joinpath("pip", "http-v2", *key[:5], key + ".body")
    source = wheel if wheel.is_file() else original
    print(f"Locked URL: {url}\nWheel source: {source}\nSize: {source.stat().st_size} bytes")
    with source.open("rb") as contents:
        digest = hashlib.file_digest(contents, "sha256").hexdigest()
    print(f"SHA-256: {digest}\nExpected: {expected}", flush=True)
    if f"sha256={digest}" != expected:
        raise SystemExit("Wheel SHA-256 mismatch")
    with ZipFile(source) as archive:
        damaged = archive.testzip()
        if damaged is not None:
            raise SystemExit(f"ZIP CRC mismatch: {damaged}")
        print(f"ZIP CRC: PASS ({len(archive.infolist())} entries)")
    if source != wheel:
        copyfile(source, wheel)
        with wheel.open("rb") as contents:
            copied = hashlib.file_digest(contents, "sha256").hexdigest()
        if digest != copied:
            raise SystemExit("Copied wheel SHA-256 mismatch")
    print(f"Verified local wheel: {wheel}")
    return wheel


def audit_entry(path, expected_size, expected_hash, hash_file):
    issues = []
    try:
        size = path.stat().st_size
        if expected_size is not None and size != expected_size:
            issues.append(f"size={size}, expected_size={expected_size}")
        if expected_hash and hash_file:
            algorithm, expected = expected_hash.split("=", 1)
            with path.open("rb") as contents:
                digest = hashlib.file_digest(contents, algorithm).digest()
            actual = base64.urlsafe_b64encode(digest).decode().rstrip("=")
            if actual != expected:
                issues.append(f"{algorithm}={actual}, expected_{algorithm}={expected}")
    except FileNotFoundError:
        issues.append("missing")
    return issues


def audit_holoscan(wheel):
    with ZipFile(wheel) as archive:
        record = next(name for name in archive.namelist() if name.endswith(".dist-info/RECORD"))
        rows = list(csv.reader(io.StringIO(archive.read(record).decode())))
        dist_info = Path(record).parent
        metadata = {
            str(dist_info / leaf): archive.read(str(dist_info / leaf))
            for leaf in ("METADATA", "symlinks.txt")
        }
    site = ROOT / ".venv" / "lib" / "python3.12" / "site-packages"
    files = 0
    damaged = 0
    for name, digest, size in rows:
        if not digest:
            print(f"SKIP {name} (no wheel hash)")
            continue
        parts = Path(name).parts
        if parts[0].endswith(".data"):
            if parts[1] not in ("purelib", "platlib"):
                raise SystemExit(f"Unsupported wheel install location: {name}")
            relative = Path(*parts[2:])
        else:
            relative = Path(name)
        installed = site / relative
        if relative.name == "holoscan_cu12-3.10.0.pth" and not installed.exists():
            if (site / dist_info / "axle.done").is_file():
                print(f"FINALIZED {relative} consumed by wheel-axle; links checked below")
                continue
        issues = audit_entry(installed, int(size), digest, True)
        files += 1
        if issues and name in metadata and installed.is_file():
            payload = metadata[name]
            if installed.read_bytes() == payload:
                packaged_digest = base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).decode().rstrip("=")
                print(f"PASS {relative} exact archive bytes size={len(payload)} sha256={packaged_digest}; wheel RECORD lists {size} {digest}")
                continue
        if issues:
            damaged += 1
            print(f"FAIL {relative} {'; '.join(issues)}")
        else:
            print(f"PASS {relative} size={size} {digest}")
    manifest = metadata[str(dist_info / "symlinks.txt")]
    links = list(csv.reader(manifest.decode().splitlines()))
    for link, target, _ in links:
        parts = Path(link).parts
        relative = Path(*parts[2:]) if parts[0].endswith(".data") else Path(link)
        installed = site / relative
        if not installed.is_symlink() or installed.readlink().as_posix() != target or not installed.exists():
            print(f"FAIL symlink {relative} expected target {target}")
            damaged += 1
    print(f"Holoscan integrity: checked={files} symlinks={len(links)} damaged={damaged}")
    return bool(damaged)


def audit_other_packages():
    native_pattern = re.compile(r"\.so(?:\.|$)|\.(?:dll|dylib|pyd)$")
    packages = sorted(distributions(), key=lambda dist: dist.metadata["Name"].lower())
    totals = dict(packages=0, entries=0, sizes=0, native_hashes=0, unrecorded=0, issues=0)
    for dist in packages:
        name = dist.metadata["Name"]
        if name.lower().replace("_", "-") == "holoscan-cu12":
            continue
        totals["packages"] += 1
        files = list(dist.files or [])
        if not files:
            totals["unrecorded"] += 1
            print(f"NO RECORD {name}=={dist.version}")
        for file in files:
            native = bool(native_pattern.search(file.name))
            digest = f"{file.hash.mode}={file.hash.value}" if file.hash else None
            if file.size is None and not native:
                continue
            totals["entries"] += 1
            totals["sizes"] += file.size is not None
            totals["native_hashes"] += bool(native and digest)
            if native and not digest:
                print(f"NO HASH {name}=={dist.version} {file}")
            issues = audit_entry(dist.locate_file(file), file.size, digest, native)
            if issues:
                totals["issues"] += 1
                print(f"FAIL {name}=={dist.version} {file} {'; '.join(issues)}", flush=True)
    print("Other packages:", " ".join(f"{key}={value}" for key, value in totals.items()))
    return bool(totals["issues"] or totals["unrecorded"])


parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=["wheel", "holoscan", "others"])
parser.add_argument("--wheel", type=Path)
args = parser.parse_args()
if args.mode == "wheel":
    verified_wheel()
elif args.mode == "holoscan":
    if args.wheel is None:
        parser.error("--wheel is required for the Holoscan RECORD audit")
    raise SystemExit(audit_holoscan(args.wheel))
else:
    raise SystemExit(audit_other_packages())
