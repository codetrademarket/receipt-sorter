"""Makes the invented receipts in samples/. Only needed if you want to change them (pip install reportlab)."""
from pathlib import Path
from reportlab.lib.pagesizes import A5
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent / "samples"
def page(name, title, rows, foot=()):
    c = canvas.Canvas(str(OUT / name), pagesize=A5, invariant=1)
    w, h = A5
    y = h - 48
    for i, l in enumerate(title):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 15 if i == 0 else 9)
        c.drawString(36, y, l)
        y -= 20 if i == 0 else 13
    y -= 14
    for l, r in rows:
        bold = l.startswith("*")
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 11 if bold else 9.5)
        c.drawString(36, y, l.lstrip("*"))
        c.drawRightString(w - 36, y, r)
        c.setLineWidth(0.3)
        c.setStrokeGray(0.8)
        c.line(36, y - 5, w - 36, y - 5)
        y -= 20
    c.setFont("Helvetica", 8)
    for i, l in enumerate(foot):
        c.drawString(36, 48 - i * 11, l)
    c.save()

OUT.mkdir(exist_ok=True)
page("scan0001.pdf", ["Nordlicht Hosting GmbH", "Hafenweg 12, 20457 Hamburg", "Rechnung Nr. NH-2026-1183", "Rechnungsdatum: 03.12.2026", "Fällig am 17.12.2026"], [("Webspace S, Dezember", "20,92 €"), ("Zwischensumme", "20,92 €"), ("MwSt. 19 %", "3,98 €"), ("*Gesamtbetrag", "24,90 €")], ["USt-IdNr. DE000000000"])
page("invoice (4).pdf", ["INVOICE", "Paper Lantern Studio Ltd", "18 Mill Lane, Leeds", "Invoice number: PLS/0412", "Date: 14 November 2026", "Due date: 14 December 2026"], [("Icon set, 40 pieces", "£1,150.00"), ("Subtotal", "£1,150.00"), ("VAT (20%)", "£230.00"), ("*Amount due", "£1,380.00")], ["Company no. 00000000"])
page("receipt-778.pdf", ["Receipt", "Bluejay Coffee Roasters", "Order #55120", "December 9, 2026"], [("House blend 1 kg", "$31.00"), ("Shipping", "$6.50"), ("Tax", "$2.71"), ("*Total", "$40.21")], ["Thank you for your order"])
page("kuitti_2611.pdf", ["Pyöräpaja Lehto Oy", "Kuitti 20418", "26.11.2026 klo 16.42"], [("Ketju 11-v", "39,90"), ("Asennus", "15,00"), ("ALV 25,5 %", "11,16"), ("*Yhteensä", "54,90 EUR")], ["Y-tunnus 0000000-0"])
page("facture.pdf", ["Atelier Mirabelle SARL", "Facture n° F-0098", "Date de facture : 2 octobre 2026", "Date d'échéance : 1 novembre 2026"], [("Affiches, 200 ex.", "1 040,00 €"), ("Total HT", "1 040,00 €"), ("TVA 20 %", "208,00 €"), ("*Total TTC", "1 248,00 €")])
page("order-confirmation.pdf", ["Order Confirmation", "Thanks for your purchase!", "Order number: 112-5521", "Order date: Nov 30, 2026", "www.papercranes.example"], [("Washi tape set (2)", "12.00 USD"), ("Total before tax:", "12.00 USD"), ("Estimated tax:", "0.99 USD"), ("*Order total:", "12.99 USD")])
page("05-06.pdf", ["Quarry Tools Inc.", "Invoice 90871", "Invoice date 05/06/2026"], [("Annual licence", "$99.00"), ("*Total paid", "$99.00")])
page("note.pdf", ["Meeting notes", "What we want to do next spring, and who brings the cake.", "No numbers in here at all."], [])
c = canvas.Canvas(str(OUT / "photo.pdf"), pagesize=A5, invariant=1)
c.rect(60, 100, 300, 400, fill=1)
c.save()
print(len(list(OUT.glob("*.pdf"))), "samples")
