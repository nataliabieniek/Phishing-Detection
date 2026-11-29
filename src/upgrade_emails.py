"""Create a normalized copy of every email while preserving original URLs."""
import argparse
import json
import re
from pathlib import Path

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
        raise ValueError("Every email must have a 'bad' or 'good' label.")

    upgraded = []
    for email in emails:
        upgraded_email = email.copy()
        for field in ("subject", "body"):
            text = upgraded_email.get(field)
            if isinstance(text, str):
                upgraded_email[field] = normalize_text(text)
        upgraded.append(upgraded_email)
    return upgraded


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalize uppercase words and repeated exclamation marks in every email."
    )
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "emails.json")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "data" / "upgraded_emails.json"
    )
    args = parser.parse_args()

    emails = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(emails, list):
        raise ValueError("Input JSON must contain a list of email records.")

    upgraded = upgrade_emails(emails)
    args.output.write_text(
        json.dumps(upgraded, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Zapisano {len(upgraded)} maili do {args.output}")


if __name__ == "__main__":
    main()
