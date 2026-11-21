"""Indian GST helpers for F9 (pure functions, no I/O): GSTIN checksum, state codes,
CGST/SGST vs IGST split, financial-year invoice numbers and amounts in Indian words.

Not tax advice: rules change by notification; verify on https://www.gst.gov.in/ and
https://cbic-gst.gov.in/ (spec: docs/professional/business-owner.md section 5).
"""

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

SupplyType = Literal["intra", "inter", "export_lut"]

GSTIN_PATTERN = r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$"
_GSTIN_RE = re.compile(GSTIN_PATTERN)
_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CENT = Decimal("0.01")

# GST state / UT codes (first two digits of a GSTIN).
STATES: dict[str, str] = {
    "01": "Jammu and Kashmir",
    "02": "Himachal Pradesh",
    "03": "Punjab",
    "04": "Chandigarh",
    "05": "Uttarakhand",
    "06": "Haryana",
    "07": "Delhi",
    "08": "Rajasthan",
    "09": "Uttar Pradesh",
    "10": "Bihar",
    "11": "Sikkim",
    "12": "Arunachal Pradesh",
    "13": "Nagaland",
    "14": "Manipur",
    "15": "Mizoram",
    "16": "Tripura",
    "17": "Meghalaya",
    "18": "Assam",
    "19": "West Bengal",
    "20": "Jharkhand",
    "21": "Odisha",
    "22": "Chhattisgarh",
    "23": "Madhya Pradesh",
    "24": "Gujarat",
    "25": "Daman and Diu",
    "26": "Dadra and Nagar Haveli and Daman and Diu",
    "27": "Maharashtra",
    "29": "Karnataka",
    "30": "Goa",
    "31": "Lakshadweep",
    "32": "Kerala",
    "33": "Tamil Nadu",
    "34": "Puducherry",
    "35": "Andaman and Nicobar Islands",
    "36": "Telangana",
    "37": "Andhra Pradesh",
    "38": "Ladakh",
    "97": "Other Territory",
}


def money(value: Decimal) -> Decimal:
    """Round half-up to 2 places (₹0.005 -> ₹0.01)."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def gstin_check_char(first14: str) -> str:
    """Check character for the first 14 GSTIN characters (mod-36 Luhn variant)."""
    total = 0
    for i, char in enumerate(first14):
        product = _CHARS.index(char) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return _CHARS[(36 - total % 36) % 36]


def is_valid_gstin(value: str) -> bool:
    return bool(_GSTIN_RE.match(value)) and gstin_check_char(value[:14]) == value[14]


def check_gstin(value: str) -> str:
    """Pydantic after-validator: upper-cases, checks format and check digit."""
    value = value.strip().upper()
    if not _GSTIN_RE.match(value):
        raise ValueError("GSTIN must look like 27AAPFU0939F1ZV (15 characters)")
    if gstin_check_char(value[:14]) != value[14]:
        raise ValueError("GSTIN check character is wrong; please re-check the number")
    return value


def gst_split(taxable: Decimal, rate: int, supply: SupplyType) -> tuple[Decimal, Decimal, Decimal]:
    """(cgst, sgst, igst). Intra-state: half the rate each, each rounded; inter-state:
    IGST at the full rate; export under LUT: zero-rated."""
    if supply == "export_lut" or rate == 0:
        zero = Decimal("0.00")
        return zero, zero, zero
    if supply == "intra":
        half = money(taxable * Decimal(rate) / 2 / 100)
        return half, half, Decimal("0.00")
    return Decimal("0.00"), Decimal("0.00"), money(taxable * Decimal(rate) / 100)


def resolve_supply(
    chosen: SupplyType | None, client_country: str, client_state: str | None, supplier_state: str
) -> SupplyType:
    """The invoice's own choice wins; otherwise a foreign client means export under LUT,
    a client in another state means inter-state, and anything else intra-state."""
    if chosen is not None:
        return chosen
    if client_country != "IN":
        return "export_lut"
    if client_state and client_state != supplier_state:
        return "inter"
    return "intra"


def fy_label(day: date) -> str:
    """Indian financial year (1 Apr - 31 Mar): 2027-03-31 -> "26-27", 2027-04-01 -> "27-28"."""
    start = day.year if day.month >= 4 else day.year - 1
    return f"{start % 100:02d}-{(start + 1) % 100:02d}"


def next_invoice_number(prefix: str, existing: list[str], day: date) -> str:
    """Next number in the FY series, e.g. "F9/26-27/004" (restarts every 1 April)."""
    head = f"{prefix}/{fy_label(day)}/"
    used = [
        int(n[len(head) :]) for n in existing if n.startswith(head) and n[len(head) :].isdigit()
    ]
    return f"{head}{(max(used) if used else 0) + 1:03d}"


_ONES = (
    "Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen "
    "Fifteen Sixteen Seventeen Eighteen Nineteen"
).split()
_TENS = "_ _ Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def _below_100(n: int) -> str:
    if n < 20:
        return _ONES[n]
    tens, ones = divmod(n, 10)
    return _TENS[tens] + (f"-{_ONES[ones]}" if ones else "")


def _below_1000(n: int) -> str:
    hundreds, rest = divmod(n, 100)
    parts = [f"{_ONES[hundreds]} Hundred"] if hundreds else []
    if rest:
        parts.append(_below_100(rest))
    return " ".join(parts)


def indian_words(n: int) -> str:
    """12345678 -> "One Crore Twenty-Three Lakh Forty-Five Thousand Six Hundred Seventy-Eight"."""
    if n == 0:
        return "Zero"
    crore, rest = divmod(n, 10_000_000)
    lakh, rest = divmod(rest, 100_000)
    thousand, rest = divmod(rest, 1000)
    parts = []
    if crore:
        parts.append(f"{indian_words(crore)} Crore")
    if lakh:
        parts.append(f"{_below_100(lakh)} Lakh")
    if thousand:
        parts.append(f"{_below_100(thousand)} Thousand")
    if rest:
        parts.append(_below_1000(rest))
    return " ".join(parts)


def amount_in_words(amount: Decimal, currency: str = "INR") -> str:
    """59000 -> "Rupees Fifty-Nine Thousand Only"; 393.33 -> "... and Thirty-Three Paise Only"."""
    value = money(amount)
    rupees = int(value)
    paise = int((value - rupees) * 100)
    unit, small = ("Rupees", "Paise") if currency == "INR" else (currency, "Cents")
    text = f"{unit} {indian_words(rupees)}"
    if paise:
        text += f" and {_below_100(paise)} {small}"
    return text + " Only"
