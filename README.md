# Wykrywanie phishingu w mailach (TF-IDF + NB / SVM oraz Random Forest)

Projekt 3: sprawdzamy, czy mail jest phishingiem (`bad`) czy zwykłą wiadomością (`good`). Porównujemy dwie metody.

## Uruchomienie (venv)
```
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell); Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python src/main.py --method nb-svm          # cały pipeline z metodą 1 (NB + SVM)
python src/main.py --method svm-rf
python src/main.py --source emails.json train
python src/main.py --source upgraded_emails.json features
python src/main.py --source upgraded_emails.json --method nb-svm train
python src/main.py --source upgraded_emails.json all
python src/demo.py --source upgraded_emails.json --examples
python src/plots.py
```

Dla `emails.json` wyniki zachowują dotychczasowe nazwy (`features.csv`,
`model_comparison_*.csv`, `feature_importances.csv`). Dla
`upgraded_emails.json` dodawane jest rozszerzenie `_upgraded`, np.
`features_upgraded.csv`, `model_comparison_svm_rf.upgraded.csv`,
`feature_importances_upgraded.csv` i `demo_model_upgraded.joblib`.
`src/plots.py` tworzy osiem wykresów PNG w `results/plots/`: porównania
modeli przed i po ulepszeniu oraz porównania tych samych modeli przed i po.
Wykresy obejmują precision, recall, F1, FPR, ROC-AUC oraz TN/FP/FN/TP.
Pojedyncze etapy:
```
python src/main.py dataset                  # -> data/emails.json
python src/main.py features                 # -> results/features.csv
python src/main.py train                    # tylko trening (domyślnie --method svm-rf)
python src/upgrade_emails.py                # wszystkie maile -> data/upgraded_emails.json
```
Flaga `--method {svm-rf,nb-svm}` wybiera metodę klasyfikacji i można ją dodać do każdej komendy.

## Demo na żywo
Sprawdza dowolnego maila i pokazuje, **dlaczego** model uznał go za phishing: werdykt z procentem pewności, wykryte cechy oraz słowa i cechy, które najmocniej przesunęły decyzję w stronę phishingu albo bezpiecznego maila.
```
python src/demo.py --examples                        # trzy wbudowane przykłady
python src/demo.py --file examples/phishing_dhl.txt  # mail z pliku
python src/demo.py                                   # wklej maila, zakończ linią z kropką "."
```
Model to SVM (TF-IDF + nasze cechy) z kalibracją prawdopodobieństwa, uczony na całym zbiorze (to demo, a nie ewaluacja; metryki są w `train.py`). Przy pierwszym uruchomieniu trenuje się kilka sekund i zapisuje do `results/demo_model.joblib` (plik w `.gitignore`). Ponieważ SVM jest liniowy, wkład każdego słowa/cechy liczymy wprost jako waga × wartość.

## Test źródła danych
Phishing pochodzi częściowo z innego zbioru (Nigerian_Fraud) niż zwykłe maile (SpamAssassin), więc model mógłby nauczyć się rozpoznawać sam zbiór zamiast phishingu. Skrypt `src/cross_source.py` sprawdza to dwoma eksperymentami: trening i test tylko na SpamAssassin, gdzie obie klasy pochodzą z jednego źródła, oraz trening na SpamAssassin i test na Nigerian_Fraud, którego model wcześniej nie widział.
```
python src/main.py cross-source   # wyniki w results/cross_source.csv
```

## Analiza błędów
Skrypt `src/error_analysis.py` zapisuje maile ze zbioru testowego, które Naive Bayes i SVM z metody 1 sklasyfikowały źle: fałszywe alarmy (FP) i przeoczony phishing (FN), z początkiem treści do przejrzenia.
```
python src/main.py error-analysis   # wyniki w results/error_analysis.csv
```

## Dobór hiperparametrów
Skrypt `src/tuning.py` dobiera hiperparametry przez GridSearchCV z 5-krotną walidacją krzyżową, tylko na zbiorze uczącym, więc zbiór testowy pozostaje nietknięty. TF-IDF jest częścią pipeline'u, więc w każdym foldzie uczy się tylko na części uczącej. Dla SVM i Random Forest najlepsze okazały się ustawienia domyślne, a dla Naive Bayes wyraźnie lepsze jest `alpha=0.01` zamiast domyślnego 1.0, i tej wartości używamy w treningu.
```
python src/main.py tune   # wyniki w results/hyperparameters.csv
```

## Próba ataku
Skrypt `src/attack.py` sprawdza, czy przeciwnik może ominąć filtr, zmieniając tylko swoje maile. Wszystkie cztery modele są uczone na oryginalnych mailach, a w zbiorze testowym phishingi zastępujemy wersjami z `data/upgraded_emails.json` (słowa pisane wielkimi literami zamienione na małe, powtórzone wykrzykniki zredukowane do jednego, linki skrócone przez TinyURL). Zwykłe maile zostają bez zmian, bo przeciwnik nie ma na nie wpływu.
```
python src/main.py --source upgraded features   # cechy dla zmienionych maili, jeśli ich jeszcze nie ma
python src/main.py attack                       # wyniki w results/attack_results.csv
python src/main.py report-plots                 # wykresy do sprawozdania w results/plots/10_*.png ... 15_*.png
```

## Metodyka (prosto)

**Dane.** Maile z dwóch zbiorów (`Nigerian_Fraud.csv`, `SpamAssasin.csv`). Zostawiamy tylko te z linkiem, a każdy link podmieniamy na losowy z listy `phishing_site_urls.csv` (phishing dostaje zły link, zwykły mail dobry). Wynik: `data/emails.json`.

**Podział na zbiory.** Dane dzielimy raz: **80% uczące, 20% testowe** (`random_state=42`, podział z zachowaniem proporcji `bad`/`good`). Model uczy się tylko na zbiorze uczącym, a ocenia go na testowym, którego wcześniej nie widział. Dzięki temu wynik mówi, jak model poradzi sobie z nowymi mailami, a nie tylko z tymi, które „wykuł”.

### Metoda 1: Naive Bayes i SVM na TF-IDF
1. **TF-IDF** zamienia tekst maila na liczby: każde słowo (i para słów) dostaje wagę. Słowa częste w danym mailu, ale rzadkie w całym zbiorze (np. „verify”, „account”), dostają wysoką wagę.
2. **Naive Bayes** liczy, jak prawdopodobne są dane słowa w phishingu, a jak w zwykłych mailach, i wybiera bardziej prawdopodobną klasę. Prosty i szybki.
3. **SVM** szuka granicy, która najlepiej oddziela maile phishingowe od zwykłych w przestrzeni wag TF-IDF.

### Metoda 2: SVM i Random Forest (dla porównania)
1. **Cechy własne.** Dla każdego maila liczymy ok. 200 cech: 0/1 (czy w tekście jest dany wzorzec, np. „zagrożenie zablokowaniem konta”, wykryty słowami kluczowymi/regexami) oraz liczby (długość, liczba wykrzykników, udział wielkich liter itd.).
2. **SVM** dostaje TF-IDF połączone z cechami własnymi.
3. **Random Forest** to wiele drzew decyzyjnych, które głosują; uczy się tylko na cechach własnych (bez tekstu). Plusem jest ranking ważności cech (`results/feature_importances.csv`), który pokazuje, które cechy faktycznie pomagają.

### Jak porównujemy
Na tym samym zbiorze testowym liczymy: **precision** (ile oznaczonych jako phishing naprawdę nim jest), **recall** (ile phishingu wykryliśmy), **F1** (połączenie obu) i **FPR** (jaki odsetek zwykłych maili błędnie uznano za phishing). Cel projektu: F1 > 0.92 przy FPR < 2%. Wyniki zapisują się do `results/model_comparison_<metoda>.csv`.

## Struktura
- `data/` – dane źródłowe (`Nigerian_Fraud.csv`, `SpamAssasin.csv`, `phishing_site_urls.csv`) i wygenerowany `emails.json`
- `results/` – wygenerowane: tabela cech, porównanie modeli, ważność cech
- `docs/ProjektDzikieWilki.xlsx` – lista cech z przykładami
- `src/main.py` – punkt wejścia (etapy: `dataset`, `features`, `train`)
- `src/build_dataset.py` – budowa `emails.json`
- `src/upgrade_emails.py` – przygotowanie znormalizowanej kopii wszystkich maili; zamienia linki przez TinyURL, zmienia słowa zapisane w całości wielkimi literami na małe i redukuje powtórzone wykrzykniki
- `src/features_main.py` – cechy bazowe; `src/features_klaudia.py`, `features_natalia.py`, `features_milena.py` – cechy z listy Excel (67 / 68 / 65)
- `src/orchestrator.py` – składa tabelę cech ze wszystkich modułów
- `src/train.py` – podział train/test, trening i ewaluacja
- `src/demo.py` – demo na żywo: klasyfikacja pojedynczego maila z wyjaśnieniem
- `src/cross_source.py` – test źródła danych
- `src/error_analysis.py` – analiza błędnie sklasyfikowanych maili
- `src/attack.py` – próba ataku na wytrenowane modele
- `src/report_plots.py` – wykresy do sprawozdania
- `src/tuning.py` – dobór hiperparametrów
- `examples/` – przykładowe maile do demo
- `Dockerfile`, `docker-compose.yml`, `requirements.txt`

## Dodawanie cech
- Funkcja przyjmuje jeden mail (dict: `sender, receiver, date, subject, body, urls, label`) i zwraca `int` 0/1 (cechy bazowe: liczbę/proporcję). Nazwa funkcji = nazwa kolumny. Funkcje muszą być czyste.
- Nową cechę rejestruj w słowniku `FEATURES` na końcu pliku; `orchestrator.py` zgłosi błąd przy duplikatach nazw.

Wszystkie dane służą wyłącznie do badań / trenowania detektora phishingu.
