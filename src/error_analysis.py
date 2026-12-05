"""Analiza bledow: ktore maile ze zbioru testowego modele z metody 1 klasyfikuja zle.

Uzywa tego samego podzialu train/test i TF-IDF co train.py (metoda nb-svm).
Zapisuje kazdy zle sklasyfikowany mail do results/error_analysis.csv:
  FP - zwykly mail uznany za phishing (falszywy alarm),
  FN - phishing, ktorego model nie wykryl.
"""
import pandas as pd
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from orchestrator import RESULTS_DIR
from train import NB_ALPHA, _prepare, _tfidf

OUT_CSV = RESULTS_DIR / "error_analysis.csv"
PREVIEW = 300


def run_error_analysis(test_size: float = 0.2, seed: int = 42):
    data = _prepare(test_size, seed)
    T_train, T_test = _tfidf(data)
    y_test = data["y_test"]
    texts = data["text_test"]

    models = {
        "Naive Bayes (TF-IDF)": MultinomialNB(alpha=NB_ALPHA),
        "SVM (TF-IDF)": LinearSVC(class_weight="balanced", random_state=seed),
    }
    rows = []
    for name, model in models.items():
        pred = model.fit(T_train, data["y_train"]).predict(T_test)
        for idx, true, p in zip(y_test.index, y_test, pred):
            if true == p:
                continue
            text = texts.loc[idx]
            rows.append({
                "model": name,
                "error": "FP" if p == 1 else "FN",
                "email_id": idx,
                "length": len(text),
                "preview": " ".join(text.split())[:PREVIEW],
            })

    table = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(OUT_CSV, index=False)
    print(table.groupby(["model", "error"]).size().to_string())
    print(f"Zapisano zle sklasyfikowane maile do {OUT_CSV}")
    return table


if __name__ == "__main__":
    run_error_analysis()
