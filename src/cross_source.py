"""Test zrodla danych: czy model rozpoznaje phishing, a nie to, z ktorego zbioru pochodzi mail.

Okolo polowy phishingu pochodzi z Nigerian_Fraud, a zwykle maile ze SpamAssassin, wiec model
moglby nauczyc sie odrozniac same zbiory. Sprawdzamy to dwoma eksperymentami:

  1. tylko SpamAssassin - oba rodzaje maili z jednego zrodla, podzial 80/20,
  2. trening na SpamAssassin, test na Nigerian_Fraud - model nie widzial
     ani jednego maila z tego zbioru; mierzymy, jaka czesc wykrywa.

Zrodlo kazdego maila odtwarzamy, powtarzajac kroki build_dataset.py z tym samym seedem
i sprawdzajac, ze tresci zgadzaja sie 1:1 z data/emails.json.
"""
import json

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from build_dataset import ROOT, load_source, pick_url_pool, replace_urls
from orchestrator import EMAILS_PATH, RESULTS_DIR
from train import NB_ALPHA, _metrics

OUT_CSV = RESULTS_DIR / "cross_source.csv"
SOURCES = {
    "Nigerian_Fraud": ROOT / "data" / "Nigerian_Fraud.csv",
    "SpamAssassin": ROOT / "data" / "SpamAssasin.csv",
}


def _with_sources(seed=42):
    """emails.json z dodatkowa kolumna 'source' (te same kroki co w build_dataset.py)."""
    parts = []
    for name, path in SOURCES.items():
        df = load_source(path)
        df["source"] = name
        parts.append(df)
    combined = pd.concat(parts, ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)
    bad_urls, good_urls = pick_url_pool(ROOT / "data" / "phishing_site_urls.csv")
    rng_bad = iter(pd.Series(bad_urls).sample(frac=1, random_state=seed, replace=True))
    rng_good = iter(pd.Series(good_urls).sample(frac=1, random_state=seed, replace=True))
    sources = []
    for row in combined.itertuples(index=False):
        new_url = next(rng_bad) if row.label == 1 else next(rng_good)
        if replace_urls(row.body, new_url)[1]:
            sources.append(row.source)

    emails = pd.DataFrame(json.loads(EMAILS_PATH.read_text(encoding="utf-8")))
    assert len(sources) == len(emails), "emails.json nie pasuje do plikow zrodlowych - uruchom etap dataset"
    emails["source"] = sources
    emails["text"] = emails["subject"].astype(str) + " " + emails["body"].astype(str)
    emails["y"] = (emails["label"] == "bad").astype(int)
    print(emails.groupby(["source", "label"]).size().to_string())
    return emails


def _models(seed):
    return {
        "Naive Bayes (TF-IDF)": MultinomialNB(alpha=NB_ALPHA),
        "SVM (TF-IDF)": LinearSVC(class_weight="balanced", random_state=seed),
    }


def _fit(model, train_text, y_train):
    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    model.fit(vec.fit_transform(train_text), y_train)
    return vec, model


def _score(model, X):
    return model.decision_function(X) if hasattr(model, "decision_function") else model.predict_proba(X)[:, 1]


def run_cross_source(test_size: float = 0.2, seed: int = 42):
    emails = _with_sources(seed)
    sa = emails[emails["source"] == "SpamAssassin"]
    ng = emails[emails["source"] == "Nigerian_Fraud"]
    rows = []

    # 1. tylko SpamAssassin
    tr, te = train_test_split(sa, test_size=test_size, random_state=seed, stratify=sa["y"])
    for name, model in _models(seed).items():
        vec, model = _fit(model, tr["text"], tr["y"])
        X = vec.transform(te["text"])
        row = _metrics(name, te["y"], model.predict(X), _score(model, X))
        rows.append({"experiment": "tylko SpamAssassin", **row})

    # 2. trening na SpamAssassin, test na Nigerian_Fraud (same maile phishingowe)
    for name, model in _models(seed).items():
        vec, model = _fit(model, sa["text"], sa["y"])
        pred = model.predict(vec.transform(ng["text"]))
        rows.append({"experiment": "SpamAssassin -> Nigerian_Fraud", "model": name,
                     "recall": pred.mean(), "TP": int(pred.sum()), "FN": int(len(pred) - pred.sum())})

    table = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(OUT_CSV, index=False)
    print(table[["experiment", "model", "precision", "recall", "F1", "FPR"]].round(4).to_string(index=False))
    print(f"Zapisano wyniki testu zrodla danych do {OUT_CSV}")
    return table


if __name__ == "__main__":
    run_cross_source()
