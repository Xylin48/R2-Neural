"""Split a verified model snapshot into ordinary Git files, or restore it."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from acquire import ROOT, candidate_dir, check_files, verify

CHUNK_BYTES = 8 * 1024 * 1024


def mirror_dir(root, name, spec):
    candidate_dir(root, name, spec)
    return root / "mirror" / name / spec["revision"]


def pack(root, name, spec, chunk_bytes=CHUNK_BYTES):
    if not 1 <= chunk_bytes <= CHUNK_BYTES:
        raise ValueError("invalid chunk size")
    receipt = verify(root, name, spec)
    source = candidate_dir(root, name, spec)
    destination = mirror_dir(root, name, spec)
    if destination.exists():
        raise ValueError("mirror already exists; verify it or move it aside")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        manifest = {"format": 1, "candidate": name, "repo": spec["repo"],
                    "revision": spec["revision"], "chunk_bytes": chunk_bytes,
                    "files": []}
        for i, filename in enumerate(spec["files"]):
            parts = []
            total = hashlib.sha256()
            size = 0
            with (source / filename).open("rb") as f:
                while block := f.read(chunk_bytes):
                    part = f"f{i:03d}-p{len(parts):06d}.part"
                    (stage / part).write_bytes(block)
                    parts.append({"name": part, "bytes": len(block),
                                  "sha256": hashlib.sha256(block).hexdigest()})
                    size += len(block)
                    total.update(block)
            entry = {"name": filename, "bytes": size, "sha256": total.hexdigest()}
            if {"bytes": size, "sha256": entry["sha256"]} != receipt["files"][filename]:
                raise ValueError("source changed during packing: " + filename)
            entry["parts"] = parts
            manifest["files"].append(entry)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                             encoding="utf-8")
        inspect_snapshot(stage, name, spec)
        stage.rename(destination)
    return manifest


def inspect_snapshot(directory, name, spec, output=None):
    m = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (m["format"] != 1 or m["candidate"] != name or m["repo"] != spec["repo"]
            or m["revision"] != spec["revision"]):
        raise ValueError("mirror identity mismatch")
    limit = m["chunk_bytes"]
    if type(limit) is not int or not 1 <= limit <= CHUNK_BYTES:
        raise ValueError("invalid mirror chunk size")
    if [entry["name"] for entry in m["files"]] != spec["files"]:
        raise ValueError("mirror file list mismatch")
    expected = {"manifest.json"}
    for i, entry in enumerate(m["files"]):
        filename = entry["name"]
        total = hashlib.sha256()
        size = 0
        parts = entry["parts"]
        if not parts:
            raise ValueError("empty part list")
        out = (output / filename).open("xb") if output is not None else None
        try:
            for j, part in enumerate(parts):
                part_name = f"f{i:03d}-p{j:06d}.part"
                n = part["bytes"]
                if (part["name"] != part_name or type(n) is not int
                        or not 1 <= n <= limit or (j < len(parts)-1 and n != limit)):
                    raise ValueError("invalid part sequence")
                expected.add(part_name)
                with (directory / part_name).open("rb") as f:
                    block = f.read(limit + 1)
                if len(block) != n or hashlib.sha256(block).hexdigest() != part["sha256"]:
                    raise ValueError("part checksum mismatch: " + part_name)
                size += n
                total.update(block)
                if out is not None:
                    out.write(block)
        finally:
            if out is not None:
                out.close()
        if size != entry["bytes"] or total.hexdigest() != entry["sha256"]:
            raise ValueError("file checksum mismatch: " + filename)
        if filename == spec["weights"] and total.hexdigest() != spec["sha256"]:
            raise ValueError("pinned upstream weight checksum mismatch")
    if {p.name for p in directory.iterdir()} != expected:
        raise ValueError("unexpected files in mirror")
    return m


def restore(root, name, spec):
    source = mirror_dir(root, name, spec)
    destination = candidate_dir(root, name, spec)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        existing = verify(root, name, spec)
        m = inspect_snapshot(source, name, spec)
        if existing["files"] != {e["name"]: {"bytes": e["bytes"], "sha256": e["sha256"]}
                                  for e in m["files"]}:
            raise ValueError("existing cache differs from mirror")
        return existing
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        inspect_snapshot(source, name, spec, output=stage)
        receipt = {"repo": spec["repo"], "revision": spec["revision"],
                   "files": check_files(stage, spec)}
        (stage / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                            encoding="utf-8")
        stage.rename(destination)
    return verify(root, name, spec)


def main():
    candidates = json.loads((ROOT / "models.json").read_text(encoding="utf-8"))["candidates"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("pack", "verify", "restore"))
    parser.add_argument("candidate", choices=sorted(candidates))
    args = parser.parse_args()
    spec = candidates[args.candidate]
    try:
        if args.operation == "pack":
            result = pack(ROOT, args.candidate, spec)
        elif args.operation == "verify":
            result = inspect_snapshot(mirror_dir(ROOT, args.candidate, spec), args.candidate, spec)
        else:
            result = restore(ROOT, args.candidate, spec)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, "mirror operation failed: " + str(exc) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
