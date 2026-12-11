import sys
import os
import json
import importlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.config.config import COMPANIES
from backend.utils.utils import DATA_DIR, load_cache, save_output


def _company_name(company: dict) -> str:
    return company.get("company", {}).get("name") or company.get("name") or company.get("id", "?")


def _save_company_meta(companies: list) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    meta = {
        c["company"]["name"]: c["company"].get("image", "")
        for c in companies
        if c.get("company", {}).get("name")
    }
    path = os.path.join(DATA_DIR, "companies.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"  Company meta saved → {path}")


def _load_scraper(scraper_key: str):
    """Return the scrape_company function for the given key."""
    if "." in scraper_key:
        # custom.<module>  →  backend.scrapers.custom.<module>
        module_path = f"backend.scrapers.custom.{scraper_key.split('.', 1)[1]}"
    else:
        # built-in platform  →  backend.scrapers.templates.<platform>
        module_path = f"backend.scrapers.templates.{scraper_key}"

    try:
        mod = importlib.import_module(module_path)
    except ModuleNotFoundError as e:
        raise SystemExit(f"[ERROR] Cannot find scraper module '{module_path}': {e}")

    if not hasattr(mod, "scrape_company"):
        raise SystemExit(
            f"[ERROR] '{module_path}' has no scrape_company() function."
        )
    return mod.scrape_company


def main() -> int:
    _save_company_meta(COMPANIES)
    combined: list = []
    failures = 0

    for company in COMPANIES:
        name = _company_name(company)
        scraper_key = company.get("scraper")
        if not scraper_key:
            print(f"[SKIP] '{name}' has no 'scraper' key — skipping")
            continue

        scrape_fn = _load_scraper(scraper_key)

        try:
            jobs = scrape_fn(company)
        except Exception as e:
            failures += 1
            jobs = list(load_cache(company["id"]).values())
            print(f"\n[ERROR] {name}: {e} — keeping {len(jobs)} cached job(s)")

        combined = [j for j in combined if j.get("company") != name]
        combined.extend(jobs)

        save_output(combined)
        print(f"  Frontend updated — {len(combined)} total jobs so far")

    print(f"\n{'=' * 60}")
    print(f"  Done: {len(combined)} jobs across {len(COMPANIES)} companies"
          f" ({failures} failed)")
    print(f"{'=' * 60}")
    return 1 if COMPANIES and failures == len(COMPANIES) else 0


if __name__ == "__main__":
    sys.exit(main())
