# Receipt Sorter

![A pile of PDF invoices on the left, and on the right the same ones in folders by year and month with clear names](docs/picture.jpg)

You download invoices all year, and in January they are called `scan0001.pdf`, `invoice (4).pdf`
and `document.pdf`. This reads them, gives them a name that says what they are, puts them into
folders by month and writes a list you can open in Excel or hand to whoever does your books.

```
$ python receipts.py samples
2026-06-05  Quarry Tools Inc                   99.00 USD    ! day and month could be swapped (use --us for month first)
2026-10-02  Atelier Mirabelle SARL           1248.00 EUR
2026-11-14  Paper Lantern Studio Ltd         1380.00 GBP
2026-11-26  Pyöräpaja Lehto Oy                 54.90 EUR
2026-12-03  Nordlicht Hosting GmbH             24.90 EUR
...
Nothing was changed. Add --go to do it.
```

With `--go` you get `receipts/2026/12/2026-12-03 Nordlicht Hosting GmbH 24.90 EUR.pdf` and
`receipts/receipts.csv` with date, seller, total, currency, VAT and invoice number.

## Start

```
pip install pypdf
python receipts.py samples            the invented ones that come with it
python receipts.py ~/Downloads        yours: shows what it would do, changes nothing
python receipts.py ~/Downloads --go   copies them. Add --move if the old ones should go
```

Python 3.9 or newer, on Windows, Mac and Linux.

## Good to know

- Your files stay on your computer. It uses no network and no AI service.
- It never deletes a file and never writes over one. Run it as often as you like: what it has
  seen before is left out.
- It reads English, German, French, Spanish, Finnish and Swedish bills.
- What it isn't sure about goes into the folder `to check`, and the list says why.
- `--semicolon` writes the list for an Excel that wants `24,90`. `--us` reads 03/04/2026 as
  March 4th.

Names the way you like them, in a file `rules.json`, used with `--rules rules.json`:

```json
[{ "find": "nordlicht", "name": "Hosting" }, { "find": "northline|rail", "name": "Train" }]
```

## What it can't do

Read a photo or a scan. Those have no text in them until an OCR program has been over them, and
they land in `to check`. And it can be wrong about a bill with an unusual layout, so look over the
list before it goes to a tax office.

`python test_receipts.py` runs the tests. All names in `samples` are invented. MIT licence, see [LICENSE](LICENSE).

## Also on the market

[![Get it on codetrademarket](https://codetrademarket.com/badge.svg)](https://codetrademarket.com/listing/b3ab4e86-9158-46f0-b6fe-546e9a33c062)

The same thing as one download, and the place for a question that isn't a bug. Made by
[codetrademarket](https://codetrademarket.com), where people sell and [swap code](https://codetrademarket.com/swap).

An AI helped to make this. What was tried, and what wasn't, stands above.
