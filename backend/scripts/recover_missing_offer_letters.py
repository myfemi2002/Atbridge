"""Safely recover offer letters for approved applications.

The command is a dry run by default. Use --apply only after reviewing the
reported candidates. It never creates a second offer for an application that
already has a current offer and never touches disbursed applications.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.finance import quote
from app.main import audit, automatic_offer_template, current_offer, product_configuration
from app.models import Loan, LoanApplication, LoanOffer, LoanOfferDocument, LoanProduct, User
from app.offer_letters import generate_offer_document


ELIGIBLE_STATUSES = {"approved", "offer_issued"}
SKIPPED_STATUSES = {"cancelled", "rejected", "withdrawn", "disbursed", "offer_accepted"}


def document_file_exists(document: LoanOfferDocument, settings) -> bool:
    root = Path(settings.document_storage_path).resolve()
    path = (root / document.storage_name).resolve()
    return root in path.parents and path.is_file()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recover missing Atbridge offer letters")
    parser.add_argument("--apply", action="store_true", help="create missing offers/documents; omitted means dry-run")
    parser.add_argument("--application-id", type=int, help="limit the check to one application")
    parser.add_argument("--actor-id", type=int, help="authenticated staff user to record as generator")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = get_settings()
    report: list[dict[str, object]] = []
    with SessionLocal() as db:
        actor_id = args.actor_id or db.scalar(select(User.id).where(User.role == "super_admin").order_by(User.id))
        query = select(LoanApplication).order_by(LoanApplication.id)
        if args.application_id:
            query = query.where(LoanApplication.id == args.application_id)
        applications = list(db.scalars(query))

        for application in applications:
            if application.status in SKIPPED_STATUSES or application.status not in ELIGIBLE_STATUSES:
                continue
            if db.scalar(select(Loan.id).where(Loan.application_id == application.id)):
                report.append({"application_id": application.id, "reference": application.reference, "action": "skipped", "reason": "disbursement record exists"})
                continue

            product = db.get(LoanProduct, application.product_id)
            offer = current_offer(db, application.id)
            document = None
            if offer:
                document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
                if document and document_file_exists(document, settings):
                    report.append({"application_id": application.id, "reference": application.reference, "action": "skipped", "reason": "current offer and document already exist", "offer_id": offer.id})
                    continue
                if offer.status in {"accepted", "disbursed"}:
                    report.append({"application_id": application.id, "reference": application.reference, "action": "skipped", "reason": f"current offer is {offer.status} and has no document", "offer_id": offer.id})
                    continue

            if not product:
                report.append({"application_id": application.id, "reference": application.reference, "action": "blocked", "reason": "loan product not found"})
                continue

            selected = automatic_offer_template(db, product.id)
            if not selected:
                report.append({"application_id": application.id, "reference": application.reference, "action": "blocked", "reason": "no single eligible published automatic template", "product_id": product.id, "product_name": product.name})
                continue
            template, version, _ = selected

            action = "regenerate_document" if offer else "create_offer"
            row: dict[str, object] = {
                "application_id": application.id,
                "reference": application.reference,
                "action": action,
                "product_id": product.id,
                "product_name": product.name,
                "template_id": template.id,
                "template_version": version.version,
            }
            if not args.apply:
                report.append(row)
                continue

            try:
                if not offer:
                    configuration = product_configuration(db, product.id)
                    rate = application.approved_interest_rate or application.default_interest_rate or product.annual_rate
                    terms = quote(application.amount, rate, application.term_months, product.interest_method, configuration.rate_period if configuration else "annual", application.term_days)
                    offer = LoanOffer(
                        application_id=application.id,
                        version=1,
                        offer_template_id=template.id,
                        offer_template_version=version.version,
                        principal=terms["principal"],
                        interest_amount=terms["interest_amount"],
                        total_repayable=terms["total_repayable"],
                        installment_amount=terms["installment_amount"],
                        status="issued",
                    )
                    db.add(offer)
                    db.flush()
                generate_offer_document(db, application, offer, settings, actor_id)
                audit(db, actor_id, "loan_offer.recovered", "loan_offer", str(offer.id), f"source=safe_recovery;action={action}")
                db.commit()
                row["offer_id"] = offer.id
                row["result"] = "recovered"
            except Exception as exc:  # noqa: BLE001 - report and continue per application
                db.rollback()
                row["result"] = "failed"
                row["reason"] = str(exc)
            report.append(row)

    summary = {
        "mode": "apply" if args.apply else "dry-run",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_candidates": len(report),
        "recovered": sum(item.get("result") == "recovered" for item in report),
        "blocked": sum(item.get("action") == "blocked" for item in report),
        "items": report,
    }
    print(json.dumps(summary, indent=2, default=str))
    return 0 if not any(item.get("result") == "failed" for item in report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
