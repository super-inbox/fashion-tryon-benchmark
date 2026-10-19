"""Verify original copied inputs, including detection of unhydrated LFS pointers."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / "manifest.json").read_text())
errors = []
count = total = 0
for case in manifest["cases"]:
    for entry in case["files"]:
        path = root / entry["path"]
        if not path.is_file():
            errors.append(f"Missing: {entry['path']}")
            continue
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if path.stat().st_size != entry["bytes"] or digest.hexdigest() != entry["sha256"]:
            errors.append(f"Mismatch or LFS pointer: {entry['path']}")
        count += 1
        total += path.stat().st_size
if errors:
    raise SystemExit("\n".join(errors))
print(f"Verified {count} source files across {len(manifest['cases'])} cases ({total:,} bytes).")
