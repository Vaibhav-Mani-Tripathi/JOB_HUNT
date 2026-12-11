"""Sanity checks for the generated data and static site before deploy."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
REQUIRED_FIELDS = ("job_id", "company", "title", "external_url")


def _load_json(path: Path):
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{path} starts with a UTF-8 BOM")
    return json.loads(raw.decode("utf-8"))


def main() -> int:
    errors: list[str] = []

    for rel in ("html/index.html", "assets/js/app.js", "assets/css/style.css"):
        if not (PUBLIC / rel).is_file():
            errors.append(f"missing public/{rel}")

    jobs_path = PUBLIC / "data" / "jobs.json"
    try:
        jobs = _load_json(jobs_path)
        if not isinstance(jobs, list):
            errors.append("jobs.json must be a list")
            jobs = []
    except Exception as e:
        errors.append(f"cannot read {jobs_path}: {e}")
        jobs = []

    for i, job in enumerate(jobs):
        missing = [f for f in REQUIRED_FIELDS if not job.get(f)]
        if missing:
            errors.append(f"jobs.json[{i}] missing {missing}")
        url = job.get("external_url", "")
        if url and not url.startswith("https://"):
            errors.append(f"jobs.json[{i}] has non-https external_url: {url}")
        img = job.get("company_image", "")
        if img and not img.startswith("http") and not (PUBLIC / img).is_file():
            errors.append(f"jobs.json[{i}] company_image not found: public/{img}")

    for path in sorted((ROOT / "data" / "cache").glob("*.json")):
        try:
            _load_json(path)
        except Exception as e:
            errors.append(f"cannot read {path}: {e}")

    if errors:
        print("\n".join(f"✗ {e}" for e in errors[:50]))
        print(f"{len(errors)} problem(s) found")
        return 1
    print(f"✓ {len(jobs)} jobs OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
