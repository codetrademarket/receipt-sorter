#!/usr/bin/env python3
"""
receipts: puts a pile of PDF receipts and invoices in order.

    python receipts.py ~/Downloads                 shows what it would do. Changes nothing
    python receipts.py ~/Downloads --go            copies them into ./receipts and writes the list
    python receipts.py ~/Downloads --go --move     moves them instead of copying

You get  receipts/2026/12/2026-12-03 Nordlicht Hosting 24.90 EUR.pdf  and a list,
receipts/receipts.csv, that opens in Excel, Numbers and Google Sheets.

It reads the text in the PDF on your own computer. Nothing is sent anywhere. What it isn't
sure about goes into the folder "to check", with the reason in the list. It never deletes
and never writes over a file.

Needs Python 3.9 and one package:  pip install pypdf

Copyright (c) 2026 codetrademarket. MIT licence: use it, change it, build on it.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    sys.exit("receipts needs one package:  pip install pypdf")
logging.getLogger("pypdf").setLevel(logging.ERROR)

MONTHS = {}
for row in """jan january januar janvier janv enero ene tammikuuta tammikuu januari
feb february februar février fevrier févr febrero helmikuuta helmikuu februari
mar march märz maerz mär mars marzo maaliskuuta maaliskuu
apr april avril avr abril abr huhtikuuta huhtikuu
may mai mayo toukokuuta toukokuu maj
jun june juni juin junio kesäkuuta kesäkuu
jul july juli juillet juil julio heinäkuuta heinäkuu
aug august août aout agosto ago elokuuta elokuu augusti
sep sept september septembre septiembre syyskuuta syyskuu
oct october okt oktober octobre octubre lokakuuta lokakuu
nov november novembre noviembre marraskuuta marraskuu
dec december dez dezember décembre decembre déc diciembre dic joulukuuta joulukuu""".split("\n"):
    n = len(set(MONTHS.values())) + 1
    for word in row.split():
        MONTHS[word] = n

CURRENCY = {"€": "EUR", "eur": "EUR", "euro": "EUR", "euros": "EUR", "£": "GBP", "gbp": "GBP", "us$": "USD", "$": "USD", "usd": "USD", "chf": "CHF", "sek": "SEK", "nok": "NOK", "dkk": "DKK", "kr": "SEK", "pln": "PLN", "zł": "PLN", "cad": "CAD", "ca$": "CAD", "aud": "AUD", "a$": "AUD", "jpy": "JPY", "¥": "JPY", "inr": "INR", "₹": "INR"}
MONEY = r"(?:(?P<before>US\$|CA\$|A\$|€|£|\$|¥|₹|\b(?:EUR|GBP|USD|CHF|SEK|NOK|DKK|PLN|CAD|AUD|JPY|INR)\b)\s*)?(?P<sign>-|−)?\s*(?<![\d.,])(?P<n>\d{1,3}(?:[.,'’ \u00a0\u202f]\d{3})+(?:[.,]\d{2})?|\d+(?:[.,]\d{2})|(?<=[€£$¥₹]\s)\d+|(?<=[€£$¥₹])\d+)(?![\d%]|[.,]\d)(?:\s*(?P<after>€|£|\$|zł|\b(?:EUR|euros?|GBP|USD|CHF|SEK|NOK|DKK|kr|PLN|CAD|AUD|JPY|INR)\b))?"
MONEY = re.compile(MONEY, re.I)
# the words in front of the number that was paid, best ones first
TOTAL = [
    r"grand total|total (?:amount )?(?:due|paid|charged|payable)|amount (?:due|paid|charged|payable)|balance due|total incl|gesamtbetrag|rechnungsbetrag|zu zahlen|zahlbetrag|endbetrag|brutto(?:betrag|summe)?|total ttc|net à payer|montant (?:total|dû|payé)|importe total|total a pagar|maksettava|loppusumma|yhteensä maksettava|att betala|summa att betala|totalbelopp",
    r"\btotal\b|gesamt|summe|yhteensä|totalt|\bsumma\b",
]
NOT_TOTAL = re.compile(r"sub\s?-?total|zwischensumme|sous-total|välisumma|delsumma|total (?:ht|excl|net|tax|vat|items|savings|discount|hours|qty)|netto|excluding|excl\.|before tax|you saved|veroton", re.I)
VAT = re.compile(r"\b(?:vat|tax|mwst|ust|umsatzsteuer|mehrwertsteuer|tva|iva|alv|moms|gst)\b", re.I)
DATE_WORD = re.compile(r"invoice date|date of (?:issue|invoice|purchase)|issued|receipt date|date paid|paid on|order date|rechnungsdatum|ausstellungsdatum|\bdatum\b|date de (?:facture|facturation)|date d['’]émission|fecha(?: de (?:factura|emisión))?|laskun päivä(?:ys|määrä)|päiväys|päivämäärä|\bpvm\b|fakturadatum|\bdate\b", re.I)
NOT_DATE = re.compile(r"due|fällig|zahlbar|period|leistungszeit|échéance|vencimiento|eräpäivä|förfall|expires?|valid|delivery|birth|until|next|renews?", re.I)
NUMBER = re.compile(r"(?:invoice|receipt|order|rechnungs?|beleg|facture|factura|lasku(?:n)?|kuitti|faktura|bestell)[\s-]*(?:no|nr|number|nummer|numero|núm|numéro|n°|#|id|numer)?\.?\s*[:#]?\s*(?P<n>(?=[\w/-]*\d)[A-Z0-9][\w/-]{2,24})", re.I)
# short ones only in the way firms write them: "1 kg" of coffee is no company
FIRM = re.compile(r"(?<!\d )(?<!\d)\b(?:G?mbH(?: & Co\.? KG)?|GmbH|UG|AG|KG|OHG|e\.?K\.?|Ltd\.?|LTD\.?|Limited|LLC|Inc\.?|INC\.?|Corp\.?|PLC|plc|Oyj?|OYJ?|AB|ApS|A/S|AS|B\.?V\.?|N\.?V\.?|S\.?A\.?R\.?L\.?|Sarl|SAS|S\.?L\.?|S\.?R\.?L\.?|S\.r\.l\.|S\.?p\.?A\.?|Pty)(?=$|[\s,.;|])")
DULL = re.compile(r"!$|^(?:tax |credit )?(?:note|thanks|vielen dank|danke|merci|gracias|kiitos|tack|booking|payment|invoice|receipt|rechnung|quittung|beleg|facture|reçu|factura|recibo|lasku|kuitti|faktura|kvitto|bill(?:ed)? to|bill to|ship to|sold to|customer|page|seite|copy|original|thank|your (?:order|receipt|invoice)|order|date|datum|paid|hello|dear|from|to)\b", re.I)


def number(s: str) -> float:
    """1,234.50  1.234,50  1 234,50  1'234.50  24,90  1,234"""
    s = re.sub(r"[\s'’\u00a0\u202f]", "", s)
    last = max(s.rfind("."), s.rfind(","))
    if last >= 0 and len(s) - last - 1 == 2:
        return float(re.sub(r"[.,]", "", s[:last]) + "." + s[last + 1 :])
    return float(re.sub(r"[.,]", "", s))


def dates(line: str, us: bool) -> list[tuple[date, bool]]:
    """Every date in a line, and whether day and month could be the other way round."""
    out = []
    def add(y, m, d, unsure=False):
        try:
            y = int(y) + (2000 if int(y) < 100 else 0)
            if 2000 <= y <= 2099:
                out.append((date(y, int(m), int(d)), unsure))
        except ValueError:
            pass
    for m in re.finditer(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b", line):
        add(*m.groups())
    for m in re.finditer(r"(?<![\d.])(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4}|\d{2})\b(?!\.\d)", line):
        add(m[3], m[2], m[1])
    for m in re.finditer(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d{2})\b", line):
        a, b = int(m[1]), int(m[2])
        both = a <= 12 and b <= 12 and a != b
        first_is_month = us if both else b > 12
        add(m[3], *((a, b) if first_is_month else (b, a)), both)
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th|\.)?\s+(?:de\s+)?([^\W\d_]{3,12})\.?,?\s+(?:de\s+)?(\d{4})\b", line):
        if m[2].lower() in MONTHS:
            add(m[3], MONTHS[m[2].lower()], m[1])
    for m in re.finditer(r"\b([^\W\d_]{3,12})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", line):
        if m[1].lower() in MONTHS:
            add(m[3], MONTHS[m[1].lower()], m[2])
    return out


@dataclass
class Receipt:
    file: Path
    day: date | None = None
    seller: str = ""
    total: float | None = None
    currency: str = ""
    vat: float | None = None
    number: str = ""
    check: list[str] = field(default_factory=list)
    to: Path | None = None


def moneys(line: str) -> list[tuple[float, str]]:
    out = []
    for m in MONEY.finditer(line):
        unit = CURRENCY.get((m["before"] or m["after"] or "").lower(), "")
        if not unit and not re.search(r"[.,]\d{2}$", m["n"]):
            continue  # "Total 3" is three things, not a price
        out.append((number(m["n"]) * (-1 if m["sign"] else 1), unit))
    return out


def read(file: Path, rules: list[dict], us: bool = False) -> Receipt:
    r = Receipt(file)
    try:
        pages = PdfReader(file).pages
        text = "\n".join((p.extract_text() or "") for p in list(pages[:3]) + list(pages[3:][-1:]))
    except Exception as e:  # a broken or locked file is a line in the list, not the end of the run
        r.check.append("can't be opened" + (": it has a password" if "crypt" in str(e).lower() or "password" in str(e).lower() else ""))
        return r
    lines = [re.sub(r"[ \t\u00a0\u202f]+", " ", unicodedata.normalize("NFC", l)).strip() for l in text.split("\n")]
    lines = [l for l in lines if l]
    if len(" ".join(lines)) < 25:
        r.check.append("a picture without text (a scan). Run it through OCR first")
        return r

    # the date: next to a word for it, or else the first one that isn't a deadline
    best = None
    for i, l in enumerate(lines):
        for d, unsure in dates(l, us):
            before = l + (" " + lines[i - 1] if i and not DATE_WORD.search(l) else "")
            rank = 0 if DATE_WORD.search(l) and not NOT_DATE.search(l) else 1 if DATE_WORD.search(before) and not NOT_DATE.search(before) else 2 if not NOT_DATE.search(before) else 3
            if best is None or rank < best[0]:
                best = (rank, d, unsure)
    if best:
        r.day = best[1]
        if best[2]:
            r.check.append("day and month could be swapped" + ("" if us else " (use --us for month first)"))
        if best[1] > date.today():
            r.check.append("the date is in the future")
    else:
        r.check.append("no date found")

    # in many PDFs the number at the right edge is a line of its own
    beside = lambda i: moneys(lines[i + 1]) if i + 1 < len(lines) and len(lines[i + 1]) < 30 else []
    # the total: the best word for it, and of those the biggest number
    for words in TOTAL:
        found = []
        for i, l in enumerate(lines):
            m = re.search(words, l, re.I)
            if not m or NOT_TOTAL.search(l):
                continue
            found += moneys(l[m.start() :]) or moneys(l) or beside(i)
        if found:
            r.total, r.currency = max(found, key=lambda x: (abs(x[0]), bool(x[1])))
            break
    everything = [m for l in lines for m in moneys(l)]
    if r.total is None:
        r.check.append("no total found")
        if everything:
            r.total, r.currency = max(everything, key=lambda x: x[0])
            r.check[-1] += ", this is the biggest number"
    if not r.currency:
        units = [u for _, u in everything if u]
        r.currency = max(set(units), key=units.count) if units else ""
        if r.total is not None and not r.currency:
            r.check.append("no currency found")
    tax = [m[0] for i, l in enumerate(lines) if VAT.search(l) and not re.search(r"total (?:incl|amount)|\b(?:id|reg|number|nr|no)\b|ust-?id", l, re.I) for m in (moneys(l) or beside(i))[-1:]]
    tax = [t for t in tax if r.total and 0 < t < abs(r.total) * 0.35]
    r.vat = round(max(tax), 2) if tax else None
    m = next((m for l in lines for m in [NUMBER.search(l)] if m and not dates(m["n"], us)), None)
    r.number = m["n"] if m else ""

    # who sent it: your own rules first, then a line with a legal form, then the first real line
    whole = "\n".join(lines)
    for rule in rules:
        if re.search(rule["find"], whole, re.I):
            r.seller = rule["name"]
            break
    else:
        head = [l for l in lines[:14] if re.search(r"[^\W\d_]{2}", l) and not DULL.search(l) and not dates(l, us) and not moneys(l) and "@" not in l]
        end = next((i for i, l in enumerate(lines[:14]) if re.search(r"^(?:bill(?:ed)?|ship|sold) to|^customer|^kunde|^asiakas|^client", l, re.I)), 14)
        web = re.search(r"\b(?:www\.|https?://(?:www\.)?)([\w-]{3,40})\.\w{2,}", whole, re.I)
        firms = [l for l in lines[:end] if FIRM.search(l) and not DULL.search(l)] or [l for l in lines[-8:] if FIRM.search(l)]
        pick = (firms or ([web[1]] if web else []) or head or [""])[0]
        m = FIRM.search(pick)
        pick = pick[: m.end()] if m and m.start() > 2 else pick
        r.seller = re.split(r"\s[|·•–—]\s|,\s|\s{2,}", pick)[0].strip(" .:-")[:48]
        if not r.seller:
            r.check.append("no seller found")
    return r


def safe(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", s)).strip(" .")


def place(r: Receipt, out: Path) -> Path:
    if r.day is None or r.total is None or not r.seller or any("can't" in c or "picture" in c or "biggest" in c for c in r.check):
        return out / "to check" / safe(r.file.name)
    return out / f"{r.day:%Y}" / f"{r.day:%m}" / (safe(f"{r.day:%Y-%m-%d} {r.seller} {r.total:.2f} {r.currency}") + ".pdf")


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


HEAD = ["date", "seller", "total", "currency", "vat", "number", "file", "was", "check", "id"]


def main() -> int:
    a = argparse.ArgumentParser(prog="receipts", description="Puts a pile of PDF receipts and invoices in order. Without --go it only shows what it would do.")
    a.add_argument("folder", type=Path)
    a.add_argument("--out", type=Path, default=Path("receipts"), help="where they go (default: ./receipts)")
    a.add_argument("--go", action="store_true", help="do it")
    a.add_argument("--move", action="store_true", help="move the files instead of copying them")
    a.add_argument("--us", action="store_true", help="03/04/2026 is March 4th")
    a.add_argument("--rules", type=Path, help='your own names: [{"find": "nordlicht", "name": "Nordlicht Hosting"}]')
    a.add_argument("--semicolon", action="store_true", help="for an Excel that wants ; and 24,90 (much of Europe)")
    o = a.parse_args()
    if not o.folder.is_dir():
        sys.exit(f"receipts: there is no folder {o.folder}")
    rules = json.loads(o.rules.read_text("utf-8")) if o.rules else []
    book = o.out / "receipts.csv"
    rows: list[dict] = []
    if book.exists():
        with book.open(encoding="utf-8-sig", newline="") as f:
            sep = ";" if ";" in f.readline() else ","
            f.seek(0)
            rows = list(csv.DictReader(f, delimiter=sep))
        o.semicolon = sep == ";"
    known = {r["id"] for r in rows}
    inside = o.out.resolve()
    todo = [p for p in sorted(o.folder.rglob("*")) if p.suffix.lower() == ".pdf" and p.is_file() and inside not in p.resolve().parents]
    new, twice, taken = [], 0, set()
    for p in todo:
        id_ = digest(p)[:16]
        if id_ in known:
            twice += 1
            continue
        known.add(id_)
        r = read(p, rules, o.us)
        to = place(r, o.out)
        n = 2
        while to in taken or to.exists():
            to = to.with_name(re.sub(r"(?: \(\d+\))?\.pdf$", f" ({n}).pdf", to.name, flags=re.I))
            n += 1
        if n > 2 and "to check" not in to.parts:
            r.check.append("the same seller, day and total is there already")
        taken.add(to)
        r.to = to
        new.append((r, id_))
    show = lambda r: f"{str(r.day or '?'):<12}{r.seller[:28] or '?':<30}{'?' if r.total is None else format(r.total, '.2f'):>10} {r.currency:<4} {'  ! ' + '; '.join(r.check) if r.check else ''}"
    for r, _ in new:
        print(show(r))
    comma = lambda x: "" if x is None else (f"{x:.2f}".replace(".", ",") if o.semicolon else f"{x:.2f}")
    if o.go and new:
        for r, id_ in new:
            r.to.parent.mkdir(parents=True, exist_ok=True)
            (shutil.move if o.move else shutil.copy2)(str(r.file), str(r.to))
            rows.append(dict(zip(HEAD, [r.day or "", r.seller, comma(r.total), r.currency, comma(r.vat), r.number, r.to.relative_to(o.out).as_posix(), r.file.name, "; ".join(r.check), id_])))
        rows.sort(key=lambda x: str(x["date"]) or "9")
        tmp = book.with_suffix(".new")
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, HEAD, delimiter=";" if o.semicolon else ",")
            w.writeheader()
            # a cell that starts with = + - @ is a formula to Excel, and names in receipts come from strangers
            w.writerows({k: ("'" + str(v) if k in ("seller", "number", "was", "file") and str(v)[:1] in "=+-@" and str(v) else v) for k, v in row.items()} for row in rows)
        tmp.replace(book)
    sums: dict[str, float] = {}
    for r, _ in new:
        if r.total is not None and r.to and "to check" not in r.to.parts:
            sums[r.currency] = sums.get(r.currency, 0) + r.total
    look = sum("to check" in r.to.parts for r, _ in new)
    print(f"\n{len(new)} new" + (f", {twice} already there" if twice else "") + (f", {look} to check by hand" if look else "") + ("" if not sums else ". " + ", ".join(f"{v:.2f} {k}" for k, v in sorted(sums.items()))))
    print(f"Done. The list is {book}" if o.go and new else "Nothing was changed. Add --go to do it." if new else "Nothing to do.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
