"""Rule-based, explainable credit assessment services.

This module deliberately does not call external verification providers or invent
credit decisions. Administrators publish the policy that determines how a score
is interpreted; until then the engine returns an auditable insufficient-data
assessment.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
import secrets
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .finance import quote
from .models import CreditAssessment, CreditAssessmentCategory, CreditAssessmentPolicyConfig, CreditAssessmentTemplate, CreditAssessmentTemplateAssignment, CreditAssessmentReview, CustomerDocument, CustomerProfile, Loan, LoanApplication, LoanProduct, User


SYSTEM_CATEGORIES = (
    ("local_government_employee", "Local government employees", "Employees of a local government authority."),
    ("state_government_employee", "State government employees", "Employees of a state government authority."),
    ("federal_government_employee", "Federal government employees", "Employees of the Federal Government of Nigeria."),
    ("public_parastatal_employee", "Public parastatal employees", "Employees of a public parastatal or government agency."),
    ("private_company_employee", "Private company employees", "Employees of a private company."),
    ("market_trader", "Market traders", "Customers whose primary income comes from market trading."),
    ("retail_wholesale_trader", "Retail and wholesale traders", "Retail or wholesale trading businesses."),
    ("self_employed", "Self-employed individuals", "Individuals with self-directed income sources."),
    ("artisan", "Artisans", "Skilled independent trade and craft workers."),
    ("contractor", "Contractors", "Customers whose income is based on contracts or projects."),
    ("freelancer", "Freelancers", "Independent professionals with freelance income."),
    ("farmer", "Farmers", "Agricultural and seasonal income earners."),
    ("small_medium_business", "Small and medium businesses", "Small and medium-sized businesses."),
    ("corporate_organisation", "Corporate organisations", "Registered corporate organisations."),
    ("other", "Other customer categories", "A customer category not covered by the standard options."),
    # Legacy category codes remain valid for existing customer records.
    ("salary_earner", "Salary earner", "Verified or declared employment income."),
    ("informal_self_employed", "Informal / self-employed", "Trader, artisan, contractor or other self-employed income."),
    ("business_organisation", "Business / organisation", "Registered business or corporate borrower."),
    ("seasonal_income", "Seasonal income", "Income that fluctuates with a season or cycle."),
    ("unknown", "Unclassified", "The customer profile does not contain enough information to classify income."),
)


def seed_credit_reference_data(db: Session) -> None:
    for code, name, description in SYSTEM_CATEGORIES:
        category = db.scalar(select(CreditAssessmentCategory).where(CreditAssessmentCategory.code == code))
        if not category:
            db.add(CreditAssessmentCategory(code=code, name=name, description=description, requirements_json=json.dumps({"income_source": True})))
    if not db.scalar(select(CreditAssessmentTemplate.id).where(CreditAssessmentTemplate.name == "Starter Credit Assessment (Draft)")):
        db.add(CreditAssessmentTemplate(
            name="Starter Credit Assessment (Draft)",
            description="An editable example policy. Publish only after the institution confirms its lending thresholds.",
            status="draft",
            criteria_json=json.dumps([
                {"key": "income", "label": "Documented income", "weight": 30, "description": "Income is present and attributable to a stated source."},
                {"key": "affordability", "label": "Affordability", "weight": 40, "description": "Proposed repayment is compared with disposable income."},
                {"key": "verification", "label": "Customer verification", "weight": 20, "description": "KYC and required documents are complete."},
                {"key": "history", "label": "Repayment history", "weight": 10, "description": "Recorded active-loan repayment issues are considered."},
            ]),
            risk_rules_json=json.dumps([
                {"code": "missing_income", "label": "Income information is missing", "severity": "high", "precaution": "Request verified income evidence before approval."},
                {"code": "kyc_incomplete", "label": "KYC is incomplete", "severity": "medium", "precaution": "Complete identity and customer-document review."},
                {"code": "overdue_installment", "label": "An overdue installment exists", "severity": "high", "precaution": "Review arrears and repayment capacity."},
            ]),
        ))


def _decimal(value: Any) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    return Decimal(str(value))


def _category(profile: CustomerProfile | None) -> str:
    value = (profile.employment_category or "").strip().lower() if profile else ""
    if "local" in value and "government" in value:
        return "local_government_employee"
    if "state" in value and "government" in value:
        return "state_government_employee"
    if "federal" in value and "government" in value:
        return "federal_government_employee"
    if "parastatal" in value or "agency" in value:
        return "public_parastatal_employee"
    if "private" in value and ("company" in value or "employee" in value):
        return "private_company_employee"
    if "market" in value and "trader" in value:
        return "market_trader"
    if "retail" in value or "wholesale" in value:
        return "retail_wholesale_trader"
    if "artisan" in value:
        return "artisan"
    if "contractor" in value:
        return "contractor"
    if "freelance" in value:
        return "freelancer"
    if "farmer" in value or "agric" in value:
        return "farmer"
    if "small" in value and "business" in value or "sme" in value:
        return "small_medium_business"
    if "corporate" in value or "organisation" in value or "organization" in value:
        return "corporate_organisation"
    if any(token in value for token in ("salary", "civil", "government", "public", "private", "employee", "employed")):
        return "salary_earner"
    if any(token in value for token in ("trader", "market", "self", "informal")):
        return "self_employed"
    if "business" in value or "company" in value:
        return "small_medium_business"
    if "season" in value:
        return "seasonal_income"
    return "unknown"


def _published_template(db: Session, category_code: str, product_id: int | None) -> tuple[CreditAssessmentTemplate | None, CreditAssessmentTemplateAssignment | None]:
    query = select(CreditAssessmentTemplate, CreditAssessmentTemplateAssignment).join(
        CreditAssessmentTemplateAssignment,
        CreditAssessmentTemplateAssignment.template_id == CreditAssessmentTemplate.id,
    ).where(CreditAssessmentTemplate.status == "published")
    candidates = list(db.execute(query).all())
    category_id = db.scalar(select(CreditAssessmentCategory.id).where(CreditAssessmentCategory.code == category_code))
    eligible = [(template, assignment) for template, assignment in candidates if (assignment.product_id is None or assignment.product_id == product_id) and (assignment.category_id is None or assignment.category_id == category_id)]
    if not eligible:
        return None, None
    def priority(item: tuple[CreditAssessmentTemplate, CreditAssessmentTemplateAssignment]) -> tuple[int, float]:
        template, assignment = item
        exact_product = assignment.product_id is not None and assignment.product_id == product_id
        exact_category = assignment.category_id is not None and assignment.category_id == category_id
        return (int(assignment.is_default) * 100 + int(exact_product) * 20 + int(exact_category) * 10, template.published_at.timestamp() if template.published_at else 0)
    return max(eligible, key=priority)


def _latest_version(db: Session, customer_id: int, application_id: int | None) -> int:
    query = select(func.max(CreditAssessment.version)).where(CreditAssessment.customer_id == customer_id)
    if application_id is None:
        query = query.where(CreditAssessment.application_id.is_(None))
    else:
        query = query.where(CreditAssessment.application_id == application_id)
    return int(db.scalar(query) or 0) + 1


def _document_summary(db: Session, customer_id: int) -> dict[str, Any]:
    documents = list(db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == customer_id)))
    return {
        "total": len(documents),
        "verified": sum(1 for document in documents if document.status == "verified"),
        "pending": sum(1 for document in documents if document.status == "pending"),
        "types": sorted({document.document_type for document in documents}),
    }


def _published_configs(db: Session, config_type: str) -> list[dict[str, Any]]:
    return [json.loads(item.payload_json or "{}") for item in db.scalars(select(CreditAssessmentPolicyConfig).where(CreditAssessmentPolicyConfig.config_type == config_type, CreditAssessmentPolicyConfig.status == "published"))]


def _assessment_result(
    db: Session,
    customer: User,
    profile: CustomerProfile | None,
    application: LoanApplication | None,
    product: LoanProduct | None,
    template: CreditAssessmentTemplate | None,
    category: str,
    proposed_amount: Decimal | None = None,
    proposed_interest_rate: Decimal | None = None,
    proposed_term_months: int | None = None,
    proposed_term_days: int | None = None,
) -> tuple[dict[str, Any], Decimal | None, str, str, list[str]]:
    income = _decimal(profile.net_monthly_salary if profile and profile.net_monthly_salary is not None else None) + _decimal(profile.other_income if profile else None)
    obligations = _decimal(profile.existing_loan_deductions if profile else None) + _decimal(profile.financial_commitments if profile else None)
    # Do not add outstanding principal to monthly obligations: that would count
    # the same debt twice. Existing declared deductions remain the source of
    # monthly commitments until a dedicated obligation ledger is configured.
    disposable = income - obligations
    proposed_repayment: Decimal | None = None
    if application and product:
        try:
            terms = quote(application.amount, application.approved_interest_rate or application.default_interest_rate or product.annual_rate, application.term_months, product.interest_method, "annual", application.term_days)
            proposed_repayment = _decimal(terms.get("installment_amount"))
        except (ValueError, ArithmeticError):
            proposed_repayment = None
    elif product and proposed_amount is not None and (proposed_term_months or proposed_term_days):
        try:
            term_months = proposed_term_months or max(1, (proposed_term_days or 30) // 30)
            terms = quote(proposed_amount, proposed_interest_rate if proposed_interest_rate is not None else product.annual_rate, term_months, product.interest_method, "annual", proposed_term_days)
            proposed_repayment = _decimal(terms.get("installment_amount"))
        except (ValueError, ArithmeticError):
            proposed_repayment = None
    kyc = profile.kyc_status if profile else None
    documents = _document_summary(db, customer.id)
    active_loans = list(db.scalars(select(Loan).where(Loan.customer_id == customer.id, Loan.status == "active")))
    overdue = 0
    for loan in active_loans:
        overdue += 1 if any(item.status == "overdue" for item in loan.installments) else 0
    missing: list[str] = []
    if income <= 0:
        missing.append("A monthly income source is required.")
    if not profile or not profile.employment_category:
        missing.append("Employment or income category is required.")
    if not kyc or kyc.lower() not in {"verified", "approved", "complete", "completed"}:
        missing.append("Customer KYC is not complete.")
    if documents["total"] == 0:
        missing.append("No supporting customer documents have been recorded.")
    if proposed_amount is not None and product:
        if proposed_amount < product.min_amount or proposed_amount > product.max_amount:
            missing.append("The proposed amount is outside the selected product limits.")
    if product and (proposed_term_months or proposed_term_days):
        term_days = proposed_term_days or (proposed_term_months or 1) * 30
        if product.min_term_days and term_days < product.min_term_days or product.max_term_days and term_days > product.max_term_days:
            missing.append("The proposed duration is outside the selected product limits.")
    risks: list[dict[str, str]] = []
    if income <= 0:
        risks.append({"code": "missing_income", "label": "Income information is missing", "severity": "high", "precaution": "Request verified income evidence before approval."})
    if not kyc or kyc.lower() not in {"verified", "approved", "complete", "completed"}:
        risks.append({"code": "kyc_incomplete", "label": "KYC is incomplete", "severity": "medium", "precaution": "Complete identity and customer-document review."})
    if overdue:
        risks.append({"code": "overdue_installment", "label": "An overdue installment exists", "severity": "high", "precaution": "Review arrears and repayment capacity."})
    if proposed_repayment is not None and disposable < proposed_repayment:
        risks.append({"code": "unaffordable_repayment", "label": "Proposed repayment exceeds disposable income", "severity": "high", "precaution": "Request a lower amount, longer term or additional evidence."})

    configured_rules = json.loads(template.risk_rules_json or "[]") if template else []
    configured_risk_codes = {item.get("code") for item in configured_rules}
    for item in configured_rules:
        code = item.get("code")
        condition_met = code in {risk["code"] for risk in risks} or (code == "insufficient_information" and bool(missing))
        if condition_met and code not in {risk["code"] for risk in risks}:
            risks.append({"code": code or "configured_risk", "label": item.get("label", "Configured risk"), "severity": item.get("severity", "medium"), "precaution": item.get("precaution", "Review the customer's supporting information.")})
    for item in _published_configs(db, "risk_advisory"):
        code = item.get("code")
        if code in {risk["code"] for risk in risks} and item.get("precaution"):
            for risk in risks:
                if risk["code"] == code:
                    risk["precaution"] = item["precaution"]

    score: Decimal | None = None
    recommendation = "insufficient_information"
    risk_level = "unassessed"
    breakdown: list[dict[str, Any]] = []
    if template:
        criteria = json.loads(template.criteria_json or "[]")
        values = {
            "income": 100 if income > 0 else 0,
            "affordability": 100 if proposed_repayment is None or disposable >= proposed_repayment else 0,
            "verification": 100 if not missing else max(0, 100 - len(missing) * 25),
            "history": 0 if overdue else 100,
        }
        total_weight = sum(_decimal(item.get("weight")) for item in criteria) or Decimal("1")
        score = (sum((_decimal(item.get("weight")) * _decimal(values.get(item.get("key"), 0)) for item in criteria), Decimal("0")) / total_weight).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for item in criteria:
            breakdown.append({"key": item.get("key"), "label": item.get("label", item.get("key", "Criterion")), "weight": float(_decimal(item.get("weight"))), "score": float(values.get(item.get("key"), 0)), "explanation": item.get("description", "")})
        risk_level = "high" if any(item["severity"] == "high" for item in risks) else "medium" if risks else "low"
        recommendation = "not_eligible" if any(item["severity"] == "high" for item in risks) else "conditionally_eligible" if risks else "eligible"
        published_classifications = _published_configs(db, "risk_classification")
        if published_classifications and score is not None:
            matching = [item for item in published_classifications if item.get("minimum_score") is not None and item.get("maximum_score") is not None and Decimal(str(item["minimum_score"])) <= score <= Decimal(str(item["maximum_score"]))]
            if matching:
                risk_level = str(matching[0].get("risk_level") or matching[0].get("name") or risk_level).lower().replace(" ", "_")
    else:
        recommendation = "assessment_policy_not_configured"
        risk_level = "unassessed"
    result = {
        "customer": {"id": customer.id, "name": f"{customer.first_name} {customer.last_name}".strip(), "email": customer.email, "reference": profile.customer_reference if profile else None},
        "category": category,
        "customer_profile": {
            "employment_category": profile.employment_category if profile else None,
            "employer": profile.employer if profile else None,
            "business_name": profile.business_name if profile else None,
            "employment_status": profile.employment_status if profile else None,
            "gross_monthly_salary": str(profile.gross_monthly_salary) if profile and profile.gross_monthly_salary is not None else None,
            "net_monthly_salary": str(profile.net_monthly_salary) if profile and profile.net_monthly_salary is not None else None,
            "other_income": str(profile.other_income) if profile and profile.other_income is not None else None,
            "financial_commitments": str(profile.financial_commitments) if profile and profile.financial_commitments is not None else None,
            "kyc_status": kyc,
        },
        "loan_context": {"product_id": product.id if product else None, "product_name": product.name if product else None, "proposed_amount": str(proposed_amount) if proposed_amount is not None else (str(application.amount) if application else None), "proposed_interest_rate": str(proposed_interest_rate) if proposed_interest_rate is not None else None, "proposed_term_months": proposed_term_months or (application.term_months if application else None), "proposed_term_days": proposed_term_days or (application.term_days if application else None)},
        "financial_analysis": {"monthly_income": str(income), "monthly_obligations": str(obligations), "disposable_income": str(disposable), "proposed_repayment": str(proposed_repayment) if proposed_repayment is not None else None, "active_loans": len(active_loans), "overdue_loans": overdue},
        "verification": {"kyc_status": kyc, "documents": documents, "external_verification": "not_configured"},
        "score_breakdown": breakdown,
        "risks": risks,
        "precautions": [item["precaution"] for item in risks],
        "missing_information": missing,
        "policy": {"template_id": template.id if template else None, "template_name": template.name if template else None, "template_version": template.version if template else None},
    }
    status = "completed" if template else "insufficient_information"
    return result, score, risk_level, recommendation, missing


def run_credit_assessment(db: Session, customer: User, application: LoanApplication | None = None, product: LoanProduct | None = None, actor_id: int | None = None, mode: str = "general", triggered_by: str = "manual", proposed_amount: Decimal | None = None, proposed_interest_rate: Decimal | None = None, proposed_term_months: int | None = None, proposed_term_days: int | None = None, repayment_frequency: str = "monthly") -> CreditAssessment:
    profile = customer.profile or db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id))
    category = _category(profile)
    template, assignment = _published_template(db, category, application.product_id if application else product.id if product else None)
    if application and product is None:
        product = db.get(LoanProduct, application.product_id)
    result, score, risk_level, recommendation, _ = _assessment_result(db, customer, profile, application, product, template, category, proposed_amount, proposed_interest_rate, proposed_term_months, proposed_term_days)
    assessment = CreditAssessment(
        reference=f"ATB-CA-{datetime.now(timezone.utc).year}-{secrets.token_hex(4).upper()}",
        customer_id=customer.id,
        application_id=application.id if application else None,
        product_id=product.id if product else None,
        template_id=template.id if template else None,
        template_version=template.version if template else None,
        mode=mode,
        status="completed" if template else "insufficient_information",
        customer_category=category,
        score=score,
        risk_level=risk_level,
        recommendation=recommendation,
        version=_latest_version(db, customer.id, application.id if application else None),
        input_snapshot_json=json.dumps({"customer_id": customer.id, "application_id": application.id if application else None, "product_id": product.id if product else None, "proposed_amount": str(proposed_amount) if proposed_amount is not None else None, "proposed_interest_rate": str(proposed_interest_rate) if proposed_interest_rate is not None else None, "proposed_term_months": proposed_term_months, "proposed_term_days": proposed_term_days, "repayment_frequency": repayment_frequency}, default=str),
        result_snapshot_json=json.dumps(result, default=str),
        triggered_by=triggered_by,
        created_by_id=actor_id,
    )
    db.add(assessment)
    db.flush()
    return assessment


def assessment_payload(db: Session, assessment: CreditAssessment) -> dict[str, Any]:
    result = json.loads(assessment.result_snapshot_json or "{}")
    reviews = list(db.scalars(select(CreditAssessmentReview).where(CreditAssessmentReview.assessment_id == assessment.id).order_by(CreditAssessmentReview.created_at.desc())))
    return {
        "id": assessment.id, "reference": assessment.reference, "customer_id": assessment.customer_id, "application_id": assessment.application_id, "product_id": assessment.product_id,
        "template_id": assessment.template_id, "template_version": assessment.template_version, "mode": assessment.mode, "status": assessment.status, "customer_category": assessment.customer_category,
        "score": float(assessment.score) if assessment.score is not None else None, "risk_level": assessment.risk_level, "recommendation": assessment.recommendation, "version": assessment.version,
        "triggered_by": assessment.triggered_by, "created_by_id": assessment.created_by_id, "created_at": assessment.created_at, "result": result,
        "reviews": [{"id": item.id, "reviewer_id": item.reviewer_id, "decision": item.decision, "reason": item.reason, "override": item.override, "created_at": item.created_at} for item in reviews],
    }


def render_credit_assessment_pdf(db: Session, assessment: CreditAssessment) -> bytes:
    import pymupdf as fitz

    payload = assessment_payload(db, assessment)
    result = payload["result"]
    document = fitz.open()
    page = document.new_page(width=fitz.paper_size("a4")[0], height=fitz.paper_size("a4")[1])
    y = 48
    lines = [
        ("ATBRIDGE CREDIT ASSESSMENT REPORT", 16, True),
        (f"Reference: {payload['reference']}", 10, False),
        (f"Customer: {result.get('customer', {}).get('name', payload['customer_id'])}", 10, False),
        (f"Category: {payload['customer_category']}    Score: {payload['score'] if payload['score'] is not None else 'Unassessed'}", 10, False),
        (f"Risk: {payload['risk_level']}    Recommendation: {payload['recommendation']}", 10, False),
        ("", 10, False),
        ("Financial analysis", 12, True),
    ]
    financial = result.get("financial_analysis", {})
    for key, value in financial.items():
        lines.append((f"{key.replace('_', ' ').title()}: {value}", 10, False))
    lines.extend([("", 10, False), ("Verification and risk notes", 12, True)])
    for item in result.get("missing_information", []):
        lines.append((f"Missing: {item}", 10, False))
    for item in result.get("risks", []):
        lines.append((f"Risk ({item.get('severity', 'review')}): {item.get('label', '')}", 10, False))
        lines.append((f"Precaution: {item.get('precaution', '')}", 10, False))
    lines.extend([("", 10, False), ("Score breakdown", 12, True)])
    for item in result.get("score_breakdown", []):
        lines.append((f"{item.get('label', item.get('key', 'Criterion'))}: {item.get('score', 0)} / 100 (weight {item.get('weight', 0)})", 10, False))
    for text_value, size, bold in lines:
        if y > page.rect.height - 48:
            page = document.new_page(width=fitz.paper_size("a4")[0], height=fitz.paper_size("a4")[1])
            y = 48
        if text_value:
            page.insert_text((48, y), text_value[:140], fontsize=size, fontname="hebo" if bold else "helv", color=(0.02, 0.20, 0.15))
        y += 20 if size >= 12 else 16
    output = document.tobytes()
    document.close()
    return output
