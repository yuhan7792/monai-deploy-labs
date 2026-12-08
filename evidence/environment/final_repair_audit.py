"""Verify repair wheels and compare the installed environment with its RECORD files."""
import argparse
import base64
import csv
import hashlib
import io
from importlib.metadata import distributions, distribution
from pathlib import Path
from shutil import copyfile
from urllib.parse import urldefrag, urlsplit
from zipfile import ZipFile

CACHE = Path(".cache")
WHEEL_DIR = CACHE / "monai-wheels"
TARGETS = {
    "highdicom": {"highdicom/_standard/module_attribute_map.json": 22_657_586},
    "nvidia-cusolver-cu12": {
        "nvidia/cusolver/lib/libcusolver.so.11": 243_303_872,
        "nvidia/cusolver/lib/libcusolverMg.so.11": 161_493_576,
    },
}


def verified_wheel(package):
    line = next(
        line for line in (WHEEL_DIR / "resolved-requirements.txt").read_text().splitlines()
        if line.startswith(f"{package} @ ")
    )
    url, expected = urldefrag(line.split(" @ ", 1)[1])
    destination = WHEEL_DIR / Path(urlsplit(url).path).name
    key = hashlib.sha224(url.encode()).hexdigest()
    cached = CACHE.joinpath("pip", "http-v2", *key[:5], key + ".body")
    source = destination if destination.is_file() else cached
    print(f"Locked requirement: {line}\nCache candidate: {source}", flush=True)
    if not source.is_file():
        return 3
    with source.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    print(f"Size: {source.stat().st_size}\nSHA-256: {digest}", flush=True)
    if expected != f"sha256={digest}":
        raise SystemExit("Wheel SHA-256 mismatch")
    with ZipFile(source) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise SystemExit(f"Wheel CRC mismatch: {bad}")
        print(f"ZIP CRC: PASS ({len(archive.infolist())} entries)", flush=True)
    if source != destination:
        copyfile(source, destination)
        with destination.open("rb") as file:
            assert hashlib.file_digest(file, "sha256").hexdigest() == digest
    print(f"Verified local wheel: {destination}")
    return 0


def wheel_targets(package, wheel):
    dist = distribution(package)
    failures = 0
    with ZipFile(wheel) as archive:
        member = next(name for name in archive.namelist() if name.endswith(".dist-info/RECORD"))
        rows = {name: (digest, size) for name, digest, size in csv.reader(io.StringIO(archive.read(member).decode()))}
        for path, expected_size in TARGETS[package].items():
            with archive.open(path) as file:
                expected_digest = hashlib.file_digest(file, "sha256").digest()
            expected_record = "sha256=" + base64.urlsafe_b64encode(expected_digest).decode().rstrip("=")
            assert rows[path] == (expected_record, str(expected_size))
            assert archive.getinfo(path).file_size == expected_size
            installed = dist.locate_file(path)
            size = installed.stat().st_size
            with installed.open("rb") as file:
                digest = hashlib.file_digest(file, "sha256").digest()
            ok = size == expected_size and digest == expected_digest
            print(f"{'PASS' if ok else 'FAIL'} {package}=={dist.version} {installed}\n"
                  f"installed size={size} SHA-256={digest.hex()}\n"
                  f"expected  size={expected_size} SHA-256={expected_digest.hex()}", flush=True)
            failures += not ok
    return int(bool(failures))


def full_audit():
    counts = dict(distributions=0, entries=0, size_checks=0, hash_checks=0, links=0, unchecked=0, issues=0)
    for dist in sorted(distributions(), key=lambda item: item.metadata["Name"].lower()):
        name = dist.metadata["Name"]
        counts["distributions"] += 1
        # Holoscan is checked separately against the verified source wheel and its links.
        if name.lower().replace("_", "-") == "holoscan-cu12":
            print(f"Separate wheel audit: {name}=={dist.version}")
            continue
        record = dist.files
        if not record:
            counts["issues"] += 1
            print(f"FAIL {name}=={dist.version} missing RECORD", flush=True)
            continue
        for entry in record:
            counts["entries"] += 1
            path = dist.locate_file(entry)
            if entry.size is None and entry.hash is None:
                counts["unchecked"] += 1
                if path.is_symlink():
                    counts["links"] += 1
                    if not path.exists():
                        counts["issues"] += 1
                        print(f"FAIL {name}=={dist.version} broken symlink {entry}", flush=True)
                continue
            issues = []
            try:
                size = path.stat().st_size
                if entry.size is not None:
                    counts["size_checks"] += 1
                    if size != entry.size:
                        issues.append(f"size={size} expected={entry.size}")
                if entry.hash is not None:
                    with path.open("rb") as file:
                        digest = hashlib.file_digest(file, entry.hash.mode).digest()
                    value = base64.urlsafe_b64encode(digest).decode().rstrip("=")
                    counts["hash_checks"] += 1
                    if value != entry.hash.value:
                        issues.append(f"{entry.hash.mode}={value} expected={entry.hash.value}")
            except FileNotFoundError:
                issues.append("missing")
            if issues:
                counts["issues"] += 1
                print(f"FAIL {name}=={dist.version} {entry} {'; '.join(issues)}", flush=True)
    print("Installed RECORD audit:", " ".join(f"{key}={value}" for key, value in counts.items()))
    return int(bool(counts["issues"]))


parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=["wheel", "targets", "all"])
parser.add_argument("package", nargs="?", choices=TARGETS)
parser.add_argument("--wheel", type=Path)
args = parser.parse_args()
if args.mode == "wheel":
    raise SystemExit(verified_wheel(args.package))
if args.mode == "targets":
    raise SystemExit(wheel_targets(args.package, args.wheel))
raise SystemExit(full_audit())
