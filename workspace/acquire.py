"""Acquire pinned model files into a checkout-local cache; never execute them."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
            size += len(block)
    return {"bytes": size, "sha256": h.hexdigest()}


def candidate_dir(root, name, spec):
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise ValueError("invalid candidate name")
    if not re.fullmatch(r"[0-9a-f]{40}", spec["revision"]):
        raise ValueError("revision must be a full commit hash")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", spec["repo"]):
        raise ValueError("invalid upstream repository")
    names = spec["files"]
    if (not names or len(set(names)) != len(names)
            or spec["weights"] not in names
            or not re.fullmatch(r"[0-9a-f]{64}", spec["sha256"])):
        raise ValueError("invalid file manifest")
    for filename in names:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", filename) or filename in (".", "..", "receipt.json"):
            raise ValueError("invalid artifact filename")
    return root / "artifacts" / name / spec["revision"]


def check_files(directory, spec):
    result = {}
    for filename in spec["files"]:
        path = directory / filename
        result[filename] = digest(path)
        if result[filename]["bytes"] == 0:
            raise ValueError("empty artifact: " + filename)
        if filename == spec["weights"] and result[filename]["sha256"] != spec["sha256"]:
            raise ValueError("upstream weight checksum mismatch: " + filename)
    return result


def verify(root, name, spec):
    directory = candidate_dir(root, name, spec)
    receipt = json.loads((directory / "receipt.json").read_text(encoding="utf-8"))
    expected = {"repo": spec["repo"], "revision": spec["revision"],
                "files": check_files(directory, spec)}
    if receipt != expected:
        raise ValueError("receipt mismatch; cache not verified")
    return receipt


def fetch(root, name, spec, opener=urlopen):
    directory = candidate_dir(root, name, spec)
    directory.mkdir(parents=True, exist_ok=True)
    try:
        return verify(root, name, spec)
    except (OSError, ValueError):
        pass
    # A prior receipt may be incomplete or damaged. Stage a fresh full
    # snapshot; do not certify old ancillary files from a broken receipt.
    base = "https://huggingface.co/" + spec["repo"] + "/resolve/" + spec["revision"] + "/"
    with tempfile.TemporaryDirectory(prefix=".incoming-", dir=directory) as stage:
        stage = Path(stage)
        for filename in spec["files"]:
            print("fetch", filename, flush=True)
            with opener(base + filename, timeout=60) as response:
                with (stage / filename).open("wb") as out:
                    for block in iter(lambda: response.read(1024 * 1024), b""):
                        out.write(block)
        records = check_files(stage, spec)
        receipt = {"repo": spec["repo"], "revision": spec["revision"], "files": records}
        (stage / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        # Remove old completion marker before publishing new files.
        # If interrupted, verify fails and a new acquisition is required.
        (directory / "receipt.json").unlink(missing_ok=True)
        for filename in spec["files"]:
            (stage / filename).replace(directory / filename)
        (stage / "receipt.json").replace(directory / "receipt.json")
    return verify(root, name, spec)


def main():
    manifest = json.loads((ROOT / "models.json").read_text(encoding="utf-8"))
    if manifest["format"] != 1:
        raise ValueError("unsupported manifest format")
    candidates = manifest["candidates"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("list", "fetch", "verify"))
    parser.add_argument("candidate", nargs="?", choices=sorted(candidates))
    args = parser.parse_args()
    if args.operation == "list":
        for name, spec in candidates.items():
            try:
                verify(ROOT, name, spec)
                state = "verified"
            except (OSError, ValueError):
                state = "not verified"
            print(name, spec["revision"], state)
        return
    if not args.candidate:
        parser.error("fetch and verify require a candidate")
    try:
        operation = fetch if args.operation == "fetch" else verify
        result = operation(ROOT, args.candidate, candidates[args.candidate])
    except (OSError, ValueError) as exc:
        parser.exit(1, "artifact operation failed: " + str(exc) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
