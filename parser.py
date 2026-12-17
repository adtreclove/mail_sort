import re
from bs4 import BeautifulSoup

PATTERNS = {
    "stoerungsgrund": re.compile(r"Störungsgrund\s*:\s*(.+)", re.IGNORECASE),
    "ticketnummer": re.compile(r"Ticketnummer\s*:\s*(.+)", re.IGNORECASE),
    "datum": re.compile(r"Datum\s*:\s*(.+)", re.IGNORECASE),
    "kundennummer": re.compile(r"Kundennummer\s*:\s*(.+)", re.IGNORECASE),
}


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text("\n")


def extract_fields(body: str) -> dict:
    result = {
        "stoerungsgrund": None,
        "ticketnummer": None,
        "datum": None,
        "kundennummer": None,
    }

    for field, pattern in PATTERNS.items():
        match = pattern.search(body)
        if match:
            result[field] = match.group(1).strip()

    return result
