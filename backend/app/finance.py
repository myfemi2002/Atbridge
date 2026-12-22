from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AccountingPeriod, LedgerAccount, JournalEntry, JournalLine, LoanInstallment

MONEY = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(MONEY, rounding=ROUND_HALF_UP)


def quote(
    principal: Decimal,
    annual_rate: Decimal,
    term_months: int,
    interest_method: str,
    rate_period: str = "annual",
    term_days: int | None = None,
) -> dict[str, Decimal | int | str]:
    principal = money(principal)
    rate = Decimal(annual_rate) / Decimal("100")
    duration_factor = Decimal(term_days or (term_months * 30))
    if term_days is None and rate_period == "annual":
        effective_rate = rate * (Decimal(term_months) / Decimal("12"))
    elif rate_period == "term":
        effective_rate = rate
    elif rate_period == "monthly":
        effective_rate = rate * (duration_factor / Decimal("30"))
    elif rate_period == "daily":
        effective_rate = rate * duration_factor
    else:
        effective_rate = rate * (duration_factor / Decimal("365"))
    if interest_method == "flat":
        interest = money(principal * effective_rate)
        total = money(principal + interest)
        installment = money(total / term_months)
    elif interest_method == "reducing_balance":
        monthly_rate = effective_rate / Decimal(max(term_months, 1))
        factor = (Decimal("1") + monthly_rate) ** term_months
        installment = money(principal / term_months if monthly_rate == 0 else principal * monthly_rate * factor / (factor - Decimal("1")))
        total = money(installment * term_months)
        interest = money(total - principal)
    else:
        raise ValueError("Unsupported interest method")
    return {"principal": principal, "interest_amount": interest, "total_repayable": total, "installment_amount": installment, "term_months": term_months, "interest_method": interest_method}


def add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year, month = start.year + month_index // 12, month_index % 12 + 1
    return date(year, month, min(start.day, monthrange(year, month)[1]))


def build_schedule(loan_id: int, start: date, terms: dict[str, Decimal | int | str]) -> list[LoanInstallment]:
    frequency = str(terms.get("repayment_frequency", "monthly"))
    term_days = int(terms.get("term_days") or 0)
    term_months = int(terms.get("term_months") or 1)
    if frequency == "daily" and term_days:
        term = term_days
    elif frequency == "weekly" and term_days:
        term = max(1, (term_days + 6) // 7)
    elif frequency == "biweekly" and term_days:
        term = max(1, (term_days + 13) // 14)
    elif frequency == "quarterly":
        term = max(1, (term_months + 2) // 3)
    elif frequency == "annually":
        term = max(1, (term_months + 11) // 12)
    else:
        term = max(1, term_months)
    principal = Decimal(terms["principal"])
    interest = Decimal(terms["interest_amount"])
    installment = Decimal(terms["installment_amount"])
    rows: list[LoanInstallment] = []
    principal_remaining, interest_remaining = principal, interest
    for number in range(1, term + 1):
        principal_due = money(principal / term) if number < term else money(principal_remaining)
        interest_due = money(installment - principal_due) if number < term else money(interest_remaining)
        principal_remaining -= principal_due
        interest_remaining -= interest_due
        if frequency == "daily":
            due_date = start + timedelta(days=number)
        elif frequency == "weekly":
            due_date = start + timedelta(days=number * 7)
        elif frequency == "biweekly":
            due_date = start + timedelta(days=number * 14)
        elif frequency == "quarterly":
            due_date = add_months(start, number * 3)
        elif frequency == "annually":
            due_date = add_months(start, number * 12)
        else:
            due_date = add_months(start, number)
        rows.append(LoanInstallment(loan_id=loan_id, installment_number=number, due_date=due_date.isoformat(), principal_due=principal_due, interest_due=interest_due, principal_paid=ZERO, interest_paid=ZERO, fee_due=ZERO, penalty_due=ZERO, fee_paid=ZERO, penalty_paid=ZERO, status="upcoming"))
    return rows


def ledger_accounts(db: Session) -> dict[str, LedgerAccount]:
    definitions = {
        "cash": ("1000", "Cash and bank", "asset"),
        "loan_receivable": ("1200", "Loan principal receivable", "asset"),
        "unapplied_credit": ("2100", "Unapplied customer credits", "liability"),
        "interest_income": ("4000", "Interest income", "income"),
        "fee_income": ("4010", "Loan fee income", "income"),
        "penalty_income": ("4020", "Late payment penalty income", "income"),
    }
    result: dict[str, LedgerAccount] = {}
    for key, (code, name, account_type) in definitions.items():
        account = db.scalar(select(LedgerAccount).where(LedgerAccount.code == code))
        if not account:
            account = LedgerAccount(code=code, name=name, account_type=account_type)
            db.add(account)
            db.flush()
        result[key] = account
    return result


def post_balanced_entry(db: Session, *, source_type: str, source_id: str, description: str, actor_id: int | None, lines: list[tuple[LedgerAccount, Decimal, Decimal, int | None]]) -> JournalEntry:
    existing = db.scalar(select(JournalEntry).where(JournalEntry.source_type == source_type, JournalEntry.source_id == source_id, JournalEntry.status == "posted").order_by(JournalEntry.id.desc()))
    if existing:
        return existing
    debit_total = money(sum((Decimal(debit) for _, debit, _, _ in lines), ZERO))
    credit_total = money(sum((Decimal(credit) for _, _, credit, _ in lines), ZERO))
    if debit_total != credit_total or debit_total <= ZERO:
        raise ValueError("Journal entry must be balanced and positive")
    if any(not account.active or not account.posting_allowed for account, _, _, _ in lines):
        raise ValueError("All journal accounts must be active and posting-enabled")
    posting_date = date.today().isoformat()
    closed_period = db.scalar(select(AccountingPeriod).where(AccountingPeriod.starts_on <= posting_date, AccountingPeriod.ends_on >= posting_date, AccountingPeriod.status == "closed"))
    if closed_period:
        raise ValueError("The current accounting period is closed")
    entry = JournalEntry(reference=f"JRN-{secrets.token_hex(6).upper()}", source_type=source_type, source_id=source_id, description=description, status="posted", posting_date=posting_date, posted_at=datetime.now(timezone.utc), created_by_id=actor_id)
    db.add(entry)
    db.flush()
    for account, debit, credit, loan_id in lines:
        db.add(JournalLine(journal_entry_id=entry.id, account_id=account.id, loan_id=loan_id, debit=money(debit), credit=money(credit)))
    return entry
