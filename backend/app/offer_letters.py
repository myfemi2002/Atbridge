"""Dynamic, private loan-offer document generation.

The reference PDF is treated as a layout and content map only.  Contractual
terms come from Atbridge's approved application/product records and settings;
sample-lender terms are never copied into a live offer automatically.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import textwrap

import pymupdf as fitz
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .models import CustomerProfile, LoanApplication, LoanOffer, LoanOfferAcceptedDocument, LoanOfferAcceptance, LoanOfferDocument, LoanProduct, LoanProductConfiguration, OfferLetterTemplate, OfferLetterTemplateProduct, OfferLetterTemplateVersion, User
from .offer_letter_templates import html_to_text


def _value(value: object | None, fallback: str = "Not provided") -> str:
    if value is None or str(value).strip() == "":
        return fallback
    return str(value).strip()


def _money(value: Decimal | None) -> str:
    amount = Decimal(value or 0).quantize(Decimal("0.01"))
    return f"NGN {amount:,.2f}"


def _json(value: str | None, fallback: object) -> object:
    try:
        return json.loads(value or "")
    except (TypeError, ValueError):
        return fallback


def _term(application: LoanApplication) -> str:
    if application.term_days:
        return f"{application.term_days} day(s)"
    return f"{application.term_months} month(s)"


def build_offer_snapshot(db: Session, application: LoanApplication, offer: LoanOffer, settings: Settings) -> dict:
    product = db.get(LoanProduct, application.product_id)
    configuration = db.scalar(select(LoanProductConfiguration).where(LoanProductConfiguration.product_id == application.product_id))
    customer = db.get(User, application.applicant_id)
    profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == application.applicant_id))
    issued_at = offer.issued_at or datetime.now(timezone.utc)
    expiry = issued_at + timedelta(days=settings.offer_letter_validity_days) if settings.offer_letter_validity_days else None
    full_name = " ".join(part for part in [_value(customer.first_name if customer else None, "Customer"), _value(customer.last_name if customer else None, "")] if part).strip()
    rate = application.approved_interest_rate or application.default_interest_rate or (product.annual_rate if product else Decimal("0"))
    snapshot = {
        "document": {
            "template_version": settings.offer_letter_template_version,
            "offer_reference": f"ATB-OFFER-{issued_at.year}-{offer.id:06d}",
            "offer_version": offer.version,
            "letter_date": issued_at.strftime("%B, %Y"),
            "generated_at": issued_at.isoformat(),
            "live_enabled": settings.offer_letter_live_enabled,
        },
        "company": {
            "name": _value(settings.offer_letter_company_name, "Atbridge Loan"),
            "address": _value(settings.offer_letter_company_address),
            "phone": _value(settings.offer_letter_company_phone),
            "email": _value(settings.offer_letter_company_email),
            "signatory_name": _value(settings.offer_letter_signatory_name),
            "signatory_title": _value(settings.offer_letter_signatory_title),
        },
        "customer": {
            "name": full_name,
            "reference": _value(profile.customer_reference if profile else None),
            "email": _value(customer.email if customer else None),
            "phone": _value(customer.phone if customer else None),
            "address": _value(profile.address if profile else None),
            "business_name": _value(profile.business_name if profile else None),
            "business_address": _value(profile.business_address if profile else None),
            "occupation": _value(profile.job_designation if profile else None, _value(profile.employment_category if profile else None)),
        },
        "loan": {
            "application_reference": application.reference,
            "product_name": _value(product.name if product else None),
            "purpose": _value(application.purpose),
            "principal": str(offer.principal),
            "interest_rate": str(rate),
            "rate_period": _value(configuration.rate_period if configuration else None, "Configured product period"),
            "interest_method": _value(product.interest_method if product else None),
            "interest_amount": str(offer.interest_amount),
            "total_repayable": str(offer.total_repayable),
            "installment_amount": str(offer.installment_amount),
            "term": _term(application),
            "repayment_frequency": _value(product.repayment_frequency if product else None),
            "fees": _json(configuration.fees_json if configuration else None, []),
            "penalties": _json(configuration.penalties_json if configuration else None, []),
            "security": _json(configuration.security_json if configuration else None, {}),
        },
        "validity": {
            "issued_at": issued_at.isoformat(),
            "expires_at": expiry.isoformat() if expiry else None,
            "configured": bool(settings.offer_letter_validity_days),
        },
        "policy": {
            "status": "configured" if settings.offer_letter_live_enabled else "preview_only",
            "unconfigured_sections": ["repayment schedule", "security/collateral", "guarantor conditions", "insurance", "data sharing", "default and set-off clauses", "signatory and witness details"],
        },
    }
    template = db.get(OfferLetterTemplate, offer.offer_template_id) if offer.offer_template_id else None
    template_version = None
    if template:
        template_version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id, OfferLetterTemplateVersion.version == offer.offer_template_version, OfferLetterTemplateVersion.status == "published"))
    if not template or not template_version:
        rows = db.scalars(select(OfferLetterTemplate).where(OfferLetterTemplate.status == "published").order_by(OfferLetterTemplate.name)).all()
        candidates = []
        for item in rows:
            assignment = db.scalar(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == item.id, OfferLetterTemplateProduct.product_id == application.product_id))
            if not assignment and item.assigned_product_id != application.product_id:
                continue
            current = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == item.id, OfferLetterTemplateVersion.status == "published").order_by(OfferLetterTemplateVersion.version.desc()))
            if current:
                candidates.append((item, current, bool(assignment.is_default) if assignment else True))
        if candidates:
            template, template_version, _ = next((item for item in candidates if item[2]), candidates[0])
    if template and template_version:
        snapshot["document"]["template_version"] = f"custom-{template.id}-v{template_version.version}"
        snapshot["document"]["template_id"] = template.id
        snapshot["document"]["template_version_number"] = template_version.version
        snapshot["template"] = {
            "id": template.id,
            "name": template.name,
            "version": template_version.version,
            "content_html": template_version.content_html,
            "content_text": template_version.content_text,
            "content_hash": template_version.content_hash,
        }
    return snapshot


def _render_pdf(snapshot: dict, acceptance: dict | None = None) -> bytes:
    document = fitz.open()
    width, height = fitz.paper_size("a4")
    title = snapshot["company"]["name"]
    preview = not snapshot["document"]["live_enabled"]

    def page_header(page: fitz.Page, page_number: int) -> None:
        page.insert_text((42, 42), title, fontsize=16, fontname="hebo", color=(0.02, 0.33, 0.25))
        page.insert_text((42, 61), "Dynamic loan offer letter", fontsize=9, fontname="helv", color=(0.25, 0.28, 0.32))
        page.insert_text((width - 180, 42), snapshot["document"]["offer_reference"], fontsize=9, fontname="helv", color=(0.25, 0.28, 0.32))
        page.draw_line((42, 74), (width - 42, 74), color=(0.75, 0.78, 0.80), width=0.8)
        page.insert_text((42, height - 28), f"Page {page_number} of 4  |  Confidential", fontsize=8, fontname="helv", color=(0.35, 0.38, 0.42))
        if preview:
            page.insert_text((width - 170, height - 28), "PREVIEW — POLICY CONFIGURATION REQUIRED", fontsize=7, fontname="helv", color=(0.75, 0.16, 0.05))

    def add_page(page_number: int, heading: str, blocks: list[tuple[str, str]]) -> None:
        page = document.new_page(width=width, height=height)
        page_header(page, page_number)
        y = 112
        page.insert_text((42, y), heading, fontsize=18, fontname="hebo", color=(0.03, 0.08, 0.16))
        y += 30
        for label, body in blocks:
            page.insert_text((42, y), label, fontsize=10, fontname="hebo", color=(0.02, 0.33, 0.25))
            y += 16
            lines = []
            for paragraph in str(body).split("\n"):
                lines.extend(textwrap.wrap(paragraph, width=96) or [""])
            box_height = max(24, len(lines) * 13 + 8)
            page.insert_textbox((42, y, width - 42, y + box_height), "\n".join(lines), fontsize=9.5, fontname="helv", color=(0.12, 0.14, 0.18), lineheight=1.2)
            y += box_height + 14
            if y > height - 65:
                break

    customer = snapshot["customer"]
    loan = snapshot["loan"]
    company = snapshot["company"]
    validity = snapshot["validity"]
    policy_note = "This preview contains only terms approved in the Atbridge database. Policy-sensitive clauses remain disabled until configured by an authorized administrator." if preview else "This offer is generated from the approved Atbridge loan terms and configured policy."
    add_page(1, "LETTER OF OFFER", [
        ("Borrower", f"{customer['name']}\nCustomer reference: {customer['reference']}\nEmail: {customer['email']} | Phone: {customer['phone']}\nAddress: {customer['address']}"),
        ("Offer summary", f"Application reference: {loan['application_reference']}\nLoan product: {loan['product_name']}\nPurpose: {loan['purpose']}\nApproved principal: {_money(Decimal(loan['principal']))}\nInterest: {loan['interest_rate']}% ({loan['rate_period']}, {loan['interest_method']})\nTerm: {loan['term']} | Repayment frequency: {loan['repayment_frequency']}"),
        ("Repayment", f"Total interest: {_money(Decimal(loan['interest_amount']))}\nTotal repayable: {_money(Decimal(loan['total_repayable']))}\nConfigured installment: {_money(Decimal(loan['installment_amount']))}"),
        ("Important configuration notice", policy_note),
    ])
    add_page(2, "TERMS AND CONDITIONS", [
        ("Fees and charges", json.dumps(loan["fees"], ensure_ascii=False) if loan["fees"] else "No fees are configured for this product."),
        ("Penalties and default", json.dumps(loan["penalties"], ensure_ascii=False) if loan["penalties"] else "No penalty terms are configured for this product. Default and recovery clauses require Atbridge policy approval before activation."),
        ("Security and guarantors", json.dumps(loan["security"], ensure_ascii=False) if loan["security"] else "No collateral or guarantor condition is configured for this offer."),
        ("Availability and use", "The approved amount and purpose are limited to the values shown in this offer. Any change requires a new authorized review and offer version."),
        ("Unconfigured sample clauses", "Collateral, insurance, set-off, credit reporting, data sharing, legal expenses and other sample clauses are intentionally not copied from the reference lender document."),
    ])
    add_page(3, "VALIDITY, CONDITIONS AND DISCLOSURES", [
        ("Offer validity", f"Issued: {validity['issued_at']}\nExpiry: {validity['expires_at'] or 'Not configured — offer expiry must be configured before live use.'}"),
        ("Conditions precedent", "Any conditions required before drawdown must be configured in Atbridge policy and displayed here from the database. No external lender conditions are assumed."),
        ("Customer information", f"Business name: {customer['business_name']}\nBusiness address: {customer['business_address']}\nOccupation/employment: {customer['occupation']}"),
        ("Policy review required", "Insurance, declarations, representations, change-in-circumstances duties, credit-bureau/data-sharing notices and legal-cost provisions are placeholders for approved Atbridge wording."),
    ])
    acceptance_blocks = [
        ("Customer declaration", "I confirm that I have reviewed the loan terms shown in this offer and agree that acceptance is recorded electronically against this offer version. The final contract is subject to Atbridge policy and applicable law."),
        ("Electronic acceptance", f"Borrower: {customer['name']}\nApplication reference: {loan['application_reference']}\nOffer reference: {snapshot['document']['offer_reference']}\nAcceptance status: Recorded by the authenticated customer in the Atbridge portal."),
        ("Lender signatory", f"Name: {company['signatory_name']}\nTitle: {company['signatory_title']}\nCompany: {company['name']}\nContact: {company['email']} | {company['phone']}"),
        ("Witness / additional signature", "Witness details are not collected in the current Atbridge onboarding schema. Add and approve a witness workflow before making this section a legal requirement."),
        ("Document status", "PREVIEW ONLY — not a live contractual instrument until the company identity, signatory, validity, policy clauses and legal review settings are completed." if preview else "Generated from configured Atbridge policy and approved loan data."),
    ]
    if acceptance:
        acceptance_blocks.extend([
            ("Customer electronic signature", f"Signature method: {acceptance['signature_method']}\nSigned by: {acceptance.get('typed_signature') or 'Drawn signature stored securely'}"),
            ("Acceptance record", f"Acceptance reference: {acceptance['acceptance_reference']}\nAccepted at: {acceptance['accepted_at']}\nDeclaration: {acceptance['acceptance_declaration']}\nOriginal offer SHA-256: {acceptance['original_document_sha256']}"),
        ])
    add_page(4, "ACCEPTANCE OF OFFER", acceptance_blocks)
    return document.tobytes(garbage=4, deflate=True)


def _render_service_connect_pdf(snapshot: dict, acceptance: dict | None = None) -> bytes:
    """Render the supplied Service Connect offer wording with database values filled in."""
    document = fitz.open()
    width, height = fitz.paper_size("a4")
    customer = snapshot["customer"]
    loan = snapshot["loan"]
    company = snapshot["company"]
    title = company["name"]
    preview = not snapshot["document"]["live_enabled"]
    sections: list[tuple[str, str]] = [
        ("", f"{snapshot['document']['letter_date']}\nName: {customer['name']}\nHome Address: {customer['address']}\nShop Address: Shop {customer['business_address']}\nPhone No: {customer['phone']}"),
        ("LETTER OF OFFER", f"Further to your application for a credit facility and our subsequent discussions, we are pleased to inform you that {company['name']} (\u201cthe Lender\u201d), a duly registered Money Lending Company, has approved a Time loan (\u201cfacility\u201d) under the following terms and conditions:"),
        ("", f"Borrower: {customer['name']}\nAmount: {_money(Decimal(loan['principal']))}\nPurpose: To augment working capital required to stock up products for trading.\nTenor: {loan['term']}\nInterest Rate: The interest rate for the facility shall be {loan['interest_rate']}% flat per month\nManagement fee: Maximum 1% flat payable upfront\nPenal Rate for Late 20% flat per month on unpaid instalment in addition to the current\nRepayment: interest rate applied on the outstanding debt.\nRepayment Source: i) Cash flow from normal business transaction\nii) Inflows from other sources acceptable.\nPrincipal & Interest: Daily repayment in line with the contribution card attached hereto."),
        ("Collateral Security / Support", "The facility shall be secured with the following:\n1. Original Shop receipt of the borrower.\n2. Stock in trade in the borrower’s shop."),
        ("Availability / Utilization", "This facility shall be available for utilization only upon satisfactory compliance with the conditions precedent to draw down"),
        ("Conditions Precedents to Disbursement", "1. Loan application form\n2. Execution of this offer letter.\n3. Submission of Original Shop receipt"),
        ("Commencement Date", "This facility shall commence upon draw down or on the date of disbursement notwithstanding the date on the offer letter or date of execution."),
        ("Other Conditions", "The Lender reserves the right to withhold further disbursement, recall or cancel the facility for reasons of default or non-compliance with the Covenants hereunder and the occurrence of any or all of the following events:\n\n1. If the Borrower fails to utilize the facility for the purpose for which it was granted.\n2. If the Borrower shall commit any breach or fail to observe or perform the other obligations on its part as contained in this offer letter or fails to keep to the agreed repayment terms.\n3. The Lender may upon three (3) days notice to the Borrower, vary some or all the terms and conditions of the offer to reflect the prevailing conditions in monetary authorities’ regulations\n4. If any daily collection on the facility is not paid on the date thereof, same shall immediately be added to the principal sum outstanding and shall accordingly attract interest at the rate herein stated.\n5. Availability of funds is subject to the lender’s ability to accommodate this facility within its lending limit.\n6. The renewal of the facility shall be subject to the lender’s being satisfied that the facility was properly utilized and liquidated."),
        ("Events of Default", "Notwithstanding anything herein before contained, the facility or balance thereof and other monies herein covenanted to be paid whether by way of interest or otherwise shall become immediately due and payable on the demand being made in respect of such on the occurrence of any of the following events:\n\n1. If the Borrower shall fail to pay any sum outstanding as and when due\n2. If the Borrower commits any breach or fail to observe or perform the other obligations on its part contained in this offer letter.\n3. If any representation or warranty given or made by the Borrower in this Agreement or in any notice or certificate or statement, delivered or made pursuant herein is inaccurate in any respect when made or delivered.\n4. If there should in the opinion of the Lender be a material adverse change in the financial condition of the Borrower;\n5. If any government consent required by law for the validity, enforceability or legality of this offer letter or the performance of the terms thereof ceases to be or is not for any reason in full force and effect. In any such event and at any time thereafter if such event shall be continuing, the Lender shall by written notice to the Borrower, declare that portion of the facility outstanding has become immediately payable whereupon the same shall become so payable together with interest accrued thereon."),
        ("RIGHT OF SET-OFF", f"The Borrower covenants that in addition to any general lien or similar right to which {company['name']} as a lender may be entitled by law, {company['name']} may at anytime and without notice to the borrower combine or consolidate all or any of the borrower’s accounts with any liabilities and set off or transfer any sum or sums standing to the credit of anyone or more of such accounts in or towards satisfaction of the Borrower’s liabilities to {company['name']} or any other respect whether such liabilities be actual or contingent, primary or collateral and several or joint."),
        ("COVENANTS", f"The Borrower hereby covenants with the Lender as follows:\n\n1. That the facility account / current account would be sufficiently funded up-front to absorb interest, commission and other charges.\n2. That the Borrower hereby irrevocably and unconditionally undertakes to provide the lender with the Bank Verification Number (BVN) and all other relevant information including without limitation, Name, Address, Date of Birth, Gender, amongst others for the purpose of retaining such information and data on the CRMS portal.\n3. That the Borrower hereby irrevocably and unconditionally authorises the Lender to disclose all information and/or document relating to the Company and/or any of its directors or officers to CRMS for the purpose of retaining such information and/or document on the CRMS portal.\n4. By signing this offer letter/loan agreement and by drawing on the loan, the borrower covenants to repay the loan as and when due. In the event that the borrower fails to repay the loan as agreed, and the loan becomes delinquent, the Lender shall have the right to report the delinquent loan to the CBN through the Credit Risk Management System (CRMS) or by any means, and request the CBN to exercise its regulatory power to direct all Banks and other financial institutions under its regulatory purview to set-off the borrower’s indebtedness from any money standing to the borrower’s credit in any bank account and from any money standing to the borrower’s credit in any bank account and from any other financial assets they may be available in any Nigeria Bank.\n5. That this facility gives the Lender the right to share the borrower’s information and/or document (\"Data\") with any service provide or third party engaged by the Lender to provide any service or support to the Lender and/or Customer pursuant to this Facility. Consequently, by accepting the facility, the Customer hereby consents to the collection, processing, use and transfer of its Data, within or outside Nigeria, for the purposes stated herein."),
        ("LEGAL AND OTHER EXPENSES", "The Borrower shall reimburse the Lender for all reasonable out of pocket expenses, costs, and charges incurred by the Lender in connection with the preparation , execution, administration and enforcement of the terms of this offer letter, including but not limited to Solicitors fees, Stamp Duties and Registration fees. Such charges and costs shall in the event of non-payment by the Borrower on demand be added to the facility and other moneys owing under the terms of this offer letter and shall bear interest accordingly."),
        ("INSURANCE", "The Lender shall provide a pool of at least three insurance companies (for the Borrower to choose one) to provide annual insurance.\n\nThe Borrower shall maintain a comprehensive insurance against loss or damage by fire, earthquake, rain or windstorm, tornado, civil commotion and such other risks as the Lender may from time to time consider necessary from any of the list of insurance companies to be provided by the Lender in the joint names of the Lender and the Borrower shall duly pay all premiums for keeping such insurance. The Lender’s interest as first loss payee must be duly endorsed on the insurance policy."),
        ("REPRESENTATIONS AND WARRANTIES", "The Borrower represents and warrants that:\n\n1 The Borrower has the right to accept this facility and has taken all necessary actions to authorise same upon the terms and conditions herein.\n2 The Borrower is not in default or under any obligation in respect of any borrowed money that the acceptance of this facility will not be or result in a breach of or default under any provisions of any other agreement to which the Borrower is a party.\n3 It is agreed that the facility herein granted shall be cancelled and the outstanding sums shall become payable forthwith upon demand thereof if any event or series of events (including without limitation, any material adverse change in the business, assets or financial condition of the Borrower) occurs, which in the opinion of the Lender may affect the ability or willingness of the Borrower to repay the facility."),
        ("CHANGE IN CIRCUMSTANCE", "If the Lender has determined that the introduction of or change in any applicable law or government or other regulatory authority charged with the administration thereof or court of competent jurisdiction or if any extra-ordinary situation arises such that the continuance of the facility transaction in the opinion of the lender makes it impossible for the Lender to continue with the facility transaction or to discharge its obligations herein, or makes it apparent that it is unlawful or illegal for the Borrower or the Lender to fund or maintain or perform their obligations as contemplated by the terms of this Offer Letter, the Lender shall forthwith give notice of such occurrence to the Borrower and the commitment shall forthwith be cancelled or discharged and the Borrower shall on the next succeeding payment date or such earlier date as may be required repay to the Lender the principal amount so disbursed together with accrued interest, if any, and other amount due to the Lender hereunder."),
        ("REMEDIES AND WAIVERS", "Failure or delay by the Lender in exercising any remedy, power or right as a Lender shall not be considered as a waiver or impairment thereof nor shall it affect or impair any such remedies, powers or rights in respect of any default."),
        ("VALIDITY", "This offer elapses if not accepted within 4 (four) days from the date of the offer and if upon acceptance the conditions precedent in the offer are not met within 5 (five) days from the date of the offer.\n\nIf the terms and conditions stated above are acceptable to you, kindly indicate your acceptance by executing this offer letter as provided hereunder and return same."),
        ("Acceptance", f"Yours faithfully,\nFor: {company['name']}\n\n---------------------------------\n{company['signatory_name']}\n{company['signatory_title']}\n\nI, ………………………………………….. HEREBY ACCEPT THIS OFFER AND HOLD MYSELF BOUND BY THE TERMS AND CONDITIONS HEREIN STATED.\n\nNAME __________________________\nSIGNATURE_____________________\nDATE___________________________\n\nIN THE PRESENCE OF\nNAME: _______________________________\nSIGNATURE: _________________________\nDATE________________________________\nADDRESS____________________________"),
    ]
    if acceptance:
        sections.append(("Electronic acceptance record", f"Signature method: {acceptance['signature_method']}\nSigned by: {acceptance.get('typed_signature') or 'Drawn signature stored securely'}\nAcceptance reference: {acceptance['acceptance_reference']}\nAccepted at: {acceptance['accepted_at']}\nDeclaration: {acceptance['acceptance_declaration']}\nOriginal offer SHA-256: {acceptance['original_document_sha256']}"))

    page_lines: list[list[str]] = []
    current: list[str] = []
    max_lines = 52
    for heading, body in sections:
        lines = [heading] if heading else []
        for paragraph in body.split("\n"):
            lines.extend(textwrap.wrap(paragraph, width=112) or [""])
        if current and len(current) + len(lines) > max_lines:
            page_lines.append(current)
            current = []
        current.extend(lines)
    if current:
        page_lines.append(current)
    page_count = len(page_lines)
    snapshot["document"]["page_count"] = page_count

    for page_number, lines in enumerate(page_lines, start=1):
        page = document.new_page(width=width, height=height)
        page.insert_text((42, 42), title, fontsize=15, fontname="hebo", color=(0.02, 0.33, 0.25))
        page.insert_text((42, 61), "LETTER OF OFFER", fontsize=8.5, fontname="helv", color=(0.25, 0.28, 0.32))
        page.insert_text((width - 190, 42), snapshot["document"]["offer_reference"], fontsize=8.5, fontname="helv", color=(0.25, 0.28, 0.32))
        page.draw_line((42, 74), (width - 42, 74), color=(0.75, 0.78, 0.80), width=0.8)
        page.insert_textbox((42, 92, width - 42, height - 48), "\n".join(lines), fontsize=8.2, fontname="helv", color=(0.12, 0.14, 0.18), lineheight=1.12)
        footer = f"Page {page_number} of {page_count}  |  Confidential"
        if preview:
            footer += "  |  PREVIEW ONLY"
        page.insert_text((42, height - 28), footer, fontsize=7.5, fontname="helv", color=(0.35, 0.38, 0.42))
    return document.tobytes(garbage=4, deflate=True)


_render_pdf = _render_service_connect_pdf


def _template_variables(snapshot: dict, acceptance: dict | None = None) -> dict[str, str]:
    customer = snapshot["customer"]
    loan = snapshot["loan"]
    company = snapshot["company"]
    validity = snapshot["validity"]
    customer_signature = ""
    acceptance_date = ""
    if acceptance:
        customer_signature = str(acceptance.get("typed_signature") or "Drawn signature recorded electronically")
        acceptance_date = _value(acceptance.get("accepted_at"))
    return {
        "company_name": _value(company.get("name")),
        "company_address": _value(company.get("address")),
        "offer_date": _value(snapshot["document"].get("letter_date")),
        "customer_full_name": _value(customer.get("name")),
        "home_address": _value(customer.get("address")),
        "shop_address": _value(customer.get("business_address")),
        "phone_number": _value(customer.get("phone")),
        "loan_amount": _money(Decimal(loan.get("principal") or 0)),
        "loan_purpose": _value(loan.get("purpose")),
        "loan_tenor": _value(loan.get("term")),
        "interest_rate": _value(loan.get("interest_rate")),
        "interest_calculation_method": _value(loan.get("interest_method")),
        "interest_rate_period": _value(loan.get("rate_period")),
        "management_fee": "Configured in product fees",
        "late_repayment_penalty": "Configured in product penalties",
        "repayment_source": "Cash flow from normal business transaction; inflows from other acceptable sources.",
        "repayment_frequency": _value(loan.get("repayment_frequency")),
        "collateral_details": json.dumps(loan.get("security"), ensure_ascii=False) if loan.get("security") else "No collateral configured",
        "signatory_name": _value(company.get("signatory_name")),
        "signatory_designation": _value(company.get("signatory_title")),
        "offer_validity": _value(validity.get("expires_at"), "Not configured"),
        # These fields are deliberately empty until the customer completes the
        # acceptance action. The accepted PDF receives the actual signature
        # method/value and timestamp through the acceptance snapshot.
        "customer_signature": customer_signature,
        "acceptance_date": acceptance_date,
        "witness_name": "",
        "witness_signature": "",
        "witness_date": "",
        "witness_address": "",
    }


def _render_template_pdf(snapshot: dict, acceptance: dict | None = None) -> bytes:
    """Render the same sanitized template content used by the editor preview."""
    document = fitz.open()
    width, height = fitz.paper_size("a4")
    text = snapshot.get("template", {}).get("content_text") or html_to_text(snapshot.get("template", {}).get("content_html", ""))
    variables = _template_variables(snapshot, acceptance)
    required = sorted(set(re.findall(r"\{\{\s*([a-z_]+)\s*\}\}", text)))
    optional_until_acceptance = {"customer_signature", "acceptance_date", "witness_name", "witness_signature", "witness_date", "witness_address"}
    missing = [key for key in required if key not in optional_until_acceptance and (not variables.get(key) or variables[key] in {"Not provided", "Not configured"})]
    if missing:
        raise HTTPException(status_code=422, detail=f"Offer template cannot be issued; missing required value(s): {', '.join(missing)}")
    for key, value in variables.items():
        text = re.sub(r"\{\{\s*" + re.escape(key) + r"\s*\}\}", value, text)
    if acceptance:
        text += f"\n\nElectronic acceptance record\nSignature method: {acceptance['signature_method']}\nAccepted at: {acceptance['accepted_at']}\nAcceptance reference: {acceptance['acceptance_reference']}"
    sections = [line.strip() for line in text.splitlines()]
    sections = [line for line in sections if line or (sections and line == "")]
    # The supplied master is a four-page A4 form. Keep the same practical
    # density so editor previews and issued PDFs remain visually comparable.
    max_lines = 46
    pages: list[list[str]] = []
    current: list[str] = []
    for line in sections:
        wrapped = textwrap.wrap(line, width=112) or [""]
        if current and len(current) + len(wrapped) > max_lines:
            pages.append(current)
            current = []
        current.extend(wrapped)
    if current:
        pages.append(current)
    page_count = max(1, len(pages))
    snapshot["document"]["page_count"] = page_count
    for number, lines in enumerate(pages or [[]], start=1):
        page = document.new_page(width=width, height=height)
        page.insert_text((42, 42), snapshot["company"]["name"], fontsize=15, fontname="hebo", color=(0.02, 0.33, 0.25))
        page.insert_text((42, 61), "LETTER OF OFFER", fontsize=8.5, fontname="helv", color=(0.25, 0.28, 0.32))
        page.insert_text((width - 190, 42), snapshot["document"]["offer_reference"], fontsize=8.5, fontname="helv", color=(0.25, 0.28, 0.32))
        page.draw_line((42, 74), (width - 42, 74), color=(0.75, 0.78, 0.80), width=0.8)
        page.insert_textbox((42, 92, width - 42, height - 50), "\n".join(lines), fontsize=8.2, fontname="helv", color=(0.12, 0.14, 0.18), lineheight=1.12)
        footer = f"Page {number} of {page_count}  |  Confidential"
        if not snapshot["document"]["live_enabled"]:
            footer += "  |  PREVIEW ONLY"
        page.insert_text((42, height - 28), footer, fontsize=7.5, fontname="helv", color=(0.35, 0.38, 0.42))
    return document.tobytes(garbage=4, deflate=True)


def render_offer_template_preview(content_html: str, settings: Settings, template_name: str = "Offer Letter Template") -> bytes:
    now = datetime.now(timezone.utc)
    snapshot = {
        "document": {"template_version": "preview", "offer_reference": "ATB-TEMPLATE-PREVIEW", "offer_version": 1, "letter_date": now.strftime("%B, %Y"), "live_enabled": False},
        "company": {"name": settings.offer_letter_company_name or "Atbridge Loan", "address": settings.offer_letter_company_address or "Not configured", "phone": settings.offer_letter_company_phone or "Not configured", "email": settings.offer_letter_company_email or "Not configured", "signatory_name": settings.offer_letter_signatory_name or "Authorized Signatory", "signatory_title": settings.offer_letter_signatory_title or "Managing Director"},
        "customer": {"name": "Sample Customer", "reference": "ATB-CUS-PREVIEW", "email": "customer@example.com", "phone": "+234 800 000 0000", "address": "Sample home address", "business_address": "Sample shop address", "business_name": "Sample business", "occupation": "Customer"},
        "loan": {"application_reference": "ATB-LA-PREVIEW", "product_name": template_name, "purpose": "Working capital", "principal": "100000", "interest_rate": "10", "rate_period": "monthly", "interest_method": "flat", "interest_amount": "10000", "total_repayable": "110000", "installment_amount": "110000", "term": "34 days", "repayment_frequency": "monthly", "fees": [], "penalties": [], "security": {}},
        "validity": {"issued_at": now.isoformat(), "expires_at": None, "configured": False},
        "template": {"content_html": html_to_text(content_html), "content_text": html_to_text(content_html)},
    }
    return _render_template_pdf(snapshot)


def generate_offer_document(db: Session, application: LoanApplication, offer: LoanOffer, settings: Settings, generated_by_id: int | None = None) -> LoanOfferDocument:
    db.flush()
    existing = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    # A generated offer is the legal snapshot shown to the customer. Never
    # rewrite it after issuance; later template edits apply only to new offers.
    if existing:
        storage_dir = Path(settings.document_storage_path).resolve()
        existing_path = (storage_dir / existing.storage_name).resolve()
        if storage_dir in existing_path.parents and existing_path.is_file():
            return existing
        # The database record is still the immutable source of truth when a
        # file was moved or deleted. Rebuild from that exact snapshot rather
        # than rendering the current template and changing the contract.
        snapshot = json.loads(existing.snapshot_json)
        pdf_bytes = _render_template_pdf(snapshot) if snapshot.get("template") else _render_pdf(snapshot)
        digest = hashlib.sha256(pdf_bytes).hexdigest()
        storage_dir.mkdir(parents=True, exist_ok=True)
        storage_name = f"offer-{offer.id}-v{offer.version}-{digest[:16]}.pdf"
        (storage_dir / storage_name).write_bytes(pdf_bytes)
        existing.storage_name = storage_name
        existing.sha256 = digest
        existing.status = "preview" if not settings.offer_letter_live_enabled else "generated"
        existing.generated_by_id = generated_by_id
        db.flush()
        return existing
    snapshot = build_offer_snapshot(db, application, offer, settings)
    pdf_bytes = _render_template_pdf(snapshot) if snapshot.get("template") else _render_pdf(snapshot)
    digest = hashlib.sha256(pdf_bytes).hexdigest()
    storage_dir = Path(settings.document_storage_path).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    storage_name = f"offer-{offer.id}-v{offer.version}-{digest[:16]}.pdf"
    (storage_dir / storage_name).write_bytes(pdf_bytes)
    if existing:
        existing.offer_reference = snapshot["document"]["offer_reference"]
        existing.template_version = snapshot["document"]["template_version"]
        existing.storage_name = storage_name
        existing.sha256 = digest
        existing.snapshot_json = json.dumps(snapshot, ensure_ascii=False, sort_keys=True)
        existing.status = "preview" if not settings.offer_letter_live_enabled else "generated"
        existing.generated_by_id = generated_by_id
        document = existing
    else:
        document = LoanOfferDocument(offer_id=offer.id, application_id=application.id, offer_version=offer.version, offer_reference=snapshot["document"]["offer_reference"], template_version=snapshot["document"]["template_version"], storage_name=storage_name, sha256=digest, snapshot_json=json.dumps(snapshot, ensure_ascii=False, sort_keys=True), status="preview" if not settings.offer_letter_live_enabled else "generated", generated_by_id=generated_by_id)
        db.add(document)
    db.flush()
    return document


def generate_accepted_offer_document(db: Session, source_document: LoanOfferDocument, acceptance: LoanOfferAcceptance, settings: Settings) -> LoanOfferAcceptedDocument:
    existing = db.scalar(select(LoanOfferAcceptedDocument).where(LoanOfferAcceptedDocument.acceptance_id == acceptance.id))
    if existing:
        return existing
    snapshot = json.loads(source_document.snapshot_json)
    acceptance_data = {
        "signature_method": acceptance.signature_method,
        "typed_signature": acceptance.typed_signature,
        "acceptance_reference": acceptance.acceptance_reference,
        "accepted_at": acceptance.accepted_at.isoformat(),
        "acceptance_declaration": acceptance.acceptance_declaration,
        "original_document_sha256": acceptance.original_document_sha256,
    }
    # Preserve the exact issued template snapshot when the offer was created.
    # Falling back to the legacy renderer here would silently change a signed
    # custom offer into a different document after customer acceptance.
    pdf_bytes = _render_template_pdf(snapshot, acceptance_data) if snapshot.get("template") else _render_pdf(snapshot, acceptance_data)
    digest = hashlib.sha256(pdf_bytes).hexdigest()
    storage_dir = Path(settings.document_storage_path).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    storage_name = f"offer-{acceptance.offer_id}-v{acceptance.offer_version}-accepted-{digest[:16]}.pdf"
    (storage_dir / storage_name).write_bytes(pdf_bytes)
    document = LoanOfferAcceptedDocument(acceptance_id=acceptance.id, offer_id=acceptance.offer_id, storage_name=storage_name, sha256=digest)
    db.add(document)
    db.flush()
    return document
