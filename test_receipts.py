import csv
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import receipts as R

HERE = Path(__file__).parent
WANT = {
    "scan0001.pdf": (date(2026, 12, 3), "Nordlicht Hosting GmbH", 24.90, "EUR", 3.98, "NH-2026-1183"),
    "invoice (4).pdf": (date(2026, 11, 14), "Paper Lantern Studio Ltd", 1380.00, "GBP", 230.00, "PLS/0412"),
    "receipt-778.pdf": (date(2026, 12, 9), "Bluejay Coffee Roasters", 40.21, "USD", 2.71, "55120"),
    "kuitti_2611.pdf": (date(2026, 11, 26), "Pyöräpaja Lehto Oy", 54.90, "EUR", 11.16, "20418"),
    "facture.pdf": (date(2026, 10, 2), "Atelier Mirabelle SARL", 1248.00, "EUR", 208.00, "F-0098"),
    "order-confirmation.pdf": (date(2026, 11, 30), "papercranes", 12.99, "USD", 0.99, "112-5521"),
    "05-06.pdf": (date(2026, 6, 5), "Quarry Tools Inc", 99.00, "USD", None, "90871"),
}

def test_samples():
    for name, want in WANT.items():
        r = R.read(HERE / "samples" / name, [])
        assert (r.day, r.seller, r.total, r.currency, r.vat, r.number) == want, (name, r)

def test_month_first():
    assert R.read(HERE / "samples/05-06.pdf", [], us=True).day == date(2026, 5, 6)
    assert R.read(HERE / "samples/05-06.pdf", []).check, "it has to say that it isn't sure"

def test_numbers():
    for s, n in {"1,234.50": 1234.5, "1.234,50": 1234.5, "1 234,50": 1234.5, "1'234.50": 1234.5, "24,90": 24.9, "24.90": 24.9, "1,234": 1234, "12.345.678,90": 12345678.9}.items():
        assert R.number(s) == n, s

def test_money_in_lines():
    m = lambda s: R.moneys(s)
    assert m("Total 1.248,00 €") == [(1248.0, "EUR")]
    assert m("€ 5") == [(5.0, "EUR")]
    assert m("Total 3 items") == []
    assert m("VAT 25.5 %") == [] and m("ALV 25,5%") == []
    assert m("Refund -12.00 USD") == [(-12.0, "USD")]
    assert m("Call 040 123 4567") == []

def test_dates():
    d = lambda s, us=False: [x[0].isoformat() for x in R.dates(s, us)]
    assert d("3. Dezember 2026") == d("3 joulukuuta 2026") == d("December 3rd, 2026") == d("3 de diciembre de 2026") == d("2026-12-03") == d("3.12.26") == ["2026-12-03"]
    assert d("31/12/2026") == d("12/31/2026") == ["2026-12-31"]
    assert d("99.99.2026") == [] and d("Version 1.2.3") == []

def test_rules_win():
    assert R.read(HERE / "samples/scan0001.pdf", [{"find": "nordlicht", "name": "Hosting"}]).seller == "Hosting"

def test_whole_run():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        run = lambda *a: subprocess.run([sys.executable, str(HERE / "receipts.py"), str(HERE / "samples"), "--out", str(t / "out"), *a], capture_output=True, text=True)
        r = run()
        assert "Nothing was changed" in r.stdout and not (t / "out").exists(), r
        r = run("--go")
        assert r.returncode == 0 and "2 to check" in r.stdout, r
        files = {p.relative_to(t / "out").as_posix() for p in (t / "out").rglob("*.pdf")}
        assert "2026/12/2026-12-03 Nordlicht Hosting GmbH 24.90 EUR.pdf" in files and "to check/photo.pdf" in files and len(files) == 9
        rows = list(csv.DictReader((t / "out/receipts.csv").open(encoding="utf-8-sig")))
        assert len(rows) == 9 and [x["date"] for x in rows if x["date"]] == sorted(x["date"] for x in rows if x["date"])
        assert "9 already there" in run("--go").stdout  # a second run does nothing twice
        # the same bill as another file: kept, with a number behind it and a word in the list
        (t / "in").mkdir()
        (t / "in/copy.pdf").write_bytes((HERE / "samples/scan0001.pdf").read_bytes() + b"\n")
        r = subprocess.run([sys.executable, str(HERE / "receipts.py"), str(t / "in"), "--out", str(t / "out"), "--go", "--move"], capture_output=True, text=True)
        assert "there already" in r.stdout and not (t / "in/copy.pdf").exists() and (t / "out/2026/12/2026-12-03 Nordlicht Hosting GmbH 24.90 EUR (2).pdf").exists(), r

def test_semicolon():
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([sys.executable, str(HERE / "receipts.py"), str(HERE / "samples"), "--out", t, "--go", "--semicolon"], check=True, capture_output=True)
        assert ";24,90;EUR;" in Path(t, "receipts.csv").read_text("utf-8-sig")

def test_broken_file():
    with tempfile.TemporaryDirectory() as t:
        Path(t, "x.pdf").write_bytes(b"%PDF-1.4 this is no pdf")
        assert "can't be opened" in R.read(Path(t, "x.pdf"), []).check[0]

def test_a_formula_stays_a_text():
    with tempfile.TemporaryDirectory() as t:
        rules = Path(t, "rules.json")
        rules.write_text(json.dumps([{"find": "nordlicht", "name": "=1+1"}]))
        subprocess.run([sys.executable, str(HERE / "receipts.py"), str(HERE / "samples"), "--out", t + "/o", "--go", "--rules", str(rules)], check=True, capture_output=True)
        assert ",'=1+1," in Path(t, "o/receipts.csv").read_text("utf-8-sig")

if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
            print("ok  ", k)
    print(n, "tests passed")
