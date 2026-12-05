"""Wykresy do sprawozdania (rozmiar pod jedna kolumne IEEE, 300 dpi).

  report_feature_importance.png  - 15 najwazniejszych cech wedlug Random Forest
  report_confusion_matrices.png  - macierze pomylek czterech modeli
  report_roc.png                 - krzywe ROC czterech modeli
  report_attack.png              - F1 przed i po ataku na tle kryterium F1 > 0.92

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
    return _save(fig, "report_feature_importance.png")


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
    return _save(fig, "report_confusion_matrices.png")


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
    return _save(fig, "report_roc.png")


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
    return _save(fig, "report_attack.png")


def run_report_plots():
    preds = pd.read_csv(RESULTS_DIR / "predictions.csv")
    return [plot_feature_importance(), plot_confusion_matrices(preds), plot_roc(preds), plot_attack()]


if __name__ == "__main__":
    run_report_plots()
