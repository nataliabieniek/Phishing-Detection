"""Wykresy do sprawozdania (rozmiar pod jedna kolumne IEEE, 300 dpi).

  10_feature_importance_rf.png   - 15 najwazniejszych cech wedlug Random Forest
  11_confusion_matrices.png      - macierze pomylek czterech modeli
  12_roc_curves.png              - krzywe ROC czterech modeli
  13_attack_f1.png               - F1 przed i po ataku na tle kryterium F1 > 0.92
  14_hyperparameter_tuning.png   - F1 (CV) z ustawieniami domyslnymi i najlepszymi
  15_cross_source.png            - recall w tescie zrodla danych

Wymaga wynikow z train.py (feature_importances.csv) i attack.py (predictions.csv,
attack_results.csv).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, roc_curve

from orchestrator import RESULTS_DIR

OUT_DIR = RESULTS_DIR / "plots"
MODELS = ["Naive Bayes (TF-IDF)", "SVM (TF-IDF)", "SVM (TF-IDF + cechy)", "RF (cechy)"]
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # stala kolejnosc: kolor = model
BEFORE, AFTER = "#257de0", "#f47230"
F1_GOAL = 0.92
COLUMN_WIDTH = 3.5  # cale, szerokosc kolumny IEEE

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "Liberation Serif", "DejaVu Serif"],
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#555555", "axes.grid": False,
})


def _save(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Zapisano {path}")
    return path


def plot_feature_importance(top=15):
    imp = pd.read_csv(RESULTS_DIR / "feature_importances.csv", index_col=0)["importance"].head(top)[::-1]
    fig, ax = plt.subplots(figsize=(COLUMN_WIDTH, 3.2))
    ax.barh([n.replace("_", " ") for n in imp.index], imp.values, color=COLORS[0], height=0.65)
    ax.xaxis.grid(True, color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("ważność cechy (Random Forest)")
    return _save(fig, "10_feature_importance_rf.png")


def plot_confusion_matrices(preds):
    fig, axes = plt.subplots(2, 2, figsize=(COLUMN_WIDTH, 3.4))
    for ax, name in zip(axes.flat, MODELS):
        p = preds[(preds["model"] == name) & (preds["scenario"] == "oryginalne")]
        cm = confusion_matrix(p["y_true"], p["pred"])
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=cm.max() * 1.15)
        for (i, j), v in np.ndenumerate(cm):
            ax.text(j, i, str(v), ha="center", va="center", fontsize=8,
                    color="white" if v > cm.max() * 0.6 else "#1a1a1a")
        ax.set_title(name, fontsize=7)
        ax.set_xticks([0, 1], ["zwykły", "phishing"])
        ax.set_yticks([0, 1], ["zwykły", "phishing"])
        for side in ax.spines.values():
            side.set_visible(False)
    fig.supxlabel("przewidziana klasa", fontsize=8)
    fig.supylabel("prawdziwa klasa", fontsize=8)
    fig.tight_layout()
    return _save(fig, "11_confusion_matrices.png")


def plot_roc(preds, zoom=0.1):
    fig, ax = plt.subplots(figsize=(COLUMN_WIDTH, 2.8))
    for name, color in zip(MODELS, COLORS):
        p = preds[(preds["model"] == name) & (preds["scenario"] == "oryginalne")]
        fpr, tpr, _ = roc_curve(p["y_true"], p["score"])
        ax.plot(fpr, tpr, color=color, linewidth=1.5, label=name)
    ax.set_xlim(0, zoom)
    ax.set_ylim(0.8, 1.0)
    ax.axvline(0.02, color="#888888", linewidth=0.8, linestyle="--")
    ax.text(0.021, 0.805, "FPR = 2%", fontsize=7, color="#555555")
    ax.set_xlabel(f"FPR, powiększony zakres do {zoom:g}")
    ax.set_ylabel("TPR, czyli recall")
    ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.6)
    ax.legend(loc="lower right", frameon=False)
    return _save(fig, "12_roc_curves.png")


def plot_attack():
    res = pd.read_csv(RESULTS_DIR / "attack_results.csv")
    f1 = res.pivot(index="model", columns="scenario", values="F1").loc[MODELS[::-1]]
    y = np.arange(len(f1))
    fig, ax = plt.subplots(figsize=(COLUMN_WIDTH, 2.4))
    ax.barh(y + 0.19, f1["oryginalne"], height=0.36, color=BEFORE, label="bez ataku")
    ax.barh(y - 0.19, f1["atak"], height=0.36, color=AFTER, label="po ataku")
    for yi, (a, b) in zip(y, f1[["oryginalne", "atak"]].values):
        ax.text(a + 0.003, yi + 0.19, f"{a:.3f}", va="center", fontsize=6.5)
        ax.text(b + 0.003, yi - 0.19, f"{b:.3f}", va="center", fontsize=6.5)
    ax.axvline(F1_GOAL, color="#555555", linewidth=0.8, linestyle="--")
    ax.text(F1_GOAL + 0.002, len(f1) - 0.45, "kryterium F1 > 0.92", fontsize=6.5, color="#555555")
    ax.set_yticks(y, f1.index)
    ax.set_xlim(0.8, 1.02)
    ax.set_xlabel("F1 na zbiorze testowym")
    ax.legend(loc="lower right", frameon=False)
    return _save(fig, "13_attack_f1.png")


def plot_tuning():
    res = pd.read_csv(RESULTS_DIR / "hyperparameters.csv")
    y = np.arange(len(res))
    fig, ax = plt.subplots(figsize=(COLUMN_WIDTH, 2.2))
    ax.barh(y + 0.19, res["cv_F1_default"], height=0.36, color=BEFORE, label="domyslne")
    ax.barh(y - 0.19, res["cv_F1_best"], height=0.36, color=AFTER, label="najlepsze",
            xerr=res["cv_F1_best_std"], error_kw={"elinewidth": 0.8, "capsize": 2})
    for yi, (a, b) in zip(y, res[["cv_F1_default", "cv_F1_best"]].values):
        ax.text(a + 0.003, yi + 0.19, f"{a:.3f}", va="center", fontsize=6.5)
    for yi, (b, s) in zip(y, res[["cv_F1_best", "cv_F1_best_std"]].values):
        ax.text(b + s + 0.004, yi - 0.19, f"{b:.3f}", va="center", fontsize=6.5)
    ax.set_yticks(y, res["model"])
    ax.invert_yaxis()
    ax.set_xlim(0.85, 1.03)
    ax.set_xlabel("F1 w 5-krotnej walidacji krzyzowej")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2, frameon=False)
    return _save(fig, "14_hyperparameter_tuning.png")


def plot_cross_source():
    res = pd.read_csv(RESULTS_DIR / "cross_source.csv")
    experiments = list(res["experiment"].unique())
    models = list(res["model"].unique())
    x = np.arange(len(experiments))
    fig, ax = plt.subplots(figsize=(COLUMN_WIDTH, 2.3))
    for k, (model, color) in enumerate(zip(models, COLORS)):
        vals = [res[(res["experiment"] == e) & (res["model"] == model)]["recall"].iloc[0] for e in experiments]
        ax.bar(x + (k - 0.5) * 0.36, vals, width=0.34, color=color, label=model)
        for xi, v in zip(x + (k - 0.5) * 0.36, vals):
            ax.text(xi, v + 0.002, f"{v:.3f}", ha="center", fontsize=6.5)
    ax.set_xticks(x, experiments)
    ax.set_ylim(0.9, 1.01)
    ax.set_ylabel("recall")
    ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=2, frameon=False)
    return _save(fig, "15_cross_source.png")


def run_report_plots():
    preds = pd.read_csv(RESULTS_DIR / "predictions.csv")
    return [plot_feature_importance(), plot_confusion_matrices(preds), plot_roc(preds), plot_attack(),
            plot_tuning(), plot_cross_source()]


if __name__ == "__main__":
    run_report_plots()
