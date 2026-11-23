"""Trening i porownanie modeli. Dwie metody wybierane flaga `--method`:

  svm-rf  (domyslna) - SVM na TF-IDF + nasze cechy oraz Random Forest na cechach
  nb-svm             - Naive Bayes i SVM na samym TF-IDF (TODO - jeszcze nie zaimplementowane)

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
from sklearn.preprocessing import MaxAbsScaler
from sklearn.svm import LinearSVC

from orchestrator import EMAILS_PATH, RESULTS_CSV, RESULTS_DIR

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


def _prepare(test_size, seed):
    """Wczytuje dane i robi stratyfikowany podzial train/test."""
    df = pd.read_csv(RESULTS_CSV)
    emails = json.loads(EMAILS_PATH.read_text(encoding="utf-8"))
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


def _tfidf(data):
    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    return vec.fit_transform(data["text_train"]), vec.transform(data["text_test"])


def _save(results, prefix):
    table = pd.DataFrame(results)
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"model_comparison_{prefix}.csv"
    table.to_csv(path, index=False)
    print(table.round(4).to_string(index=False))
    print(f"Zapisano porownanie modeli do {path}")
    return table


def run_svm_rf(test_size: float = 0.2, seed: int = 42):
    """SVM na TF-IDF + cechy oraz Random Forest na cechach."""
    data = _prepare(test_size, seed)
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

    table = _save(results, "svm_rf")
    imp = pd.Series(rf.feature_importances_, index=data["columns"]).sort_values(ascending=False)
    imp_path = RESULTS_DIR / "feature_importances.csv"
    imp.to_csv(imp_path, header=["importance"])
    print(f"Zapisano waznosc cech (RF) do {imp_path}")
    return table


def run_nb_svm(test_size: float = 0.2, seed: int = 42):
    """Naive Bayes i SVM na samym TF-IDF.

    TODO (cala metoda nb-svm do zaimplementowania):
      1. data = _prepare(test_size, seed); T_train, T_test = _tfidf(data)
      2. MultinomialNB na TF-IDF (predict_proba[:, 1] jako score do ROC-AUC)
      3. LinearSVC(class_weight="balanced") na samym TF-IDF (decision_function jako score)
      4. policzyc metryki przez _metrics(...) dla obu modeli
      5. zapisac wynik przez _save(results, "nb_svm") i zwrocic tabele
    """
    raise NotImplementedError("Metoda nb-svm jeszcze nie zaimplementowana (zobacz TODO w train.run_nb_svm).")


def run_training(method: str = "svm-rf", test_size: float = 0.2, seed: int = 42):
    if method == "svm-rf":
        return run_svm_rf(test_size, seed)
    if method == "nb-svm":
        return run_nb_svm(test_size, seed)
    raise ValueError(f"Nieznana metoda: {method}. Dostepne: {METHODS}")
