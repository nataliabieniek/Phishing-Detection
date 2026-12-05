"""Dobor hiperparametrow: GridSearchCV z 5-krotna walidacja krzyzowa.

Strojenie odbywa sie tylko na zbiorze uczacym, z tym samym podzialem co w train.py,
wiec zbior testowy pozostaje nietkniety. TF-IDF jest czescia pipeline'u, dzieki czemu
w kazdym foldzie dopasowuje sie tylko do czesci uczacej tego foldu.

Ustawienia domyslne sa w siatkach, zeby porownac je z najlepszymi. Najlepsze wartosci
sa potem uzywane w train.py. SVM na TF-IDF z cechami uzywa tego samego C co SVM
na samym TF-IDF.
"""
import json
from tempfile import mkdtemp

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from orchestrator import RESULTS_DIR
from train import _prepare

OUT_CSV = RESULTS_DIR / "hyperparameters.csv"


def _tfidf_pipeline(model, cache):
    tfidf = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    return Pipeline([("tfidf", tfidf), ("model", model)], memory=cache)


def _searches(seed, cache):
    """(nazwa, model, siatka, ustawienia domyslne, wejscie: 'text' albo 'features')."""
    return [
        ("Naive Bayes (TF-IDF)", _tfidf_pipeline(MultinomialNB(), cache),
         {"model__alpha": [0.01, 0.05, 0.1, 0.5, 1.0]},
         {"model__alpha": 1.0}, "text"),
        ("SVM (TF-IDF)", _tfidf_pipeline(LinearSVC(class_weight="balanced", random_state=seed), cache),
         {"model__C": [0.01, 0.1, 0.5, 1.0, 5.0, 10.0]},
         {"model__C": 1.0}, "text"),
        ("RF (cechy)", RandomForestClassifier(class_weight="balanced", n_jobs=-1, random_state=seed),
         {"n_estimators": [100, 300], "max_depth": [None, 20], "min_samples_leaf": [1, 3]},
         {"n_estimators": 300, "max_depth": None, "min_samples_leaf": 1}, "features"),
    ]


def run_tuning(test_size: float = 0.2, seed: int = 42, folds: int = 5):
    data = _prepare(test_size, seed)
    inputs = {"text": data["text_train"], "features": data["X_train"]}
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    cache = mkdtemp()

    rows = []
    for name, estimator, grid, default, source in _searches(seed, cache):
        search = GridSearchCV(estimator, grid, scoring="f1", cv=cv, n_jobs=-1)
        search.fit(inputs[source], data["y_train"])
        res = pd.DataFrame(search.cv_results_)
        is_default = res["params"].apply(lambda p: all(p[k] == v for k, v in default.items()))
        rows.append({
            "model": name,
            "params_default": json.dumps(default),
            "cv_F1_default": res.loc[is_default, "mean_test_score"].iloc[0],
            "best_params": json.dumps(search.best_params_),
            "cv_F1_best": search.best_score_,
            "cv_F1_best_std": res.loc[search.best_index_, "std_test_score"],
        })
        print(f"{name}: najlepsze {search.best_params_}, F1 (CV) = {search.best_score_:.4f}")

    table = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(OUT_CSV, index=False)
    print(table[["model", "cv_F1_default", "cv_F1_best"]].round(4).to_string(index=False))
    print(f"Zapisano wyniki doboru hiperparametrow do {OUT_CSV}")
    return table


if __name__ == "__main__":
    run_tuning()
