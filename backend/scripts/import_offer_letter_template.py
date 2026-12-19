"""Import an editable offer-letter HTML file without creating duplicates.

This is intentionally a command-line import rather than an application-startup
seed. It makes the source file explicit, keeps imports repeatable, and never
publishes, archives, assigns, or replaces another administrator's template.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from sqlalchemy import select

# Allow execution as `python scripts/import_offer_letter_template.py` from the
# backend directory without requiring the caller to modify PYTHONPATH.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import SessionLocal
from app.models import OfferLetterTemplate, OfferLetterTemplateVersion
from app.offer_letter_templates import ALLOWED_VARIABLES, content_hash, html_to_text, sanitize_html


TEMPLATE_NAME = "Standard Loan Offer Letter"
REQUIRED_MARKERS = (
    "LETTER OF OFFER",
    "Borrower:",
    "Amount:",
    "Purpose:",
    "Tenor:",
    "Interest Rate:",
    "Management fee:",
    "Penal Rate for Late",
    "Repayment Source:",
    "Principal & Interest:",
    "Collateral Security / Support:",
    "Availability / Utilization:",
    "Conditions Precedents to Disbursement:",
    "Commencement Date:",
    "Other Conditions:",
    "Events of Default:",
    "RIGHT OF SET-OFF:",
    "COVENANTS:",
    "LEGAL AND OTHER EXPENSES:",
    "INSURANCE:",
    "REPRESENTATIONS AND WARRANTIES:",
    "CHANGE IN CIRCUMSTANCE:",
    "REMEDIES AND WAIVERS:",
    "VALIDITY:",
    "Yours faithfully,",
    "IN THE PRESENCE OF",
)


def _validate_contract(text: str) -> None:
    missing = [marker for marker in REQUIRED_MARKERS if marker.lower() not in text.lower()]
    if missing:
        raise ValueError("The supplied template is missing contractual section(s): " + ", ".join(missing))
    lower_text = text.lower()
    for label, expected, next_label in (
        ("Other Conditions", 6, "Events of Default"),
        ("Events of Default", 5, "RIGHT OF SET-OFF"),
        ("COVENANTS", 5, "LEGAL AND OTHER EXPENSES"),
    ):
        start = lower_text.find(label.lower())
        end = lower_text.find(next_label.lower(), start + len(label))
        section = lower_text[start:end if end >= 0 else None]
        number_count = len(re.findall(r"(?:^|\n)\s*[1-9][.)]?\s+", section))
        if number_count < expected:
            raise ValueError(f"The supplied template does not contain all numbered clauses for {label}")


def import_template(source_path: Path) -> tuple[int, int, bool]:
    source = source_path.read_text(encoding="utf-8-sig")
    safe_html = sanitize_html(source)
    if not safe_html:
        raise ValueError("The supplied HTML file has no importable content")

    variables = set(re.findall(r"\{\{\s*([a-z_]+)\s*\}\}", safe_html))
    unknown = sorted(variables - set(ALLOWED_VARIABLES))
    if unknown:
        raise ValueError("Unsupported template variable(s): " + ", ".join(unknown))
    _validate_contract(html_to_text(safe_html))
    digest = content_hash(safe_html)

    with SessionLocal() as db:
        template = db.scalar(select(OfferLetterTemplate).where(OfferLetterTemplate.name == TEMPLATE_NAME).order_by(OfferLetterTemplate.id))
        if template:
            versions = list(db.scalars(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id).order_by(OfferLetterTemplateVersion.version.desc())))
            existing = next((item for item in versions if item.content_hash == digest), None)
            if existing:
                return template.id, existing.version, False
            next_version = (versions[0].version if versions else 0) + 1
        else:
            template = OfferLetterTemplate(
                name=TEMPLATE_NAME,
                description="Imported from Atbridge_Offer_Letter_Template.html. Review, assign to a compatible loan product, then publish.",
                status="draft",
                created_by_id=None,
                updated_by_id=None,
            )
            db.add(template)
            db.flush()
            next_version = 1

        # A new import is always an editable draft. Existing published versions
        # and other templates are deliberately left untouched.
        version = OfferLetterTemplateVersion(
            template_id=template.id,
            version=next_version,
            content_html=safe_html,
            content_text=html_to_text(safe_html),
            content_hash=digest,
            status="draft",
            created_by_id=None,
        )
        db.add(version)
        db.commit()
        return template.id, version.version, True


def main() -> None:
    parser = argparse.ArgumentParser(description="Import the Atbridge offer-letter HTML as a draft template")
    parser.add_argument("source", type=Path, help="Path to Atbridge_Offer_Letter_Template.html")
    args = parser.parse_args()
    template_id, version, created = import_template(args.source)
    action = "created" if created else "already exists; no duplicate created"
    print(f"{action}: template_id={template_id} version={version} name={TEMPLATE_NAME!r}")


if __name__ == "__main__":
    main()
