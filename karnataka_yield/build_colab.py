"""Create a self-contained notebook that runs the benchmark in hosted Colab."""
import argparse
import base64
import gzip
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--panel", type=Path, default=HERE / "data/processed/model_panel.csv")
    cli.add_argument("--out", type=Path, default=HERE / "Karnataka_Yield_Benchmark.ipynb")
    cli.add_argument("--quick", action="store_true")
    cli.add_argument("--test-year", type=int, action="append")
    args = cli.parse_args()
    frame = pd.read_csv(args.panel)
    keys = ["district", "crop", "season", "category", "year", "stage", "yield_kg_ha"]
    columns = keys + [name for name in frame if name.startswith(("weather_", "soil_")) or
                      name in ("lag2_yield_kg_ha", "rolling3_yield_kg_ha", "rolling5_yield_kg_ha")]
    columns = [name for name in columns if name not in ("weather_start",)]
    payload = base64.b64encode(gzip.compress(frame[columns].to_csv(index=False).encode())).decode()
    source = (HERE / "modeling.py").read_text(encoding="utf-8")
    chunks = "\n".join(f"    {payload[i:i + 1000]!r}" for i in range(0, len(payload), 1000))
    source_lines = "\n".join(f"    {line!r}" for line in source.splitlines(keepends=True))
    bootstrap = (
        "from google import colab\n"
        "import base64, gzip\n"
        "from pathlib import Path\n"
        f"payload = (\n{chunks}\n)\n"
        "Path('model_panel.csv').write_bytes(gzip.decompress(base64.b64decode(payload)))\n"
        f"source = (\n{source_lines}\n)\n"
        "Path('modeling.py').write_text(source, encoding='utf-8')\n"
    )
    test_args = " ".join(f"--test-year {year}" for year in args.test_year or [])
    quick = "--quick" if args.quick else ""
    benchmark = (
        "import subprocess, sys, shutil\n"
        "from pathlib import Path\n"
        "import pandas as pd\n"
        f"subprocess.run([sys.executable, 'modeling.py', '--input', 'model_panel.csv', '--output', "
        f"'benchmark', *{f'{quick} {test_args}'.split()!r}], check=True)\n"
        "print(pd.read_csv('benchmark/stage_summary.csv').to_string(index=False))\n"
        "shutil.make_archive('karnataka_yield_benchmark', 'zip', 'benchmark')\n"
    )
    download = (
        "from google.colab import files\n"
        "files.download('karnataka_yield_benchmark.zip')\n"
    )
    def cell(code):
        return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                "source": code.splitlines(keepends=True)}
    note = (
        "# Karnataka district yield benchmark\n\n"
        "This notebook embeds a prepared district panel and the benchmark runner. Run the first two "
        "cells on a hosted Python runtime. Run the last cell to download the trained artifacts. "
        "Read the per-stage metadata and comparison tables before interpreting performance."
    )
    cells = [{"cell_type": "markdown", "metadata": {}, "source": note.splitlines(keepends=True)},
             cell(bootstrap), cell(benchmark), cell(download)]
    notebook = {"cells": cells, "metadata": {"kernelspec": {
        "display_name": "Python 3", "language": "python", "name": "python3",
    }}, "nbformat": 4, "nbformat_minor": 4}
    args.out.write_text(json.dumps(notebook), encoding="utf-8")
    print(f"Prepared {args.out.name} with {len(frame):,} stage rows")


if __name__ == "__main__":
    main()
