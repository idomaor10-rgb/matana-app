"""Download the protocols listed in tests/fixtures/protocols/manifest.csv.

Usage (from the repo root):
    python -m pipeline.spike.download

Files already present are skipped. If the site answers with a bot challenge,
the script stops and tells you which files to download by hand in a browser
(save them under tests/fixtures/protocols/ with the name in the `file` column).
"""

from __future__ import annotations

import shutil
import sys

from pipeline.common.fetch import BlockedByBotProtection, DisallowedByRobots, PoliteFetcher
from pipeline.spike.manifest import MANIFEST, PROTOCOLS_DIR, REPO_ROOT, read_manifest

CACHE_DIR = REPO_ROOT / "data" / "cache"


def main() -> int:
    rows = read_manifest()
    if not rows:
        print(f"No rows in {MANIFEST}. Add one row per protocol first.")
        return 1

    fetcher = PoliteFetcher(CACHE_DIR)
    missing = []
    for row in rows:
        if row.path.exists():
            print(f"[have]    {row.file}")
            continue
        try:
            cached = fetcher.fetch(row.source_url)
        except BlockedByBotProtection as e:
            print(f"[blocked] {row.file}: {e}")
            missing.append(row)
            continue
        except DisallowedByRobots:
            print(f"[robots]  {row.file}: robots.txt disallows {row.source_url}; skipping")
            missing.append(row)
            continue
        shutil.copyfile(cached.path, row.path)
        print(f"[fetched] {row.file} ({'unchanged' if cached.from_cache else 'new'}, sha256 {cached.sha256[:12]})")

    if missing:
        print(f"\n{len(missing)} file(s) still missing. Download them in a browser and save them as:")
        for row in missing:
            print(f"  {PROTOCOLS_DIR.relative_to(REPO_ROOT) / row.file}  <-  {row.source_url}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
