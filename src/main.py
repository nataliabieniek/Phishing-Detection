"""Glowny punkt wejscia aplikacji - uruchamia kolejne etapy pipeline'u.

Uzycie:
    python src/main.py                  # dataset + features + train (domyslnie --method svm-rf)
    python src/main.py --method nb-svm  # caly pipeline z metoda NB + SVM
    python src/main.py --source upgraded_emails.json train
                                        # trening na zaktualizowanych mailach
    python src/main.py dataset          # data/*.csv -> data/emails.json
    python src/main.py features         # data/emails.json -> results/features.csv
    python src/main.py train            # results/features.csv -> podzial train/test + trening
    python src/main.py all              # to samo co bez argumentu: dataset + features + train
    python src/main.py cross-source     # test zrodla danych: czy model uczy sie phishingu, a nie zbioru
    python src/main.py error-analysis   # lista maili zle sklasyfikowanych przez NB i SVM
    python src/main.py attack           # proba ataku: trening na oryginalach, test na zmienionych phishingach
    python src/main.py report-plots     # wykresy do sprawozdania (po train i attack)
    python src/main.py tune             # dobor hiperparametrow, GridSearchCV z 5-krotna walidacja

Demo na zywo jest osobnym skryptem: python src/demo.py --examples

Nowe etapy pipeline'u dodawaj tutaj jako funkcje i rejestruj w slowniku STAGES.
"""
import argparse
import sys

import build_dataset
import cross_source
import error_analysis
import attack
import report_plots
import tuning
import orchestrator
import train
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_ALIASES = {
    "emails": "emails.json",
    "emails.json": "emails.json",
    "upgraded": "upgraded_emails.json",
    "upgrated": "upgraded_emails.json",
    "upgraded_emails": "upgraded_emails.json",
    "upgrated_emails": "upgraded_emails.json",
    "upgraded_emails.json": "upgraded_emails.json",
}


def run_dataset(extra_args=None):
    saved = sys.argv
    sys.argv = [saved[0]] + (extra_args or [])
    try:
        build_dataset.main()
    finally:
        sys.argv = saved


def run_features(source="emails.json"):
    orchestrator.run_features(source=source)


def run_train(method="svm-rf", source="emails.json"):
    train.run_training(method, source=source)


def run_cross_source():
    cross_source.run_cross_source()


def run_error_analysis():
    error_analysis.run_error_analysis()


def run_attack():
    attack.run_attack()


def run_report_plots():
    report_plots.run_report_plots()


def run_tune():
    tuning.run_tuning()


STAGES = {
    "dataset": run_dataset,
    "features": run_features,
    "train": run_train,
    "cross-source": run_cross_source,
    "error-analysis": run_error_analysis,
    "attack": run_attack,
    "report-plots": run_report_plots,
    "tune": run_tune,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", nargs="?", default="all", choices=[*STAGES, "all"])
    ap.add_argument("--method", choices=train.METHODS, default="svm-rf",
                    help="metoda klasyfikacji: svm-rf (domyslna) lub nb-svm")
    ap.add_argument(
        "--source",
        choices=SOURCE_ALIASES,
        default="emails.json",
        help="plik wejściowy maili: emails.json (domyslny) lub upgraded_emails.json",
    )
    args = ap.parse_args()
    source = SOURCE_ALIASES[args.source]

    # "all" to glowny pipeline; testy dodatkowe uruchamiamy osobno
    extra = ("cross-source", "error-analysis", "attack", "report-plots", "tune")
    pipeline = [s for s in STAGES if s not in extra]
    for name in (pipeline if args.stage == "all" else [args.stage]):
        print(f"== {name} ==")
        if name == "train":
            STAGES[name](args.method, source)
        elif name == "features":
            STAGES[name](source)
        else:
            STAGES[name]()


if __name__ == "__main__":
    main()
