"""Prepare two paired, development-only input-label ablation arms."""

import argparse
from pathlib import Path

from json_watermark_pilot.ablation import ROOT, prepare_ablation


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT)
    args = parser.parse_args()
    for arm, count in prepare_ablation(args.data_dir).items():
        print("Prepared {} development prompt-schema pairs: {}".format(count, args.data_dir / arm))
