"""Trening i porownanie modeli. Dwie metody wybierane flaga `--method`:

  svm-rf  (domyslna) - SVM na TF-IDF + nasze cechy oraz Random Forest na cechach
  nb-svm             - Naive Bayes i SVM na samym TF-IDF

Wspolny podzial train/test. TF-IDF i skaler sa dopasowywane wylacznie na
zbiorze uczacym (bez wycieku danych ze zbioru testowego).
"""
import json

import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.preprocessing import MaxAbsScaler
from sklearn.svm import LinearSVC

from orchestrator import (
    EMAILS_PATH,
    RESULTS_DIR,
    get_features_csv,
    get_output_suffix,
)

METHODS = ("svm-rf", "nb-svm")
POSITIVE = "bad"  # klasa phishingowa


def _metrics(name, y_true, pred, score):
    tn, fp, fn, tp = confusion_matrix(y_true, pred).ravel()
    return {
        "model": name,
        "precision": precision_score(y_true, pred),
        "recall": recall_score(y_true, pred),
        "F1": f1_score(y_true, pred),
        "FPR": fp / (fp + tn),
        "ROC_AUC": roc_auc_score(y_true, score),
        "TN": tn, "FP": fp, "FN": fn, "TP": tp,
    }


def _prepare(test_size, seed, source="emails.json"):
    """Wczytuje dane i robi stratyfikowany podzial train/test."""
    features_path = get_features_csv(source)
    if not features_path.exists():
        raise FileNotFoundError(
            f"Nie znaleziono tabeli cech dla zrodla {source}: {features_path}"
        )
    df = pd.read_csv(features_path)
    emails_path = EMAILS_PATH.parent / source
    if not emails_path.exists():
        raise FileNotFoundError(f"Nie znaleziono pliku zrodlowego maili: {emails_path}")
    emails = json.loads(emails_path.read_text(encoding="utf-8"))
    texts = pd.Series([f"{e.get('subject', '')} {e.get('body', '')}" for e in emails])

    y = (df["label"] == POSITIVE).astype(int)
    X = df.drop(columns=["email_id", "label"])
    idx_train, idx_test = train_test_split(
        df.index, test_size=test_size, random_state=seed, stratify=y
    )
    print(f"Train: {len(idx_train)}, test: {len(idx_test)}, cechy: {X.shape[1]}")
    return {
        "X_train": X.loc[idx_train], "X_test": X.loc[idx_test],
        "y_train": y.loc[idx_train], "y_test": y.loc[idx_test],
        "text_train": texts.loc[idx_train], "text_test": texts.loc[idx_test],
        "columns": X.columns,
    }


# Wartosc dobrana w tuning.py (GridSearchCV, 5-krotna walidacja na zbiorze uczacym).
NB_ALPHA = 0.01


def _tfidf(data):
    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    return vec.fit_transform(data["text_train"]), vec.transform(data["text_test"])


def _save(results, prefix, source="emails.json"):
    table = pd.DataFrame(results)
    RESULTS_DIR.mkdir(exist_ok=True)
    suffix = get_output_suffix(source)
    if suffix == "_upgraded":
        suffix = ".upgraded"
    path = RESULTS_DIR / f"model_comparison_{prefix}{suffix}.csv"
    table.to_csv(path, index=False)
    print(table.round(4).to_string(index=False))
    print(f"Zapisano porownanie modeli do {path}")
    return table


def run_svm_rf(test_size: float = 0.2, seed: int = 42, source: str = "emails.json"):
    """SVM na TF-IDF + cechy oraz Random Forest na cechach."""
    data = _prepare(test_size, seed, source)
    y_train, y_test = data["y_train"], data["y_test"]
    T_train, T_test = _tfidf(data)

    scaler = MaxAbsScaler()
    S_train = csr_matrix(scaler.fit_transform(data["X_train"]))
    S_test = csr_matrix(scaler.transform(data["X_test"]))
    C_train, C_test = hstack([T_train, S_train]).tocsr(), hstack([T_test, S_test]).tocsr()

    results = []
    svm = LinearSVC(class_weight="balanced", random_state=seed).fit(C_train, y_train)
    results.append(_metrics("SVM (TF-IDF + cechy)", y_test, svm.predict(C_test), svm.decision_function(C_test)))

    rf = RandomForestClassifier(n_estimators=300, class_weight="balanced", n_jobs=-1, random_state=seed)
    rf.fit(data["X_train"], y_train)
    results.append(_metrics("RF (cechy)", y_test, rf.predict(data["X_test"]), rf.predict_proba(data["X_test"])[:, 1]))

    table = _save(results, "svm_rf", source)
    imp = pd.Series(rf.feature_importances_, index=data["columns"]).sort_values(ascending=False)
    imp_path = RESULTS_DIR / f"feature_importances{get_output_suffix(source)}.csv"
    imp.to_csv(imp_path, header=["importance"])
    print(f"Zapisano waznosc cech (RF) do {imp_path}")
    return table


def run_nb_svm(test_size: float = 0.2, seed: int = 42, source: str = "emails.json"):
    """Naive Bayes i SVM na samym TF-IDF (metoda bazowa z karty projektu)."""
    data = _prepare(test_size, seed, source)
    y_train, y_test = data["y_train"], data["y_test"]
    T_train, T_test = _tfidf(data)

    results = []
    nb = MultinomialNB(alpha=NB_ALPHA).fit(T_train, y_train)
    results.append(_metrics("Naive Bayes (TF-IDF)", y_test, nb.predict(T_test), nb.predict_proba(T_test)[:, 1]))

    svm = LinearSVC(class_weight="balanced", random_state=seed).fit(T_train, y_train)
    results.append(_metrics("SVM (TF-IDF)", y_test, svm.predict(T_test), svm.decision_function(T_test)))

    return _save(results, "nb_svm", source)


def run_training(method: str = "svm-rf", test_size: float = 0.2, seed: int = 42, source: str = "emails.json"):
    if method == "svm-rf":
        return run_svm_rf(test_size, seed, source)
    if method == "nb-svm":
        return run_nb_svm(test_size, seed, source)
    raise ValueError(f"Nieznana metoda: {method}. Dostepne: {METHODS}")
