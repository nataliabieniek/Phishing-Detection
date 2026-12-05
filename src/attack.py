"""Proba ataku: czy przeciwnik moze ominac filtr, zmieniajac tylko swoje maile.

Ustawienie zgodne z modelem zagrozen:
  - wszystkie modele sa uczone na oryginalnych mailach (ten sam podzial co w train.py),
  - w zbiorze testowym phishingi zastepujemy wersjami z data/upgraded_emails.json
    (WIELKIE litery -> male, "!!!" -> "!", linki skrocone przez TinyURL),
  - zwykle maile zostaja bez zmian, bo przeciwnik nie ma na nie wplywu.

Porownujemy wyniki na oryginalnym zbiorze testowym i po ataku. Wyniki trafiaja do
results/attack_results.csv, a predykcje (do wykresow) do results/predictions.csv.

Wymaga results/features_upgraded.csv:
    python src/main.py --source upgraded features
"""
import json

import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.preprocessing import MaxAbsScaler
from sklearn.svm import LinearSVC

from orchestrator import EMAILS_PATH, RESULTS_DIR, get_features_csv
from train import NB_ALPHA, _metrics, _prepare

UPGRADED = "upgraded_emails.json"
RESULTS_CSV = RESULTS_DIR / "attack_results.csv"
PREDICTIONS_CSV = RESULTS_DIR / "predictions.csv"
SCENARIOS = {"oryginalne": "bez ataku", "atak": "po ataku"}


def _attacked_test(data):
    """Zbior testowy, w ktorym phishingi sa zastapione wersjami po ataku."""
    features_path = get_features_csv(UPGRADED)
    if not features_path.exists():
        raise FileNotFoundError(
            f"Brak {features_path}. Uruchom: python src/main.py --source upgraded features"
        )
    up_emails = json.loads((EMAILS_PATH.parent / UPGRADED).read_text(encoding="utf-8"))
    up_texts = pd.Series([f"{e.get('subject', '')} {e.get('body', '')}" for e in up_emails])
    up_X = pd.read_csv(features_path).drop(columns=["email_id", "label"])[data["columns"]]

    idx = data["y_test"].index
    phishing = data["y_test"] == 1
    texts, X = data["text_test"].copy(), data["X_test"].copy()
    texts[phishing] = up_texts.loc[idx[phishing]].values
    X.loc[phishing] = up_X.loc[idx[phishing]].values
    return texts, X


def _models(seed):
    """Te same modele i parametry co w train.py: (nazwa, model, wejscie)."""
    return [
        ("Naive Bayes (TF-IDF)", MultinomialNB(alpha=NB_ALPHA), "tfidf"),
        ("SVM (TF-IDF)", LinearSVC(class_weight="balanced", random_state=seed), "tfidf"),
        ("SVM (TF-IDF + cechy)", LinearSVC(class_weight="balanced", random_state=seed), "tfidf+cechy"),
        ("RF (cechy)", RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                              n_jobs=-1, random_state=seed), "cechy"),
    ]


def run_attack(test_size: float = 0.2, seed: int = 42):
    data = _prepare(test_size, seed)
    y_train, y_test = data["y_train"], data["y_test"]
    test_sets = {
        "oryginalne": (data["text_test"], data["X_test"]),
        "atak": _attacked_test(data),
    }

    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    scaler = MaxAbsScaler()
    T_train = vec.fit_transform(data["text_train"])
    S_train = csr_matrix(scaler.fit_transform(data["X_train"]))
    train_inputs = {"tfidf": T_train, "cechy": data["X_train"],
                    "tfidf+cechy": hstack([T_train, S_train]).tocsr()}

    rows, preds = [], []
    for name, model, kind in _models(seed):
        model.fit(train_inputs[kind], y_train)
        for scenario, (texts, X) in test_sets.items():
            T = vec.transform(texts)
            inputs = {"tfidf": T, "cechy": X,
                      "tfidf+cechy": hstack([T, csr_matrix(scaler.transform(X))]).tocsr()}
            pred = model.predict(inputs[kind])
            score = (model.decision_function(inputs[kind]) if hasattr(model, "decision_function")
                     else model.predict_proba(inputs[kind])[:, 1])
            rows.append({"scenario": scenario, **_metrics(name, y_test, pred, score)})
            preds.append(pd.DataFrame({"scenario": scenario, "model": name,
                                       "y_true": y_test.values, "pred": pred, "score": score}))

    table = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(RESULTS_CSV, index=False)
    pd.concat(preds, ignore_index=True).to_csv(PREDICTIONS_CSV, index=False)
    view = table.pivot(index="model", columns="scenario", values=["recall", "F1", "FPR"])
    print(view.round(4).to_string())
    print(f"Zapisano wyniki ataku do {RESULTS_CSV} i predykcje do {PREDICTIONS_CSV}")
    return table


if __name__ == "__main__":
    run_attack()
