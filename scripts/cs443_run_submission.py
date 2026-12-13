"""Regenerate a packaged CS443 submission from the bundled raw files."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    package = Path(__file__).resolve().parent
    code = package / "project"
    raw = package.parent / "02_Raw_Data" / "sources"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=package.parent / "Rebuilt")
    args = parser.parse_args()
    output = args.output.resolve()
    required = [
        "online_retail_ii/online_retail_II.xlsx",
        "eurostat/prc_hicp_midx.json",
        "eurostat/ei_bsco_m.json",
        "ons/j596.csv",
        "ons/j4mc.csv",
    ]
    missing = [name for name in required if not (raw / name).is_file()]
    if missing:
        parser.error("Missing packaged raw files: " + ", ".join(missing))
    if output.exists():
        parser.error(f"Output already exists. Supply a new --output directory: {output}")

    with TemporaryDirectory(prefix="cs443-") as temporary:
        project = Path(temporary) / "project"
        shutil.copytree(code, project)
        data = project / "data"
        data.mkdir()
        try:
            (data / "raw").symlink_to(raw, target_is_directory=True)
        except OSError:
            shutil.copytree(raw, data / "raw")
        for script in ("cs443_run.py", "cs443_dashboard.py"):
            subprocess.run([sys.executable, "-u", str(project / "scripts" / script)],
                           cwd=project, check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(data / "warehouse"), str(output))
    print(f"Rebuilt SQLite, CSV and dashboard: {output}")


if __name__ == "__main__":
    main()
