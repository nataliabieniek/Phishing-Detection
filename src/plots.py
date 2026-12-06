"""Wykresy porownujace modele przed i po zmianie maili, z plikow model_comparison_*.csv."""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
DEFAULT_OUTPUT_DIR = RESULTS_DIR / "plots"

RATE_METRICS = ["precision", "recall", "F1", "FPR", "ROC_AUC"]
COUNT_METRICS = ["TN", "FP", "FN", "TP"]

REPORT_CANDIDATES = {
    "svm_rf": (
        "model_comparison_svm_rf.csv",
        "model_comparison_svm_rf_upgraded.csv",
        "model_comparison_svm_rf.upgraded.csv",
        "model_comparison_svm_rf_upgrated.csv",
        "model_comparison_svm_rf.upgrated.csv",
    ),
    "nb_svm": (
        "model_comparison_nb_svm.csv",
        "model_comparison_nb_svm_upgraded.csv",
        "model_comparison_nb_svm.upgraded.csv",
        "model_comparison_nb_svm_upgrated.csv",
        "model_comparison_nb_svm.upgrated.csv",
    ),
}

MODEL_NAMES = {
    "svm_features": "SVM (TF-IDF + cechy)",
    "rf_features": "RF (cechy)",
    "naive_bayes": "Naive Bayes (TF-IDF)",
    "svm_tfidf": "SVM (TF-IDF)",
}


def _read_report(key: str, upgraded: bool) -> tuple[pd.DataFrame, Path]:
    candidates = REPORT_CANDIDATES[key]
    filenames = candidates[1:] if upgraded else candidates[:1]
    for filename in filenames:
        path = RESULTS_DIR / filename
        if path.exists():
            return pd.read_csv(path), path
    expected = ", ".join(filenames)
    raise FileNotFoundError(f"Brak pliku wynikowego. Oczekiwano jednego z: {expected}")


def _get_model_row(report: pd.DataFrame, model_name: str, path: Path) -> pd.Series:
    if "model" not in report.columns:
        raise ValueError(f"Plik {path} nie zawiera kolumny 'model'.")
    rows = report.loc[report["model"] == model_name]
    if rows.empty:
        raise ValueError(f"Nie znaleziono modelu '{model_name}' w pliku {path}.")
    return rows.iloc[0]


def _plot_comparison(
    title: str,
    labels: list[str],
    rows: list[pd.Series],
    output_path: Path,
) -> None:
    missing = [
        metric
        for metric in RATE_METRICS + COUNT_METRICS
        if any(metric not in row.index for row in rows)
    ]
    if missing:
        raise ValueError(f"Brak metryk w pliku wynikowym: {', '.join(missing)}")

    fig, axes = plt.subplots(2, 1, figsize=(12, 8), constrained_layout=True)
    fig.suptitle(title, fontsize=14, fontweight="bold")
    colors = ["#3973ac", "#e07a36"]

    for axis, metrics, ylabel in (
        (axes[0], RATE_METRICS, "Wartość metryki"),
        (axes[1], COUNT_METRICS, "Liczba wiadomości"),
    ):
        positions = np.arange(len(metrics))
        width = 0.36
        for index, (label, row) in enumerate(zip(labels, rows)):
            values = [float(row[metric]) for metric in metrics]
            bars = axis.bar(
                positions + (index - (len(rows) - 1) / 2) * width,
                values,
                width,
                label=label,
                color=colors[index % len(colors)],
            )
            axis.bar_label(bars, fmt="%.3f" if metrics == RATE_METRICS else "%.0f", padding=2, fontsize=8)
        axis.set_ylabel(ylabel)
        axis.set_xticks(positions, metrics)
        axis.grid(axis="y", alpha=0.25)
        axis.legend(loc="best")

    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def generate_plots(output_dir: Path = DEFAULT_OUTPUT_DIR) -> list[Path]:
    reports = {}
    source_paths = {}
    for stage, upgraded in (("before", False), ("upgraded", True)):
        for key in ("svm_rf", "nb_svm"):
            reports[(stage, key)], source_paths[(stage, key)] = _read_report(key, upgraded)

    model_rows = {}
    for stage in ("before", "upgraded"):
        for model_key, report_key in (
            ("svm_features", "svm_rf"),
            ("rf_features", "svm_rf"),
            ("naive_bayes", "nb_svm"),
            ("svm_tfidf", "nb_svm"),
        ):
            model_rows[(stage, model_key)] = _get_model_row(
                reports[(stage, report_key)],
                MODEL_NAMES[model_key],
                source_paths[(stage, report_key)],
            )

    output_dir.mkdir(parents=True, exist_ok=True)
    comparisons = [
        (
            "1. Przed ulepszeniem: SVM (TF-IDF + cechy) vs Naive Bayes (TF-IDF)",
            ["SVM (TF-IDF + cechy)", "Naive Bayes (TF-IDF)"],
            [model_rows[("before", "svm_features")], model_rows[("before", "naive_bayes")]],
            "01_before_svm_features_vs_naive_bayes.png",
        ),
        (
            "2. Przed ulepszeniem: RF (cechy) vs SVM (TF-IDF)",
            ["RF (cechy)", "SVM (TF-IDF)"],
            [model_rows[("before", "rf_features")], model_rows[("before", "svm_tfidf")]],
            "02_before_rf_vs_svm_tfidf.png",
        ),
        (
            "3. Po ulepszeniu: SVM (TF-IDF + cechy) vs Naive Bayes (TF-IDF)",
            ["SVM (TF-IDF + cechy)", "Naive Bayes (TF-IDF)"],
            [model_rows[("upgraded", "svm_features")], model_rows[("upgraded", "naive_bayes")]],
            "03_upgraded_svm_features_vs_naive_bayes.png",
        ),
        (
            "4. Po ulepszeniu: RF (cechy) vs SVM (TF-IDF)",
            ["RF (cechy)", "SVM (TF-IDF)"],
            [model_rows[("upgraded", "rf_features")], model_rows[("upgraded", "svm_tfidf")]],
            "04_upgraded_rf_vs_svm_tfidf.png",
        ),
        (
            "5. Przed i po ulepszeniu: SVM (TF-IDF + cechy)",
            ["Przed ulepszeniem", "Po ulepszeniu"],
            [model_rows[("before", "svm_features")], model_rows[("upgraded", "svm_features")]],
            "05_before_vs_upgraded_svm_features.png",
        ),
        (
            "6. Przed i po ulepszeniu: RF (cechy)",
            ["Przed ulepszeniem", "Po ulepszeniu"],
            [model_rows[("before", "rf_features")], model_rows[("upgraded", "rf_features")]],
            "06_before_vs_upgraded_rf.png",
        ),
        (
            "7. Przed i po ulepszeniu: Naive Bayes (TF-IDF)",
            ["Przed ulepszeniem", "Po ulepszeniu"],
            [model_rows[("before", "naive_bayes")], model_rows[("upgraded", "naive_bayes")]],
            "07_before_vs_upgraded_naive_bayes.png",
        ),
        (
            "8. Przed i po ulepszeniu: SVM (TF-IDF)",
            ["Przed ulepszeniem", "Po ulepszeniu"],
            [model_rows[("before", "svm_tfidf")], model_rows[("upgraded", "svm_tfidf")]],
            "08_before_vs_upgraded_svm_tfidf.png",
        ),
    ]

    created = []
    for title, labels, rows, filename in comparisons:
        output_path = output_dir / filename
        _plot_comparison(title, labels, rows, output_path)
        created.append(output_path)
        print(f"Zapisano wykres: {output_path}")
    return created


def plot_tfidf_top_terms(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    source: str = "emails.json",
    top_n: int = 15,
    seed: int = 42,
) -> Path:
    """Najwazniejsze slowa TF-IDF wg wag SVM (phishing vs zwykle maile)."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.svm import LinearSVC

    from train import _prepare

    data = _prepare(0.2, seed, source)
    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    T_train = vec.fit_transform(data["text_train"])
    svm = LinearSVC(class_weight="balanced", random_state=seed).fit(T_train, data["y_train"])

    terms = np.array(vec.get_feature_names_out())
    order = np.argsort(svm.coef_[0])
    groups = (
        ("Zwykłe maile (good)", order[:top_n], "#3973ac"),
        ("Phishing (bad)", order[::-1][:top_n], "#e07a36"),
    )

    fig, axes = plt.subplots(1, 2, figsize=(13, 6), constrained_layout=True)
    fig.suptitle("Najważniejsze wyrazy TF-IDF wg wag SVM", fontsize=14, fontweight="bold")
    for axis, (title, idx, color) in zip(axes, groups):
        weights = np.abs(svm.coef_[0][idx])
        axis.barh(terms[idx][::-1], weights[::-1], color=color)
        axis.set_title(title)
        axis.set_xlabel("Waga w modelu SVM (wartość bezwzględna)")
        axis.grid(axis="x", alpha=0.25)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "09_tfidf_top_terms_svm.png"
    fig.savefig(output_path, dpi=160)
    plt.close(fig)
    print(f"Zapisano wykres: {output_path}")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="katalog docelowy dla wykresow PNG",
    )
    args = parser.parse_args()
    generate_plots(args.output_dir)
    plot_tfidf_top_terms(args.output_dir)


if __name__ == "__main__":
    main()
