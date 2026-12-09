import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from big_data.spark_pipeline import main

if __name__ == "__main__":
    main()