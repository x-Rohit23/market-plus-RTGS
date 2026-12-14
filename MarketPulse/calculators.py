"""
calculators.py - Pure calculation helpers (no Flask, no database).

EDUCATIONAL ONLY: results are estimates based on illustrative rules in config.py.
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from config import (
    GST_RATE,
    MAX_TRANSFER_AMOUNT,
    NEFT_CHARGE_SLABS,
    RTGS_CHARGE_SLABS,
    RTGS_MINIMUM_AMOUNT,
    SIP_MAX_MONTHLY,
    SIP_MAX_RATE,
    SIP_MAX_YEARS,
    SIP_MIN_MONTHLY,
    SIP_MIN_RATE,
    SIP_MIN_YEARS,
)

PAISE = Decimal("0.01")
SLABS_BY_MODE = {"RTGS": RTGS_CHARGE_SLABS, "NEFT": NEFT_CHARGE_SLABS}


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(PAISE, rounding=ROUND_HALF_UP)


def parse_number(raw):
    """Turn user text like '2,50,000' into a Decimal. Returns None if invalid."""
    if raw is None:
        return None
    cleaned = str(raw).replace(",", "").replace("₹", "").strip()
    if not cleaned or len(cleaned) > 20:
        return None
    try:
        number = Decimal(cleaned)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def format_inr(value) -> str:
    """Format a number with Indian digit grouping, e.g. 1234567.5 -> ₹12,34,567.50"""
    amount = money(value)
    sign = "-" if amount < 0 else ""
    whole, fraction = f"{abs(amount):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return f"{sign}₹{whole}.{fraction}"


# ---------------------------------------------------------------------------
# RTGS / NEFT charges
# ---------------------------------------------------------------------------

def slab_charge(amount: Decimal, slabs) -> Decimal:
    for upper_limit, charge in slabs:
        if upper_limit is None or amount <= upper_limit:
            return money(charge)
    return money(slabs[-1][1])


def transfer_charges(mode: str, amount: Decimal) -> dict:
    """Return the charge breakdown for a transfer, or raise ValueError."""
    mode = (mode or "").upper()
    if mode not in SLABS_BY_MODE:
        raise ValueError("Choose RTGS or NEFT.")
    if amount is None or amount <= 0:
        raise ValueError("Enter a valid amount greater than zero.")
    if amount > MAX_TRANSFER_AMOUNT:
        raise ValueError(f"Amount cannot exceed {format_inr(MAX_TRANSFER_AMOUNT)} in this simulator.")
    if amount != amount.quantize(PAISE):
        raise ValueError("Amount can have at most 2 decimal places.")
    if mode == "RTGS" and amount < RTGS_MINIMUM_AMOUNT:
        raise ValueError(f"RTGS requires a minimum of {format_inr(RTGS_MINIMUM_AMOUNT)}. Use NEFT for smaller amounts.")

    amount = money(amount)
    charge = slab_charge(amount, SLABS_BY_MODE[mode])
    gst = money(charge * Decimal(str(GST_RATE)))
    total_fee = charge + gst
    return {
        "mode": mode,
        "amount": amount,
        "charge": charge,
        "gst": gst,
        "gst_percent": int(GST_RATE * 100),
        "total_fee": total_fee,
        "total_debit": amount + total_fee,
    }


def slab_table(mode: str) -> list:
    """Human-readable slab rows for display."""
    rows, lower = [], RTGS_MINIMUM_AMOUNT if mode == "RTGS" else 1
    for upper_limit, charge in SLABS_BY_MODE[mode]:
        if upper_limit is None:
            label = f"Above {format_inr(lower - 1)}"
        else:
            label = f"{format_inr(lower)} – {format_inr(upper_limit)}"
        rows.append({"range": label, "charge": money(charge)})
        if upper_limit is not None:
            lower = upper_limit + 1
    return rows


# ---------------------------------------------------------------------------
# SIP (Systematic Investment Plan)
# ---------------------------------------------------------------------------

def sip_projection(monthly: Decimal, annual_rate: Decimal, years: Decimal) -> dict:
    """
    Future value of a monthly SIP, invested at the start of each month:
        FV = P x [((1 + i)^n - 1) / i] x (1 + i),  i = annual_rate / 12 / 100, n = months
    """
    if monthly is None or not (SIP_MIN_MONTHLY <= monthly <= SIP_MAX_MONTHLY):
        raise ValueError(f"Monthly investment must be between {format_inr(SIP_MIN_MONTHLY)} and {format_inr(SIP_MAX_MONTHLY)}.")
    if annual_rate is None or not (SIP_MIN_RATE <= annual_rate <= SIP_MAX_RATE):
        raise ValueError(f"Expected return must be between {SIP_MIN_RATE}% and {SIP_MAX_RATE}% per year.")
    if years is None or years != years.to_integral_value() or not (SIP_MIN_YEARS <= years <= SIP_MAX_YEARS):
        raise ValueError(f"Duration must be a whole number of years between {SIP_MIN_YEARS} and {SIP_MAX_YEARS}.")

    payment = float(monthly)
    monthly_rate = float(annual_rate) / 12 / 100
    total_years = int(years)

    value, yearly = 0.0, []
    for month in range(1, total_years * 12 + 1):
        value = (value + payment) * (1 + monthly_rate)
        if month % 12 == 0:
            invested = payment * month
            yearly.append({
                "year": month // 12,
                "invested": money(invested),
                "returns": money(value - invested),
                "value": money(value),
            })

    invested = money(payment * total_years * 12)
    future_value = money(value)
    return {
        "monthly": money(monthly),
        "rate": annual_rate,
        "years": total_years,
        "invested": invested,
        "returns": future_value - invested,
        "future_value": future_value,
        "wealth_ratio": round(float(future_value / invested), 2),
        "yearly": yearly,
    }
