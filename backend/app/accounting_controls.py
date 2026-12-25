from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .finance import money
from .models import AccountingMapping, AccountingPeriod, BankAccount, Disbursement, InterestAdjustment, JournalEntry, JournalLine, LedgerAccount, PropertyFundingAllocation, PropertyPayment, Repayment


REQUIRED_ACCOUNTS = (
    ("cash", "1000", "Cash and bank"),
    ("loan_receivable", "1200", "Loan principal receivable"),
    ("unapplied_credit", "2100", "Unapplied customer credits"),
    ("interest_income", "4000", "Interest income"),
    ("fee_income", "4010", "Loan fee income"),
    ("penalty_income", "4020", "Late payment penalty income"),
)


def accounting_readiness(db: Session) -> dict:
    checks: list[dict] = []
    for key, code, label in REQUIRED_ACCOUNTS:
        account = db.scalar(select(LedgerAccount).where(LedgerAccount.code == code))
        status = "validated" if account and account.active and account.posting_allowed else ("configuration_incomplete" if account else "pending_configuration")
        checks.append({"key": f"account.{key}", "label": label, "status": status, "detail": f"Account {code} is active and posting-enabled" if status == "validated" else "Create and approve an active posting-enabled account before production posting"})
    mappings = list(db.scalars(select(AccountingMapping).where(AccountingMapping.status == "active")))
    checks.append({"key": "event_mappings", "label": "Approved financial event mappings", "status": "validated" if mappings else "awaiting_approval", "detail": f"{len(mappings)} active mapping version(s)" if mappings else "No active event mappings are configured; compatibility accounts remain in use"})
    banks = list(db.scalars(select(BankAccount).where(BankAccount.active.is_(True))))
    valid_banks = sum(bool((account := db.get(LedgerAccount, bank.ledger_account_id)) and account.active and account.posting_allowed) for bank in banks)
    checks.append({"key": "bank_accounts", "label": "Active bank accounts with ledger mappings", "status": "validated" if banks and valid_banks == len(banks) else "pending_configuration", "detail": f"{valid_banks} of {len(banks)} active bank account(s) have valid ledger mappings"})
    open_periods = int(db.scalar(select(func.count(AccountingPeriod.id)).where(AccountingPeriod.status == "open")) or 0)
    checks.append({"key": "accounting_periods", "label": "Open accounting period", "status": "validated" if open_periods else "pending_configuration", "detail": f"{open_periods} open period(s)" if open_periods else "Create an open accounting period before posting manual journals"})
    checks.append({"key": "reporting_currency", "label": "Reporting currency", "status": "pending_configuration", "detail": "No institution-level reporting currency configuration is stored yet"})
    checks.append({"key": "statement_classifications", "label": "Financial statement classifications", "status": "pending_configuration", "detail": "Formal P&L, balance sheet and cash-flow classifications require finance approval"})
    checks.append({"key": "branch_mappings", "label": "Branch financial mappings", "status": "pending_configuration", "detail": "Branch-level account overrides are not configured"})
    property_mapping_keys = {
        "property.payment": "Property customer payment collection",
        "property.financing_disbursement": "Property financing settlement",
    }
    active_property_mappings = {item.event_key for item in db.scalars(select(AccountingMapping).where(AccountingMapping.event_key.in_(property_mapping_keys), AccountingMapping.status == "active")).all()}
    for event_key, label in property_mapping_keys.items():
        configured = event_key in active_property_mappings
        checks.append({
            "key": f"mapping.{event_key}",
            "label": label,
            "category": "property_accounting_mapping",
            "status": "validated" if configured else "awaiting_finance_approval",
            "detail": "An active approved mapping is available" if configured else "No active approved mapping is persisted; property transactions must remain outside live GL posting",
            "recommended_action": "Finance should configure, validate and approve the mapping in Accounting Settings before live posting",
            "responsible_role": "Finance Officer or Accountant",
        })
    verified_property_payments = int(db.scalar(select(func.count(PropertyPayment.id)).where(PropertyPayment.status == "verified")) or 0)
    pending_property_payments = int(db.scalar(select(func.count(PropertyPayment.id)).where(PropertyPayment.status == "pending")) or 0)
    verified_property_funding = int(db.scalar(select(func.count(PropertyFundingAllocation.id)).where(PropertyFundingAllocation.status == "verified")) or 0)
    checks.append({
        "key": "property.financial_records",
        "label": "Property financial records awaiting accounting treatment",
        "category": "property_accounting_readiness",
        "status": "review_required" if verified_property_payments or verified_property_funding else "not_applicable",
        "detail": f"{verified_property_payments} verified customer payment record(s), {verified_property_funding} verified financing allocation record(s), and {pending_property_payments} pending payment record(s) are tracked outside the GL posting flow",
        "recommended_action": "Reconcile persisted property records and activate only Finance-approved mappings; pending payments must not be posted as verified receipts",
        "responsible_role": "Accountant or Finance Officer",
    })
    for check in checks:
        check.setdefault("category", "accounting_configuration")
        check.setdefault("recommended_action", check["detail"])
        check.setdefault("responsible_role", "Accountant")
    blocking = [item for item in checks if item["status"] not in {"validated", "not_applicable"}]
    return {"ready": not blocking, "status": "validated" if not blocking else "configuration_incomplete", "checks": checks, "blocking_count": len(blocking)}


def journal_integrity(db: Session) -> dict:
    entries = list(db.scalars(select(JournalEntry).order_by(JournalEntry.created_at.desc())))
    unbalanced: list[dict] = []
    invalid_accounts: list[dict] = []
    duplicate_groups: list[dict] = []
    missing_sources: list[dict] = []
    source_counts: dict[tuple[str, str], int] = {}
    for entry in entries:
        lines = list(db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == entry.id)))
        debit = money(sum((line.debit for line in lines), Decimal("0")))
        credit = money(sum((line.credit for line in lines), Decimal("0")))
        if entry.status == "posted" and debit != credit:
            unbalanced.append({"journal_id": entry.id, "reference": entry.reference, "debit": str(debit), "credit": str(credit)})
        for line in lines:
            if not db.get(LedgerAccount, line.account_id):
                invalid_accounts.append({"journal_id": entry.id, "journal_reference": entry.reference, "line_id": line.id, "account_id": line.account_id})
        if entry.source_id and entry.source_type != "manual":
            key = (entry.source_type, entry.source_id)
            source_counts[key] = source_counts.get(key, 0) + 1
            try:
                source_exists = (entry.source_type == "disbursement" and db.get(Disbursement, int(entry.source_id))) or (entry.source_type in {"repayment", "repayment_reversal"} and db.get(Repayment, int(entry.source_id))) or (entry.source_type == "interest_adjustment" and db.get(InterestAdjustment, int(entry.source_id)))
            except ValueError:
                source_exists = False
            if not source_exists:
                missing_sources.append({"journal_id": entry.id, "reference": entry.reference, "source_type": entry.source_type, "source_id": entry.source_id})
    for (source_type, source_id), count in source_counts.items():
        if count > 1:
            duplicate_groups.append({"source_type": source_type, "source_id": source_id, "count": count})
    expected_sources = [("disbursement", str(item.id)) for item in db.scalars(select(Disbursement).where(Disbursement.status == "confirmed"))]
    expected_sources += [("repayment", str(item.id)) for item in db.scalars(select(Repayment).where(Repayment.status.in_(("confirmed", "posted"))))]
    posted_sources = {(item.source_type, item.source_id) for item in entries if item.status == "posted"}
    unposted_events = [{"source_type": source_type, "source_id": source_id} for source_type, source_id in expected_sources if (source_type, source_id) not in posted_sources]
    return {"generated_at": datetime.now(timezone.utc), "posted_journals": sum(item.status == "posted" for item in entries), "unbalanced_journals": unbalanced, "missing_source_transactions": missing_sources, "potential_duplicate_journals": duplicate_groups, "invalid_account_references": invalid_accounts, "unposted_financial_events": unposted_events, "subledger_discrepancies": [{"status": "not_calculated", "detail": "Formal subledger comparison requires approved account mappings and reporting classifications"}], "correction_policy": "Read-only exception report. No automatic financial correction is performed."}


def trial_balance(db: Session, date_from: str | None = None, date_to: str | None = None, branch: str | None = None) -> dict:
    query = select(JournalEntry).where(JournalEntry.status == "posted")
    if date_from:
        query = query.where(JournalEntry.posting_date >= date_from)
    if date_to:
        query = query.where(JournalEntry.posting_date <= date_to)
    if branch:
        query = query.where(JournalEntry.branch == branch)
    entries = list(db.scalars(query))
    lines_by_account: dict[int, list[JournalLine]] = {}
    for entry in entries:
        for line in db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == entry.id)):
            lines_by_account.setdefault(line.account_id, []).append(line)
    rows = []
    for account in db.scalars(select(LedgerAccount).order_by(LedgerAccount.code)):
        lines = lines_by_account.get(account.id, [])
        debit = money(sum((line.debit for line in lines), Decimal("0")))
        credit = money(sum((line.credit for line in lines), Decimal("0")))
        balance = money(debit - credit)
        rows.append({"account_id": account.id, "code": account.code, "name": account.name, "account_type": account.account_type, "debit_movement": str(debit), "credit_movement": str(credit), "closing_debit": str(max(balance, Decimal("0"))), "closing_credit": str(max(-balance, Decimal("0"))), "normal_balance": account.normal_balance})
    return {"status": "derived_from_posted_journals", "opening_balances_available": False, "date_from": date_from, "date_to": date_to, "branch": branch, "rows": rows, "total_debit": str(money(sum((Decimal(row["debit_movement"]) for row in rows), Decimal("0")))), "total_credit": str(money(sum((Decimal(row["credit_movement"]) for row in rows), Decimal("0"))))}
