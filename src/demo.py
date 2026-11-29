"""Demo na zywo: sprawdz dowolnego maila i zobacz, DLACZEGO model uznal go za phishing.

Uzycie:
    python src/demo.py                  # wklej maila w terminalu
    python src/demo.py --file mail.txt  # mail z pliku (pierwsza linia "Subject: ..." opcjonalnie)
    python src/demo.py --examples       # trzy przykladowe maile
    python src/demo.py --retrain        # wymus ponowny trening modelu

Model: SVM (TF-IDF + nasze cechy) jak w metodzie 2, z kalibracja, zeby wynik byl
procentem pewnosci. Uczony na calym zbiorze (to demo, nie ewaluacja - metryki sa
w train.py). Wytrenowany model zapisuje sie w results/demo_model.joblib.
"""
import argparse
import json
import sys

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MaxAbsScaler
from sklearn.svm import LinearSVC

import features_main
from orchestrator import (
    ALL_FEATURES,
    EMAILS_PATH,
    RESULTS_DIR,
    build_feature_table,
    get_features_csv,
    get_output_suffix,
)

TOP_N = 6

EXAMPLES = [
    {
        "sender": "PayPal Security <service@paypa1-secure-login.xyz>",
        "subject": "URGENT: Your account will be suspended",
        "body": (
            "Dear Customer,\n\nWe detected unusual activity on your account. Your account will be "
            "suspended within 24 hours unless you verify your identity.\n\nPlease log in and confirm "
            "your credit card information immediately:\nhttp://paypa1-secure-login.xyz/verify/account\n\n"
            "PayPal Security Team"
        ),
    },
    {
        "sender": "Barrister James Okoro <j.okoro@mail.ru>",
        "subject": "CONFIDENTIAL BUSINESS PROPOSAL",
        "body": (
            "Dear Friend,\n\nI am Barrister James Okoro. Kindly be informed that my late client left "
            "the sum of $12,500,000 USD with no next of kin. I humbly seek your assistance to transfer "
            "these funds. You will receive 30% for your help. Please send your full name, phone number "
            "and bank account details to proceed. See www.okoro-legal-funds.top/claim\n\nGOD BLESS YOU!!!"
        ),
    },
    {
        "sender": "Anna Nowak <anna.nowak@example.com>",
        "subject": "Notes from Tuesday's meeting",
        "body": (
            "Hi Tom,\n\nThanks for the meeting on Tuesday. I put the notes and the updated timeline on "
            "our project page: https://github.com/example/project/wiki/notes\n\nCould you take a look "
            "at section 3 before Friday? No rush otherwise.\n\nCheers,\nAnna"
        ),
    },
]


def _text(email):
    return f"{email.get('subject', '')} {email.get('body', '')}"


def _train(source="emails.json"):
    emails_path = EMAILS_PATH.parent / source
    emails = json.loads(emails_path.read_text(encoding="utf-8"))
    features_path = get_features_csv(source)
    df = pd.read_csv(features_path) if features_path.exists() else build_feature_table(emails)
    y = (df["label"] == "bad").astype(int)
    X = df.drop(columns=["email_id", "label"])

    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    scaler = MaxAbsScaler()
    T = vec.fit_transform([_text(e) for e in emails])
    C = hstack([T, csr_matrix(scaler.fit_transform(X))]).tocsr()

    clf = CalibratedClassifierCV(LinearSVC(class_weight="balanced", random_state=42), cv=5).fit(C, y)
    model = {"vec": vec, "scaler": scaler, "clf": clf, "columns": list(X.columns)}
    RESULTS_DIR.mkdir(exist_ok=True)
    model_path = RESULTS_DIR / f"demo_model{get_output_suffix(source)}.joblib"
    joblib.dump(model, model_path)
    print(f"Model wytrenowany na {len(emails)} mailach i zapisany do {model_path}\n")
    return model


def load_model(retrain=False, source="emails.json"):
    model_path = RESULTS_DIR / f"demo_model{get_output_suffix(source)}.joblib"
    if model_path.exists() and not retrain:
        model = joblib.load(model_path)
        if model["columns"] == list(ALL_FEATURES):
            return model
        print("Lista cech sie zmienila - trenuje model od nowa.")
    return _train(source)


def explain(model, email):
    """Zwraca (prawdopodobienstwo phishingu, wkład cech, wkład slow).

    SVM jest liniowy, wiec wkład = waga * wartosc. Bierzemy srednia wag z modeli
    uzytych w kalibracji (5 foldow).
    """
    features = pd.DataFrame([{name: fn(email) for name, fn in ALL_FEATURES.items()}])[model["columns"]]
    t = model["vec"].transform([_text(email)])
    x = hstack([t, csr_matrix(model["scaler"].transform(features))]).tocsr()

    prob = model["clf"].predict_proba(x)[0, 1]
    coef = np.mean([c.estimator.coef_[0] for c in model["clf"].calibrated_classifiers_], axis=0)
    contrib = x.multiply(coef).toarray()[0]

    n_words = t.shape[1]
    words = model["vec"].get_feature_names_out()
    word_contrib = pd.Series(contrib[:n_words], index=words)
    feat_contrib = pd.Series(contrib[n_words:], index=model["columns"])
    binary = [name for name in model["columns"] if name not in features_main.FEATURES]
    fired = [name for name in binary if features[name].iloc[0] == 1]
    return prob, feat_contrib, word_contrib[word_contrib != 0], fired


def _color(text, code):
    return f"\033[{code}m{text}\033[0m" if sys.stdout.isatty() else text


def _bar(value, scale):
    return "#" * max(1, round(abs(value) / scale * 20))


def report(model, email):
    prob, feat_contrib, word_contrib, fired = explain(model, email)
    phishing = prob >= 0.5
    verdict = "PHISHING" if phishing else "BEZPIECZNY"
    pewnosc = prob if phishing else 1 - prob

    print("=" * 64)
    print(f"Temat: {email.get('subject', '')}")
    shown = ">99.9%" if pewnosc > 0.999 else f"{pewnosc:.1%}"
    print(_color(f"WERDYKT: {verdict}  ({shown} pewnosci)", "1;41" if phishing else "1;42"))
    print("-" * 64)

    signals = feat_contrib[fired].sort_values(ascending=False)
    print("Wykryte sygnaly phishingu (nasze cechy 0/1):")
    for name in signals[signals > 0].index:
        print(f"  {_color('+', '31')} {name.replace('_', ' ')}")
    if not (signals > 0).any():
        print("  brak")
    weak = signals[signals <= 0].index
    if len(weak):
        # Cecha wystapila, ale w danych treningowych czesciej pojawiala sie w zwyklych mailach.
        print("Wykryte, ale model ich nie uznaje za grozne: " + ", ".join(n.replace("_", " ") for n in weak))

    top = pd.concat([word_contrib, feat_contrib[feat_contrib != 0]])
    scale = top.abs().max() or 1
    print("\nCo najbardziej pchalo w strone PHISHINGU:")
    for name, value in top[top > 0].nlargest(TOP_N).items():
        print(f"  {_color(f'{_bar(value, scale):<20}', '31')}  {name}")
    print("Co najbardziej pchalo w strone BEZPIECZNEGO maila:")
    for name, value in top[top < 0].nsmallest(TOP_N).items():
        print(f"  {_color(f'{_bar(value, scale):<20}', '32')}  {name}")
    print()


def read_email(path=None):
    if path:
        lines = open(path, encoding="utf-8").read().splitlines()
    else:
        print("Wklej maila. Opcjonalnie pierwsza linia: 'Subject: ...'.")
        print("Zakoncz linia z sama kropka '.' (albo Ctrl+D / Ctrl+Z+Enter na Windows).\n")
        lines = []
        for line in sys.stdin:
            if line.strip() == ".":
                break
            lines.append(line.rstrip("\n"))
    subject = ""
    if lines and lines[0].lower().startswith("subject:"):
        subject = lines.pop(0).split(":", 1)[1].strip()
    return {"sender": "", "receiver": "", "date": "", "subject": subject, "body": "\n".join(lines)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", help="plik tekstowy z mailem")
    ap.add_argument("--examples", action="store_true", help="pokaz trzy przykladowe maile")
    ap.add_argument("--retrain", action="store_true", help="wytrenuj model od nowa")
    ap.add_argument(
        "--source",
        choices=("emails.json", "upgraded_emails.json"),
        default="emails.json",
        help="plik maili: emails.json (domyslny) lub upgraded_emails.json",
    )
    args = ap.parse_args()

    model = load_model(args.retrain, args.source)
    for email in EXAMPLES if args.examples else [read_email(args.file)]:
        report(model, email)


if __name__ == "__main__":
    main()
