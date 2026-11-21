
import subprocess
from pathlib import Path

DATA_DIR = Path("data/raw/trialgpt2")
REPO_URL = "https://github.com/TrialGPT2/TrialGPT2.0.git"


def main():
    if DATA_DIR.exists():
        print(f"TrialGPT dataset already exists: {DATA_DIR}")
        return

    DATA_DIR.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        ["git", "clone", "--depth", "1", REPO_URL, str(DATA_DIR)],
        check=True,
    )

    for year in (2021, 2022):
        folder = DATA_DIR / "data" / f"trec_{year}"
        if not (folder / "benchmark_cases.jsonl").exists():
            raise FileNotFoundError(f"Missing dataset: {folder}")
        print(f"TREC {year}: ready")

if __name__ == "__main__":
    main()
