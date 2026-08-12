"""
Interest calculation engine.

All functions here are pure (no DB access) so they're easy to unit test.
Interest rates are expressed as % PER ANNUM unless the loan's interest_type
says otherwise (see below), matching how small lenders usually quote rates.

Supported interest_type values:

    simple          -> classic simple interest: I = P * r * t (t in years)
    monthly         -> rate is quoted as % PER MONTH, interest = P * r * months
                        (this is the most common scheme for small lenders --
                        e.g. "2% per month")
    flat            -> interest fixed for the *entire original term* up front,
                        based on the loan's scheduled term (loan_date..due_date),
                        and does NOT reduce as principal is repaid
    compound        -> compounds every `compound_period_months` using the
                        annual rate, standard compound interest formula
    interest_free   -> always 0

Penalty:
    Simple flat penalty_rate_percent per month applied to the overdue
    OUTSTANDING amount, only accruing after due_date has passed and only on
    the portion still unpaid.
"""
from dataclasses import dataclass
from datetime import date
from typing import Literal

InterestType = Literal["simple", "monthly", "flat", "compound", "interest_free"]


def _months_between(d1: date, d2: date) -> float:
    """Fractional number of months between two dates (d2 - d1), never negative."""
    if d2 <= d1:
        return 0.0
    days = (d2 - d1).days
    return days / 30.4375  # average month length


def _years_between(d1: date, d2: date) -> float:
    if d2 <= d1:
        return 0.0
    return (d2 - d1).days / 365.25


def calculate_interest(
    interest_type: InterestType,
    principal: float,
    annual_rate_percent: float,
    loan_date: date,
    as_of: date,
    due_date: date | None = None,
    compound_period_months: int = 1,
    outstanding_principal: float | None = None,
) -> float:
    """
    Returns the interest accrued from loan_date to `as_of`.

    For 'flat', interest is computed on the ORIGINAL principal across the
    full scheduled term (loan_date -> due_date), not the elapsed time --
    that's what "flat interest" means for small lenders (you owe the full
    term's interest regardless of early/late repayment), so as_of is only
    used to decide whether the term has started.
    """
    principal_basis = outstanding_principal if outstanding_principal is not None else principal
    rate = annual_rate_percent / 100.0

    if interest_type == "interest_free":
        return 0.0

    if as_of <= loan_date:
        return 0.0

    if interest_type == "simple":
        t_years = _years_between(loan_date, as_of)
        return round(principal_basis * rate * t_years, 2)

    if interest_type == "monthly":
        # Here `annual_rate_percent` field is reused to mean "% per month"
        # for this scheme, matching how lenders phrase "2% per month".
        months = _months_between(loan_date, as_of)
        return round(principal_basis * rate * months, 2)

    if interest_type == "flat":
        if due_date is None:
            due_date = as_of
        term_years = _years_between(loan_date, due_date)
        return round(principal * rate * term_years, 2)

    if interest_type == "compound":
        t_years = _years_between(loan_date, as_of)
        periods_per_year = 12 / max(compound_period_months, 1)
        n_periods = t_years * periods_per_year
        amount = principal_basis * ((1 + rate / periods_per_year) ** n_periods)
        return round(amount - principal_basis, 2)

    raise ValueError(f"Unknown interest_type: {interest_type}")


def calculate_penalty(
    outstanding_amount: float,
    due_date: date,
    as_of: date,
    penalty_rate_percent_per_month: float,
) -> float:
    """Simple flat penalty on overdue outstanding amount, per month overdue."""
    if as_of <= due_date or outstanding_amount <= 0 or penalty_rate_percent_per_month <= 0:
        return 0.0
    months_overdue = _months_between(due_date, as_of)
    return round(outstanding_amount * (penalty_rate_percent_per_month / 100.0) * months_overdue, 2)


@dataclass
class LoanBalanceResult:
    principal: float
    interest_accrued: float
    penalty_accrued: float
    total_paid: float
    principal_paid: float
    outstanding_principal: float
    outstanding_total: float
    is_overdue: bool
    days_overdue: int


def compute_loan_balance(
    *,
    principal: float,
    interest_type: InterestType,
    annual_rate_percent: float,
    loan_date: date,
    due_date: date,
    compound_period_months: int,
    penalty_rate_percent: float,
    payments: list[dict],
    as_of: date | None = None,
) -> LoanBalanceResult:
    """
    payments: list of {"amount": float, "is_reversed": bool} in chronological order.

    Payment allocation order (standard for lending): penalty first, then
    interest, then principal -- this keeps outstanding principal (and thus
    future interest) accurate even with partial payments.
    """
    as_of = as_of or date.today()

    valid_payments = [p for p in payments if not p.get("is_reversed")]
    total_paid = round(sum(p["amount"] for p in valid_payments), 2)

    # Interest accrues on the full principal for simple/monthly schemes in
    # this simplified model (principal reduction handled via allocation below
    # for the *next* accrual period would require full amortization tracking;
    # for a first version we accrue on outstanding principal which is the
    # conservative, commonly-used approach for daily/weekly small loans).
    interest_accrued = calculate_interest(
        interest_type=interest_type,
        principal=principal,
        annual_rate_percent=annual_rate_percent,
        loan_date=loan_date,
        as_of=as_of,
        due_date=due_date,
        compound_period_months=compound_period_months,
        outstanding_principal=principal,
    )

    total_due_before_penalty = principal + interest_accrued
    outstanding_before_penalty = max(round(total_due_before_penalty - total_paid, 2), 0.0)

    penalty_accrued = calculate_penalty(
        outstanding_amount=outstanding_before_penalty,
        due_date=due_date,
        as_of=as_of,
        penalty_rate_percent_per_month=penalty_rate_percent,
    )

    # Allocate payments: penalty -> interest -> principal
    remaining = total_paid
    penalty_paid = min(remaining, penalty_accrued)
    remaining -= penalty_paid
    interest_paid = min(remaining, interest_accrued)
    remaining -= interest_paid
    principal_paid = min(remaining, principal)

    outstanding_principal = round(principal - principal_paid, 2)
    outstanding_total = round(
        (principal + interest_accrued + penalty_accrued) - total_paid, 2
    )
    outstanding_total = max(outstanding_total, 0.0)

    is_overdue = as_of > due_date and outstanding_total > 0
    days_overdue = (as_of - due_date).days if is_overdue else 0

    return LoanBalanceResult(
        principal=principal,
        interest_accrued=interest_accrued,
        penalty_accrued=penalty_accrued,
        total_paid=total_paid,
        principal_paid=round(principal_paid, 2),
        outstanding_principal=max(outstanding_principal, 0.0),
        outstanding_total=outstanding_total,
        is_overdue=is_overdue,
        days_overdue=days_overdue,
    )
