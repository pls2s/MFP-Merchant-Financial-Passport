"""Run from repo root. Reuse the team's local raw snapshot when available."""
import os
from pathlib import Path
import cs443_fetch_sources as sources
import cs443_etl_staging_dq as etl
import cs443_build_dw_olap as warehouse


def main():
    os.chdir(Path(__file__).resolve().parents[1])
    paths = etl.load_config()['raw_paths']
    if not all(Path(path).is_file() for path in paths.values()):
        sources.main()
    etl.main()
    warehouse.main()


if __name__ == '__main__':
    main()
