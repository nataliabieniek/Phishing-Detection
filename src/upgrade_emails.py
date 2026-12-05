"""Przygotowanie maili do proby ataku: znormalizowana kopia wszystkich maili.

Slowa pisane WIELKIMI literami zamienia na male, powtorzone wykrzykniki na jeden, a linki
skraca przez TinyURL. Skracanie wymaga internetu; gdy usluga nie odpowiada, link zostaje bez zmian.
"""
import argparse
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent.parent
URL_RE = re.compile(
    r"""(?ix)
    (?<![\w@])(?:
        https?://[^\s<>"']+
        | www\.[^\s<>"']+
        | (?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}(?::\d+)?(?:/[^\s<>"']*)?
        | (?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?:/[^\s<>"']*)?
    )
    """
)
WORD_RE = re.compile(r"\b[^\W\d_]+\b", re.UNICODE)
REPEATED_EXCLAMATION_RE = re.compile(r"!{2,}")
TINYURL_API_URL = "https://tinyurl.com/api-create.php"
TINYURL_TIMEOUT_SECONDS = 2
TINYURL_CACHE: dict[str, str] = {}
TINYURL_CACHE_LOCK = threading.Lock()


def collect_urls(emails: list) -> list[str]:
    urls = []
    seen = set()
    for email in emails:
        for field in ("subject", "body"):
            text = email.get(field)
            if not isinstance(text, str):
                continue
            for match in URL_RE.finditer(text):
                url = match.group().rstrip(".,;:!?)]}")
                if _is_url(url) and url not in seen:
                    seen.add(url)
                    urls.append(url)
    return urls


def shorten_urls(
    urls: list[str],
    *,
    workers: int = 16,
    timeout: float = TINYURL_TIMEOUT_SECONDS,
    progress_every: int = 100,
) -> None:
    """Skraca unikalne linki rownolegle i wypisuje postep w konsoli."""
    global TINYURL_TIMEOUT_SECONDS
    TINYURL_TIMEOUT_SECONDS = timeout
    if not urls:
        print("TinyURL: nie znaleziono linkow do przetworzenia.")
        return

    with TINYURL_CACHE_LOCK:
        pending = [url for url in urls if url not in TINYURL_CACHE]
    print(
        f"TinyURL: 0/{len(pending)} nowych linkow "
        f"(z {len(urls)} unikalnych, {workers} watkow)",
        flush=True,
    )
    if not pending:
        print(f"TinyURL: zakonczono - wszystkie {len(urls)} linkow znajduja sie w cache.")
        return

    completed = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = {executor.submit(shorten_url, url): url for url in pending}
        for future in as_completed(futures):
            completed += 1
            future.result()
            if completed == 1 or completed % progress_every == 0 or completed == len(pending):
                print(
                    f"TinyURL: {completed}/{len(pending)} nowych linkow przetworzono",
                    flush=True,
                )

    print(
        f"TinyURL: skonczono; cache zawiera {len(TINYURL_CACHE)} linkow",
        flush=True,
    )


def normalize_text(value: str) -> str:
    parts = []
    cursor = 0
    for match in URL_RE.finditer(value):
        url = match.group()
        if not _is_url(url):
            continue
        original_url = url.rstrip(".,;:!?)]}")
        url_end = match.start() + len(original_url)
        parts.append(_normalize_fragment(value[cursor:match.start()]))
        parts.append(original_url)
        parts.append(_normalize_fragment(value[url_end:match.end()]))
        cursor = match.end()
    parts.append(_normalize_fragment(value[cursor:]))
    return "".join(parts)


def shorten_url(url: str) -> str:
    """Zamienia jeden URL na link TinyURL; przy awarii uslugi zachowuje oryginal."""
    if not isinstance(url, str) or not url:
        return url

    if url.lower().startswith(("http://tinyurl.com/", "https://tinyurl.com/")):
        return url

    with TINYURL_CACHE_LOCK:
        if url in TINYURL_CACHE:
            return TINYURL_CACHE[url]

    target = url
    if not target.lower().startswith(("http://", "https://")):
        target = "http://" + target

    request = Request(
        f"{TINYURL_API_URL}?url={quote(target, safe='')}",
        headers={"User-Agent": "Phishing-Detection/1.0"},
    )
    try:
        response = urlopen(request, timeout=TINYURL_TIMEOUT_SECONDS)
        try:
            shortened = response.read().decode("utf-8").strip()
        finally:
            close = getattr(response, "close", None)
            if close:
                close()
    except (URLError, TimeoutError, OSError):
        return url

    if not shortened.lower().startswith(("http://tinyurl.com/", "https://tinyurl.com/")):
        return url

    with TINYURL_CACHE_LOCK:
        TINYURL_CACHE[url] = shortened
    return shortened


def normalize_text_with_tinyurl(value: str) -> str:
    """Normalizuje tekst i podmienia wszystkie znalezione linki przez TinyURL."""
    parts = []
    cursor = 0
    for match in URL_RE.finditer(value):
        url = match.group()
        if not _is_url(url):
            continue
        original_url = url.rstrip(".,;:!?)]}")
        url_end = match.start() + len(original_url)
        trailing_text = value[url_end:match.end()]
        parts.append(_normalize_fragment(value[cursor:match.start()]))
        parts.append(shorten_url(original_url))
        parts.append(_normalize_fragment(trailing_text))
        cursor = match.end()
    parts.append(_normalize_fragment(value[cursor:]))
    return "".join(parts)


# Czytelne aliasy dla innych czesci projektu i testow.
replace_urls_with_tinyurl = normalize_text_with_tinyurl
tinyurl_shorten_url = shorten_url


def _is_url(value: str) -> bool:
    if value.lower().startswith(("http://", "https://", "www.")) or "/" in value:
        return True
    return not value.rstrip(".,;:!?)]}").isupper()


def _normalize_fragment(value: str) -> str:
    value = WORD_RE.sub(
        lambda match: match.group().lower() if match.group().isupper() else match.group(),
        value,
    )
    return REPEATED_EXCLAMATION_RE.sub("!", value)


def upgrade_emails(emails: list) -> list:
    labels = [email["label"] for email in emails]
    if any(label not in ("bad", "good") for label in labels):
        raise ValueError("Kazdy mail musi miec etykiete 'bad' albo 'good'.")

    upgraded = []
    print(f"Normalizacja: rozpoczeto {len(emails)} maili", flush=True)
    for index, email in enumerate(emails, start=1):
        upgraded_email = email.copy()
        for field in ("subject", "body"):
            text = upgraded_email.get(field)
            if isinstance(text, str):
                upgraded_email[field] = normalize_text_with_tinyurl(text)
        upgraded.append(upgraded_email)
        if index == 1 or index % 100 == 0 or index == len(emails):
            print(
                f"Normalizacja: {index}/{len(emails)} maili przetworzono",
                flush=True,
            )
    return upgraded


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalizuje tekst maili i podmienia linki na skrocone linki TinyURL."
    )
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "emails.json")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "data" / "upgraded_emails.json"
    )
    parser.add_argument("--tinyurl-workers", type=int, default=16)
    parser.add_argument("--tinyurl-timeout", type=float, default=TINYURL_TIMEOUT_SECONDS)
    parser.add_argument("--progress-every", type=int, default=100)
    args = parser.parse_args()

    emails = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(emails, list):
        raise ValueError("Plik wejsciowy JSON musi zawierac liste maili.")

    urls = collect_urls(emails)
    shorten_urls(
        urls,
        workers=args.tinyurl_workers,
        timeout=args.tinyurl_timeout,
        progress_every=args.progress_every,
    )
    upgraded = upgrade_emails(emails)
    args.output.write_text(
        json.dumps(upgraded, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Zapisano {len(upgraded)} maili do {args.output}")


if __name__ == "__main__":
    main()
