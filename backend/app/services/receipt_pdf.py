"""
Generates a printable payment receipt as a PDF.

Layout is a half-A4 slip (roughly 5.8in x 8.3in) rather than a full page --
matches how small lenders hand over a compact paper receipt, and prints
two-up on a full sheet if desired. Contains everything from the spec:
company name, receipt number, customer, loan, amount, balance, signature
line, and date.
"""
from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_CENTER, TA_RIGHT

from ..config import settings
from .. import models
from .interest_engine import compute_loan_balance


LEDGER_GREEN = colors.HexColor("#1F4E3D")
BRASS = colors.HexColor("#A9762F")
INK = colors.HexColor("#241F1A")
INK_SOFT = colors.HexColor("#5C5344")
PAPER_LINE = colors.HexColor("#D8CBAA")


def _wrapped(text, style):
    p = Paragraph(text, style)
    return p


def generate_receipt_pdf(payment: models.Payment, loan: models.Loan, customer: models.Customer) -> Path:
    """
    Renders the receipt to receipts/<receipt_number>.pdf and returns the path.
    Regenerates every time it's requested, so it always reflects current data
    (e.g. if the payment was reversed after being printed once).
    """
    settings.receipts_dir.mkdir(parents=True, exist_ok=True)
    out_path = settings.receipts_dir / f"{payment.receipt_number}.pdf"

    width, height = A5
    c = canvas.Canvas(str(out_path), pagesize=A5)

    margin = 14 * mm
    x0, x1 = margin, width - margin
    y = height - margin

    # ---- Header ----
    c.setFillColor(LEDGER_GREEN)
    c.rect(0, height - 22 * mm, width, 22 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(x0, height - 12 * mm, settings.business_name)
    c.setFont("Helvetica", 8)
    contact_line = " · ".join(filter(None, [settings.business_phone, settings.business_address]))
    if contact_line:
        c.drawString(x0, height - 18 * mm, contact_line)

    c.setFillColor(BRASS)
    c.setFont("Helvetica-Bold", 9)
    c.drawRightString(x1, height - 12 * mm, "PAYMENT RECEIPT")
    c.setFillColor(colors.white)
    c.setFont("Helvetica", 8)
    c.drawRightString(x1, height - 18 * mm, payment.receipt_number)

    y = height - 30 * mm

    # ---- Reversed watermark stamp, if applicable ----
    if payment.is_reversed:
        c.saveState()
        c.setFillColor(colors.HexColor("#A23E34"))
        c.setFont("Helvetica-Bold", 40)
        c.translate(width / 2, height / 2)
        c.rotate(28)
        c.setFillAlpha(0.18)
        c.drawCentredString(0, 0, "REVERSED")
        c.restoreState()

    def row(label, value, y, bold_value=False, color=INK):
        c.setFillColor(INK_SOFT)
        c.setFont("Helvetica", 8)
        c.drawString(x0, y, label.upper())
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if bold_value else "Helvetica", 10)
        c.drawRightString(x1, y, value)
        return y - 6.5 * mm

    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x0, y, "Received From")
    y -= 6 * mm

    y = row("Customer", f"{customer.name} ({customer.customer_code})", y)
    y = row("Phone", customer.phone or "—", y)
    y = row("Village", customer.village or "—", y)

    y -= 2 * mm
    c.setStrokeColor(PAPER_LINE)
    c.line(x0, y, x1, y)
    y -= 6 * mm

    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x0, y, "Loan Details")
    y -= 6 * mm

    y = row("Loan Number", loan.loan_number, y)
    y = row("Loan Date", loan.loan_date.strftime("%d %b %Y"), y)
    y = row("Payment Date", payment.payment_date.strftime("%d %b %Y"), y)
    y = row("Payment Mode", payment.payment_mode.value.replace("_", " ").title(), y)
    if payment.collector:
        y = row("Collected By", payment.collector, y)

    y -= 2 * mm
    c.line(x0, y, x1, y)
    y -= 8 * mm

    # ---- Amount breakdown ----
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x0, y, "Amount Breakdown")
    y -= 7 * mm

    y = row("Principal component", f"Rs. {payment.principal_component:,.2f}", y)
    y = row("Interest component", f"Rs. {payment.interest_component:,.2f}", y)
    if payment.penalty_component > 0:
        y = row("Penalty component", f"Rs. {payment.penalty_component:,.2f}", y, color=colors.HexColor("#A23E34"))

    y -= 6 * mm
    c.setFillColor(LEDGER_GREEN)
    c.rect(x0, y - 2 * mm, x1 - x0, 12 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x0 + 3 * mm, y + 3.5 * mm, "TOTAL PAID")
    c.setFont("Helvetica-Bold", 14)
    c.drawRightString(x1 - 3 * mm, y + 2.5 * mm, f"Rs. {payment.amount:,.2f}")
    y -= 18 * mm

    # ---- Outstanding balance after this payment ----
    payments_so_far = [
        {"amount": p.amount, "is_reversed": p.is_reversed}
        for p in loan.payments
        if p.payment_date <= payment.payment_date
    ]
    balance = compute_loan_balance(
        principal=loan.principal,
        interest_type=loan.interest_type.value,
        annual_rate_percent=loan.interest_rate,
        loan_date=loan.loan_date,
        due_date=loan.due_date,
        compound_period_months=loan.compound_period_months,
        penalty_rate_percent=loan.penalty_rate_percent,
        payments=payments_so_far,
        as_of=payment.payment_date,
    )

    c.setFillColor(INK_SOFT)
    c.setFont("Helvetica", 8)
    c.drawString(x0, y, "OUTSTANDING BALANCE AFTER THIS PAYMENT")
    c.setFillColor(BRASS)
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(x1, y, f"Rs. {balance.outstanding_total:,.2f}")
    y -= 14 * mm

    # ---- Signature ----
    c.setStrokeColor(PAPER_LINE)
    sig_y = margin + 14 * mm
    c.line(x0, sig_y, x0 + 55 * mm, sig_y)
    c.setFillColor(INK_SOFT)
    c.setFont("Helvetica", 7)
    c.drawString(x0, sig_y - 4 * mm, "Authorized Signature")

    c.setFont("Helvetica", 7)
    c.drawRightString(x1, sig_y - 4 * mm, f"Generated {date.today().strftime('%d %b %Y')}")

    # ---- Footer ----
    c.setFillColor(INK_SOFT)
    c.setFont("Helvetica-Oblique", 6.5)
    c.drawCentredString(width / 2, margin - 4 * mm, "This is a computer-generated receipt.")

    c.showPage()
    c.save()
    return out_path
