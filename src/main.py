"""Glowny punkt wejscia aplikacji - uruchamia kolejne etapy pipeline'u.

Uzycie:
    python src/main.py                  # dataset + features + train (domyslnie --method svm-rf)
    python src/main.py --method nb-svm  # caly pipeline z metoda NB + SVM
    python src/main.py dataset          # data/*.csv -> data/emails.json
    python src/main.py features         # data/emails.json -> results/features.csv
    python src/main.py train            # results/features.csv -> podzial train/test + trening
    python src/main.py all              # to samo co bez argumentu: dataset + features + train

Demo na zywo jest osobnym skryptem: python src/demo.py --examples

Nowe etapy pipeline'u dodawaj tutaj jako funkcje i rejestruj w slowniku STAGES.
"""
import argparse
import sys

import build_dataset
import orchestrator
import train


def run_dataset(extra_args=None):
    saved = sys.argv
    sys.argv = [saved[0]] + (extra_args or [])
    try:
        build_dataset.main()
    finally:
        sys.argv = saved


def run_features():
    orchestrator.run_features()


def run_train(method="svm-rf"):
    train.run_training(method)


STAGES = {
    "dataset": run_dataset,
    "features": run_features,
    "train": run_train,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", nargs="?", default="all", choices=[*STAGES, "all"])
    ap.add_argument("--method", choices=train.METHODS, default="svm-rf",
                    help="metoda klasyfikacji: svm-rf (domyslna) lub nb-svm")
    args = ap.parse_args()

    for name in (STAGES if args.stage == "all" else [args.stage]):
        print(f"== {name} ==")
        if name == "train":
            STAGES[name](args.method)
        else:
            STAGES[name]()


if __name__ == "__main__":
    main()
