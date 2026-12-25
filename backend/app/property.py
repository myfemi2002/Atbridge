"""Property catalogue and controlled purchase lifecycle APIs.

Property payments are deliberately separate from the loan repayment engine:
instalment purchases are not loans and only verified payments reduce a purchase
balance. Property-financing links can be added later to an existing loan
application without creating a second lending ledger.
"""

from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import json
import secrets
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .dependencies import current_user, has_permission, require_csrf, require_permissions
from .models import AccountingMapping, Disbursement, Loan, LoanApplication, LoanApplicationStatusHistory, LoanProduct, LoanProductConfiguration, Property, PropertyApplication, PropertyDocument, PropertyFinancingOption, PropertyFundingAllocation, PropertyHandover, PropertyInstalmentSchedule, PropertyMedia, PropertyPayment, PropertyPurchase, User
from .module_management import ensure_module_enabled
from .schemas import PropertyActionIn, PropertyApplicationIn, PropertyDocumentIn, PropertyFinancingApplicationIn, PropertyFinancingOptionIn, PropertyHandoverIn, PropertyIn, PropertyMediaIn, PropertyMediaUpdateIn, PropertyPaymentIn

router = APIRouter(tags=["property"])
settings = get_settings()
ACTIVE_PURCHASE_STATUSES = ("reserved", "payment_in_progress", "fully_paid")


def _ref(prefix: str) -> str:
    return f"ATB-{prefix}-{uuid4().hex[:10].upper()}"


def _money(value: Decimal | None) -> str:
    return f"{Decimal(value or 0).quantize(Decimal('0.01')):.2f}"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _actor(auth: tuple[object, User]) -> User:
    return auth[1]


def _add_months(source: date, months: int) -> date:
    month = source.month - 1 + months
    year, month = source.year + month // 12, month % 12 + 1
    return date(year, month, min(source.day, monthrange(year, month)[1]))


def _admin_property(db: Session, user: User) -> None:
    ensure_module_enabled(db, user, "property-financing", "admin")


def _customer_property(db: Session, user: User) -> None:
    ensure_module_enabled(db, user, "property-financing", "customer")


def _permission(db: Session, user: User, code: str) -> None:
    if not has_permission(db, user, code):
        raise HTTPException(status_code=403, detail="Insufficient permission")


def _audit(db: Session, actor_id: int | None, action: str, entity_type: str, entity_id: str | None, details: str = "") -> None:
    from .models import AuditEvent
    db.add(AuditEvent(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def _verified_total(db: Session, purchase_id: int) -> Decimal:
    return Decimal(str(db.scalar(select(func.coalesce(func.sum(PropertyPayment.amount), 0)).where(PropertyPayment.purchase_id == purchase_id, PropertyPayment.status == "verified")) or 0))


def _pending_total(db: Session, purchase_id: int) -> Decimal:
    return Decimal(str(db.scalar(select(func.coalesce(func.sum(PropertyPayment.amount), 0)).where(PropertyPayment.purchase_id == purchase_id, PropertyPayment.status == "pending")) or 0))


def _financing_total(db: Session, purchase_id: int) -> Decimal:
    return Decimal(str(db.scalar(select(func.coalesce(func.sum(PropertyFundingAllocation.amount), 0)).where(PropertyFundingAllocation.purchase_id == purchase_id, PropertyFundingAllocation.status == "verified")) or 0))


def _active_purchase(db: Session, property_id: int) -> PropertyPurchase | None:
    return db.scalar(select(PropertyPurchase).where(PropertyPurchase.property_id == property_id, PropertyPurchase.status.in_(ACTIVE_PURCHASE_STATUSES)).with_for_update())


def property_payload(db: Session, item: Property, include_media: bool = True) -> dict:
    media = db.scalars(select(PropertyMedia).where(PropertyMedia.property_id == item.id, PropertyMedia.is_enabled.is_(True)).order_by(PropertyMedia.is_cover.desc(), PropertyMedia.sort_order, PropertyMedia.id)).all() if include_media else []
    financing_options = db.scalars(select(PropertyFinancingOption).where(PropertyFinancingOption.property_id == item.id, PropertyFinancingOption.active.is_(True)).order_by(PropertyFinancingOption.id)).all()
    products = {product.id: product for product in db.scalars(select(LoanProduct).where(LoanProduct.id.in_([option.loan_product_id for option in financing_options]))).all()} if financing_options else {}
    return {
        "id": item.id, "reference": item.reference, "title": item.title, "description": item.description,
        "category": item.category, "status": item.status, "location": item.location, "city": item.city, "state": item.state,
        "price": _money(item.price), "deposit_percent": _money(item.deposit_percent), "duration_months": item.duration_months,
        "image_url": item.image_url, "media": [{"id": m.id, "media_type": m.media_type, "category": m.category, "url": m.url, "title": m.title, "caption": m.caption, "alt_text": m.alt_text, "is_cover": m.is_cover, "sort_order": m.sort_order} for m in media],
        "financing_options": [{"id": option.id, "loan_product_id": option.loan_product_id, "product_name": products.get(option.loan_product_id).name if products.get(option.loan_product_id) else "Loan product", "minimum_deposit": _money(option.minimum_deposit), "maximum_financing": _money(option.maximum_financing) if option.maximum_financing is not None else None, "minimum_term_months": option.minimum_term_months, "maximum_term_months": option.maximum_term_months, "required_documents": json.loads(option.required_documents_json or "[]")} for option in financing_options],
        "verified_at": item.verified_at.isoformat() if item.verified_at else None,
        "published_at": item.published_at.isoformat() if item.published_at else None,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _schedule_payload(db: Session, purchase_id: int) -> list[dict]:
    rows = db.scalars(select(PropertyInstalmentSchedule).where(PropertyInstalmentSchedule.purchase_id == purchase_id).order_by(PropertyInstalmentSchedule.installment_number)).all()
    return [{"id": row.id, "installment_number": row.installment_number, "due_date": row.due_date, "amount": _money(row.amount), "status": row.status} for row in rows]


def purchase_payload(db: Session, purchase: PropertyPurchase, include_private_documents: bool = False) -> dict:
    prop = db.get(Property, purchase.property_id)
    verified = _verified_total(db, purchase.id)
    pending = _pending_total(db, purchase.id)
    financing = _financing_total(db, purchase.id)
    docs = db.scalars(select(PropertyDocument).where(PropertyDocument.purchase_id == purchase.id).order_by(PropertyDocument.created_at.desc())).all()
    handover = db.scalar(select(PropertyHandover).where(PropertyHandover.purchase_id == purchase.id))
    return {
        "id": purchase.id, "reference": purchase.reference, "status": purchase.status, "purchase_model": purchase.purchase_model,
        "agreed_price": _money(purchase.agreed_price), "initial_deposit": _money(purchase.initial_deposit),
        "verified_paid": _money(verified), "financing_funded": _money(financing), "awaiting_verification": _money(pending), "outstanding": _money(max(Decimal(0), purchase.agreed_price - verified - financing)),
        "loan_application_id": purchase.loan_application_id, "progress_percent": float(min(Decimal(100), ((verified + financing) / purchase.agreed_price * 100) if purchase.agreed_price else 0)),
        "reservation_expires_at": purchase.reservation_expires_at.isoformat() if purchase.reservation_expires_at else None,
        "documents_issued_at": purchase.documents_issued_at.isoformat() if purchase.documents_issued_at else None,
        "handover_completed_at": purchase.handover_completed_at.isoformat() if purchase.handover_completed_at else None,
        "sale_reference": purchase.sale_reference,
        "property": property_payload(db, prop) if prop else None,
        "payments": [{"id": p.id, "reference": p.reference, "amount": _money(p.amount), "status": p.status, "payment_method": p.payment_method, "transaction_reference": p.transaction_reference, "payment_date": p.payment_date, "receipt_reference": p.receipt_reference, "rejection_reason": p.rejection_reason, "created_at": p.created_at.isoformat()} for p in db.scalars(select(PropertyPayment).where(PropertyPayment.purchase_id == purchase.id).order_by(PropertyPayment.created_at.desc())).all()],
        "schedule": _schedule_payload(db, purchase.id),
        "documents": [{"id": d.id, "name": d.name, "document_type": d.document_type, "status": d.status, "customer_visible": d.customer_visible, "issued_at": d.issued_at.isoformat() if d.issued_at else None} for d in docs if include_private_documents or (d.customer_visible and d.status == "issued")],
        "handover": {"status": handover.status, "checklist": json.loads(handover.checklist_json or "{}"), "notes": handover.notes, "completed_at": handover.completed_at.isoformat() if handover.completed_at else None} if handover else None,
    }


def _create_schedule(db: Session, purchase: PropertyPurchase, duration_months: int) -> None:
    if purchase.purchase_model == "cash":
        return
    months = max(1, duration_months)
    monthly = (purchase.agreed_price / Decimal(months)).quantize(Decimal("0.01"))
    start = date.today()
    for number in range(1, months + 1):
        amount = monthly if number < months else purchase.agreed_price - (monthly * (months - 1))
        db.add(PropertyInstalmentSchedule(purchase_id=purchase.id, installment_number=number, due_date=_add_months(start, number).isoformat(), amount=amount, status="upcoming"))


def _refresh_purchase_status(db: Session, purchase: PropertyPurchase) -> None:
    db.flush()
    verified = _verified_total(db, purchase.id)
    agreed = Decimal(_money(purchase.agreed_price))
    verified = Decimal(_money(verified))
    outstanding = agreed - verified - Decimal(_money(_financing_total(db, purchase.id)))
    purchase.status = "fully_paid" if outstanding <= Decimal("0.00") else ("payment_in_progress" if verified > 0 else "reserved")
    remaining = verified
    for row in db.scalars(select(PropertyInstalmentSchedule).where(PropertyInstalmentSchedule.purchase_id == purchase.id).order_by(PropertyInstalmentSchedule.installment_number)).all():
        if remaining >= row.amount:
            row.status = "paid"
            remaining -= row.amount
        elif remaining > 0:
            row.status = "partially_paid"
            remaining = Decimal(0)
            break
        else:
            row.status = "upcoming"


@router.get("/api/v1/admin/properties/dashboard")
def admin_property_dashboard(db: Session = Depends(get_db), user: User = Depends(require_permissions("loan_products.view"))):
    _admin_property(db, user)
    purchases = db.scalars(select(PropertyPurchase)).all()
    outstanding = sum((max(Decimal(0), purchase.agreed_price - _verified_total(db, purchase.id) - _financing_total(db, purchase.id)) for purchase in purchases if purchase.status in ACTIVE_PURCHASE_STATUSES), Decimal(0))
    return {
        "total_properties": db.scalar(select(func.count(Property.id))) or 0,
        "available": db.scalar(select(func.count(Property.id)).where(Property.status == "published", ~select(PropertyPurchase.id).where(PropertyPurchase.property_id == Property.id, PropertyPurchase.status.in_(ACTIVE_PURCHASE_STATUSES)).exists())) or 0,
        "reserved": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status == "reserved")) or 0,
        "payment_in_progress": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status == "payment_in_progress")) or 0,
        "fully_paid": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status == "fully_paid")) or 0,
        "sold": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status == "completed")) or 0,
        "active_purchases": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status.in_(ACTIVE_PURCHASE_STATUSES))) or 0,
        "financing_applications": db.scalar(select(func.count(PropertyApplication.id)).where(PropertyApplication.purchase_model == "financing")) or 0,
        "financed_purchases": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.loan_application_id.is_not(None))) or 0,
        "total_payments_received": _money(db.scalar(select(func.coalesce(func.sum(PropertyPayment.amount), 0)).where(PropertyPayment.status == "verified"))),
        "outstanding_payments": _money(outstanding),
        "pending_verification": db.scalar(select(func.count(PropertyPayment.id)).where(PropertyPayment.status == "pending")) or 0,
        "pending_handovers": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status == "fully_paid", PropertyPurchase.handover_completed_at.is_(None))) or 0,
        "pending_documents": db.scalar(select(func.count(PropertyPurchase.id)).where(PropertyPurchase.status == "fully_paid", PropertyPurchase.documents_issued_at.is_(None))) or 0,
    }


@router.get("/api/v1/admin/properties/reports")
def admin_property_reports(db: Session = Depends(get_db), user: User = Depends(require_permissions("property.reports.view"))):
    _admin_property(db, user)
    required_mappings = {"property.payment": "Property payment collection", "property.financing_disbursement": "Property financing settlement"}
    active_mappings = {item.event_key for item in db.scalars(select(AccountingMapping).where(AccountingMapping.event_key.in_(required_mappings), AccountingMapping.status == "active")).all()}
    properties = db.scalars(select(Property)).all()
    applications = db.scalars(select(PropertyApplication)).all()
    purchases = db.scalars(select(PropertyPurchase)).all()
    payments = db.scalars(select(PropertyPayment).order_by(PropertyPayment.created_at)).all()
    funding_allocations = db.scalars(select(PropertyFundingAllocation).where(PropertyFundingAllocation.status == "verified")).all()
    monthly: dict[str, Decimal] = {}
    for payment in payments:
        if payment.status != "verified":
            continue
        key = payment.created_at.strftime("%Y-%m")
        monthly[key] = monthly.get(key, Decimal(0)) + payment.amount
    return {
        "inventory": {"total": len(properties), "draft": sum(item.status == "draft" for item in properties), "published": sum(item.status == "published" for item in properties), "sold": sum(item.status == "sold_out" for item in properties)},
        "applications": {"submitted": sum(item.status == "submitted" for item in applications), "approved": sum(item.status == "approved" for item in applications), "rejected": sum(item.status == "rejected" for item in applications), "financing": sum(item.purchase_model == "financing" for item in applications)},
        "purchases": {"active": sum(item.status in ACTIVE_PURCHASE_STATUSES for item in purchases), "fully_paid": sum(item.status == "fully_paid" for item in purchases), "completed": sum(item.status == "completed" for item in purchases), "outstanding": _money(sum((max(Decimal(0), item.agreed_price - _verified_total(db, item.id) - _financing_total(db, item.id)) for item in purchases if item.status in ACTIVE_PURCHASE_STATUSES), Decimal(0)))},
        "payments": {"verified": sum(item.status == "verified" for item in payments), "pending": sum(item.status == "pending" for item in payments), "rejected": sum(item.status == "rejected" for item in payments), "reversed": sum(item.status == "reversed" for item in payments), "verified_total": _money(sum((item.amount for item in payments if item.status == "verified"), Decimal(0))), "financing_funded_total": _money(sum((item.amount for item in funding_allocations), Decimal(0)))},
        "monthly_collections": [{"month": key, "amount": _money(amount)} for key, amount in sorted(monthly.items())[-12:]],
        "operations": {"pending_documents": sum(item.status == "fully_paid" and item.documents_issued_at is None for item in purchases), "pending_handovers": sum(item.status == "fully_paid" and item.handover_completed_at is None for item in purchases), "ready_for_finalisation": sum(item.status == "fully_paid" and item.documents_issued_at is not None and item.handover_completed_at is not None for item in purchases)},
        "accounting": {"ready": len(active_mappings) == len(required_mappings), "missing_mappings": [required_mappings[key] for key in required_mappings if key not in active_mappings], "note": "Property collections remain separate from the general ledger until Finance approves and activates these mappings."},
    }


@router.get("/api/v1/admin/properties")
def admin_properties(db: Session = Depends(get_db), user: User = Depends(require_permissions("loan_products.view"))):
    _admin_property(db, user)
    return [property_payload(db, item, include_media=False) for item in db.scalars(select(Property).order_by(Property.created_at.desc())).all()]


@router.post("/api/v1/admin/properties", status_code=201)
def create_property(payload: PropertyIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "loan_products.create")
    item = Property(reference=_ref("PROP"), created_by_id=user.id, **payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return property_payload(db, item)


@router.patch("/api/v1/admin/properties/{property_id}")
def update_property(property_id: int, payload: PropertyIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "loan_products.edit")
    item = db.get(Property, property_id)
    if not item:
        raise HTTPException(404, "Property not found")
    if item.status == "sold_out" or db.scalar(select(PropertyPurchase.id).where(PropertyPurchase.property_id == item.id)):
        raise HTTPException(409, "A property with purchase history cannot be edited")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    _audit(db, user.id, "property.updated", "property", str(item.id))
    db.commit(); db.refresh(item)
    return property_payload(db, item)


def _media_payload(media: PropertyMedia) -> dict:
    return {"id": media.id, "property_id": media.property_id, "media_type": media.media_type, "category": media.category, "url": media.url, "title": media.title, "caption": media.caption, "alt_text": media.alt_text, "is_cover": media.is_cover, "sort_order": media.sort_order, "is_enabled": media.is_enabled}


def _financing_option_payload(db: Session, option: PropertyFinancingOption) -> dict:
    product = db.get(LoanProduct, option.loan_product_id)
    return {"id": option.id, "property_id": option.property_id, "loan_product_id": option.loan_product_id, "product_name": product.name if product else "Loan product", "minimum_deposit": _money(option.minimum_deposit), "maximum_financing": _money(option.maximum_financing) if option.maximum_financing is not None else None, "minimum_term_months": option.minimum_term_months, "maximum_term_months": option.maximum_term_months, "required_documents": json.loads(option.required_documents_json or "[]"), "active": option.active}


@router.get("/api/v1/admin/properties/{property_id}/financing-options")
def admin_property_financing_options(property_id: int, db: Session = Depends(get_db), user: User = Depends(require_permissions("property.financing.manage"))):
    _admin_property(db, user)
    if not db.get(Property, property_id): raise HTTPException(404, "Property not found")
    return [_financing_option_payload(db, item) for item in db.scalars(select(PropertyFinancingOption).where(PropertyFinancingOption.property_id == property_id).order_by(PropertyFinancingOption.id)).all()]


@router.post("/api/v1/admin/properties/{property_id}/financing-options", status_code=201)
def configure_property_financing(property_id: int, payload: PropertyFinancingOptionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.financing.manage")
    item = db.get(Property, property_id); product = db.get(LoanProduct, payload.loan_product_id)
    if not item or not product: raise HTTPException(404, "Property or loan product not found")
    if payload.maximum_financing is not None and payload.maximum_financing > item.price: raise HTTPException(422, "Maximum financing cannot exceed the property price")
    if payload.minimum_term_months and payload.maximum_term_months and payload.minimum_term_months > payload.maximum_term_months: raise HTTPException(422, "Term range is invalid")
    option = db.scalar(select(PropertyFinancingOption).where(PropertyFinancingOption.property_id == property_id, PropertyFinancingOption.loan_product_id == payload.loan_product_id))
    if not option:
        option = PropertyFinancingOption(property_id=property_id, loan_product_id=payload.loan_product_id, created_by_id=user.id)
        db.add(option)
    option.minimum_deposit = payload.minimum_deposit; option.maximum_financing = payload.maximum_financing; option.minimum_term_months = payload.minimum_term_months; option.maximum_term_months = payload.maximum_term_months; option.required_documents_json = json.dumps(payload.required_documents); option.active = payload.active
    _audit(db, user.id, "property.financing_option_configured", "property_financing_option", str(option.id), f"property={property_id}; product={product.id}"); db.commit(); db.refresh(option)
    return _financing_option_payload(db, option)


@router.delete("/api/v1/admin/property-financing-options/{option_id}", status_code=204)
def disable_property_financing(option_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.financing.manage")
    option = db.get(PropertyFinancingOption, option_id)
    if not option: raise HTTPException(404, "Financing option not found")
    option.active = False; _audit(db, user.id, "property.financing_option_disabled", "property_financing_option", str(option.id)); db.commit()
    return Response(status_code=204)


@router.post("/api/v1/admin/properties/{property_id}/media", status_code=201)
def add_property_media(property_id: int, payload: PropertyMediaIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.media.manage")
    if not db.get(Property, property_id): raise HTTPException(404, "Property not found")
    if payload.is_cover: db.query(PropertyMedia).filter(PropertyMedia.property_id == property_id).update({PropertyMedia.is_cover: False})
    media = PropertyMedia(property_id=property_id, created_by_id=user.id, **payload.model_dump())
    db.add(media); _audit(db, user.id, "property.media_added", "property_media", str(property_id), payload.category); db.commit(); db.refresh(media)
    return _media_payload(media)


@router.get("/api/v1/admin/properties/{property_id}/media")
def list_property_media(property_id: int, db: Session = Depends(get_db), user: User = Depends(require_permissions("property.media.manage"))):
    _admin_property(db, user)
    if not db.get(Property, property_id): raise HTTPException(404, "Property not found")
    return [_media_payload(item) for item in db.scalars(select(PropertyMedia).where(PropertyMedia.property_id == property_id).order_by(PropertyMedia.sort_order, PropertyMedia.id)).all()]


@router.patch("/api/v1/admin/property-media/{media_id}")
def update_property_media(media_id: int, payload: PropertyMediaUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.media.manage")
    media = db.get(PropertyMedia, media_id)
    if not media: raise HTTPException(404, "Media not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("is_cover"):
        db.query(PropertyMedia).filter(PropertyMedia.property_id == media.property_id, PropertyMedia.id != media.id).update({PropertyMedia.is_cover: False})
    for key, value in changes.items(): setattr(media, key, value)
    _audit(db, user.id, "property.media_updated", "property_media", str(media.id), json.dumps(changes, default=str)); db.commit(); db.refresh(media)
    return _media_payload(media)


@router.delete("/api/v1/admin/property-media/{media_id}", status_code=204)
def delete_property_media(media_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.media.manage")
    media = db.get(PropertyMedia, media_id)
    if not media: raise HTTPException(404, "Media not found")
    _audit(db, user.id, "property.media_removed", "property_media", str(media.id), media.url)
    db.delete(media); db.commit()
    return Response(status_code=204)


@router.post("/api/v1/admin/properties/{property_id}/media/upload", status_code=201)
def upload_property_media(property_id: int, category: str = Form("other"), media_type: str = Form("image"), title: str = Form(""), caption: str = Form(""), alt_text: str = Form(""), is_cover: bool = Form(False), sort_order: int = Form(0), file: UploadFile = File(...), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.media.manage")
    if not db.get(Property, property_id): raise HTTPException(404, "Property not found")
    if media_type not in {"image", "video", "panorama", "rotation", "floor_plan"}: raise HTTPException(422, "Unsupported property media category")
    content = file.file.read(settings.max_document_size_bytes + 1)
    if len(content) > settings.max_document_size_bytes: raise HTTPException(413, "Media exceeds the configured size limit")
    signature = content[:16]
    is_jpeg = signature.startswith(b"\xff\xd8\xff")
    is_png = signature.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = signature.startswith(b"RIFF") and content[8:12] == b"WEBP"
    is_mp4 = len(content) > 12 and content[4:8] == b"ftyp"
    is_pdf = signature.startswith(b"%PDF-")
    valid = (media_type in {"image", "panorama", "rotation"} and (is_jpeg or is_png or is_webp)) or (media_type == "video" and is_mp4) or (media_type == "floor_plan" and (is_pdf or is_jpeg or is_png or is_webp))
    if not valid: raise HTTPException(415, "The uploaded file content does not match the selected property media type")
    safe = (file.filename or "property-media").replace("/", "_").replace("\\", "_")
    storage_dir = settings.document_storage_path
    from pathlib import Path
    root = Path(storage_dir).resolve(); media_dir = root / "property-media"; media_dir.mkdir(parents=True, exist_ok=True)
    storage_name = f"property-media/{secrets.token_urlsafe(20)}-{safe}"
    (root / storage_name).write_bytes(content)
    if is_cover: db.query(PropertyMedia).filter(PropertyMedia.property_id == property_id).update({PropertyMedia.is_cover: False})
    media = PropertyMedia(property_id=property_id, created_by_id=user.id, media_type=media_type, category=category, url=f"/api/v1/property-media/{storage_name}", title=title.strip() or safe, caption=caption.strip(), alt_text=alt_text.strip() or title.strip() or safe, is_cover=is_cover, sort_order=max(0, sort_order))
    db.add(media); _audit(db, user.id, "property.media_uploaded", "property_media", str(property_id), f"category={category}; media_type={media_type}"); db.commit(); db.refresh(media)
    return _media_payload(media)


@router.get("/api/v1/property-media/{storage_path:path}")
def property_media_file(storage_path: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    from pathlib import Path
    requested = (Path(settings.document_storage_path).resolve() / storage_path).resolve()
    root = Path(settings.document_storage_path).resolve()
    if root not in requested.parents or not requested.is_file(): raise HTTPException(404, "Media not found")
    media = db.scalar(select(PropertyMedia).where(PropertyMedia.url == f"/api/v1/property-media/{storage_path}", PropertyMedia.is_enabled.is_(True)))
    property_item = db.get(Property, media.property_id) if media else None
    if not media or not property_item:
        raise HTTPException(404, "Media not found")
    # Draft and verified-only media are internal working material. A staff
    # account must hold the explicit media permission to retrieve it; customers
    # and otherwise authenticated staff see the same 404 as a missing object.
    if property_item.status != "published" and not has_permission(db, user, "property.media.manage"):
        raise HTTPException(404, "Media not found")
    import mimetypes
    return FileResponse(requested, media_type=mimetypes.guess_type(requested.name)[0] or "application/octet-stream")


@router.patch("/api/v1/admin/properties/{property_id}/verify")
def verify_property(property_id: int, payload: PropertyActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "loan_products.edit"); item = db.get(Property, property_id)
    if not item: raise HTTPException(404, "Property not found")
    item.status = "verified"; item.verified_by_id = user.id; item.verified_at = _now(); db.commit()
    return property_payload(db, item)


@router.patch("/api/v1/admin/properties/{property_id}/publish")
def publish_property(property_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "loan_products.publish"); item = db.get(Property, property_id)
    if not item or item.status not in {"verified", "published"}: raise HTTPException(409, "Property must be verified before publication")
    item.status = "published"; item.published_at = _now(); db.commit(); return property_payload(db, item)


@router.get("/api/v1/customer/properties")
def customer_properties(db: Session = Depends(get_db), user: User = Depends(current_user)):
    _customer_property(db, user)
    rows = db.scalars(select(Property).where(Property.status == "published", ~select(PropertyPurchase.id).where(PropertyPurchase.property_id == Property.id, PropertyPurchase.status.in_(ACTIVE_PURCHASE_STATUSES)).exists()).order_by(Property.created_at.desc())).all()
    return [property_payload(db, item, include_media=False) for item in rows]


@router.get("/api/v1/customer/properties/{property_id}")
def customer_property(property_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _customer_property(db, user); item = db.get(Property, property_id)
    if not item or item.status != "published" or _active_purchase(db, property_id): raise HTTPException(404, "Property not found")
    return property_payload(db, item)


@router.post("/api/v1/customer/properties/{property_id}/financing-application", status_code=201)
def apply_for_property_financing(property_id: int, payload: PropertyFinancingApplicationIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _customer_property(db, user); ensure_module_enabled(db, user, "loan-applications", "customer")
    item = db.get(Property, property_id)
    option = db.scalar(select(PropertyFinancingOption).where(PropertyFinancingOption.property_id == property_id, PropertyFinancingOption.loan_product_id == payload.loan_product_id, PropertyFinancingOption.active.is_(True)))
    product = db.get(LoanProduct, payload.loan_product_id)
    if not item or item.status != "published" or _active_purchase(db, property_id) or not option or not product: raise HTTPException(404, "Property financing option is unavailable")
    existing = db.scalar(select(PropertyApplication).where(PropertyApplication.property_id == property_id, PropertyApplication.customer_id == user.id, PropertyApplication.status.in_(["submitted", "approved"])))
    if existing: raise HTTPException(409, "You already have an active application for this property")
    minimum_deposit = max(item.price * item.deposit_percent / Decimal(100), option.minimum_deposit)
    if payload.initial_deposit < minimum_deposit: raise HTTPException(422, f"Initial deposit must be at least {_money(minimum_deposit)}")
    requested = item.price - payload.initial_deposit
    if requested <= 0: raise HTTPException(422, "Property financing requires a positive financed amount")
    if option.maximum_financing is not None and requested > option.maximum_financing: raise HTTPException(422, "Requested financing exceeds this property's configured maximum")
    if requested < product.min_amount or requested > product.max_amount: raise HTTPException(422, "Requested financing is outside the selected loan product limits")
    configuration = db.scalar(select(LoanProductConfiguration).where(LoanProductConfiguration.product_id == product.id))
    min_term = option.minimum_term_months or (configuration.min_term_months if configuration else product.term_months)
    max_term = option.maximum_term_months or (configuration.max_term_months if configuration else product.term_months)
    if payload.term_months < min_term or payload.term_months > max_term: raise HTTPException(422, "Requested duration is outside the configured financing terms")
    reference = f"ATB-LA-{_now().year}-{secrets.token_hex(4).upper()}"
    loan_application = LoanApplication(reference=reference, applicant_id=user.id, product_id=product.id, purpose=f"Property financing - {item.reference}", amount=requested, term_months=payload.term_months, default_interest_rate=product.annual_rate)
    db.add(loan_application); db.flush()
    from .credit_assessment import run_credit_assessment
    run_credit_assessment(db, user, application=loan_application, product=product, triggered_by="property_financing_submitted")
    db.add(LoanApplicationStatusHistory(application_id=loan_application.id, from_status=None, to_status="submitted", changed_by_id=user.id, reason="Customer submitted property financing application"))
    application = PropertyApplication(reference=_ref("PAP"), property_id=property_id, customer_id=user.id, loan_product_id=product.id, loan_application_id=loan_application.id, purchase_model="financing", proposed_price=item.price, initial_deposit=payload.initial_deposit, notes=payload.notes)
    db.add(application); _audit(db, user.id, "property.financing_application_submitted", "property_application", str(application.id), f"loan_application={loan_application.id}"); db.commit(); db.refresh(application)
    return {"id": application.id, "reference": application.reference, "status": application.status, "loan_application_id": loan_application.id, "loan_application_reference": loan_application.reference, "requested_financing": _money(requested)}


@router.post("/api/v1/customer/properties/{property_id}/applications", status_code=201)
def apply_for_property(property_id: int, payload: PropertyApplicationIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _customer_property(db, user); item = db.get(Property, property_id)
    if not item or item.status != "published" or _active_purchase(db, property_id): raise HTTPException(404, "Property is not available")
    existing = db.scalar(select(PropertyApplication).where(PropertyApplication.property_id == property_id, PropertyApplication.customer_id == user.id, PropertyApplication.status.in_(["submitted", "approved"])))
    if existing: raise HTTPException(409, "You already have an active application for this property")
    minimum = item.price * item.deposit_percent / Decimal(100)
    if payload.purchase_model == "cash": minimum = item.price
    if payload.initial_deposit < minimum: raise HTTPException(422, f"Initial deposit must be at least {_money(minimum)}")
    application = PropertyApplication(reference=_ref("PAP"), property_id=property_id, customer_id=user.id, proposed_price=item.price, **payload.model_dump())
    db.add(application); db.commit(); db.refresh(application)
    return {"id": application.id, "reference": application.reference, "status": application.status}


@router.get("/api/v1/customer/property-purchases")
def customer_purchases(db: Session = Depends(get_db), user: User = Depends(current_user)):
    _customer_property(db, user); return [purchase_payload(db, item) for item in db.scalars(select(PropertyPurchase).where(PropertyPurchase.customer_id == user.id).order_by(PropertyPurchase.created_at.desc())).all()]


@router.get("/api/v1/customer/property-purchases/{purchase_id}")
def customer_purchase(purchase_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _customer_property(db, user); item = db.get(PropertyPurchase, purchase_id)
    if not item or item.customer_id != user.id: raise HTTPException(404, "Purchase not found")
    return purchase_payload(db, item)


@router.post("/api/v1/customer/property-purchases/{purchase_id}/payments", status_code=201)
def customer_payment(purchase_id: int, payload: PropertyPaymentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _customer_property(db, user); purchase = db.scalar(select(PropertyPurchase).where(PropertyPurchase.id == purchase_id).with_for_update())
    if not purchase or purchase.customer_id != user.id: raise HTTPException(404, "Purchase not found")
    return _submit_payment(db, purchase, payload, user)


def _submit_payment(db: Session, purchase: PropertyPurchase, payload: PropertyPaymentIn, actor: User) -> dict:
    if payload.idempotency_key and db.scalar(select(PropertyPayment).where(PropertyPayment.idempotency_key == payload.idempotency_key)): raise HTTPException(409, "This payment submission already exists")
    if payload.transaction_reference and db.scalar(select(PropertyPayment).where(PropertyPayment.transaction_reference == payload.transaction_reference)): raise HTTPException(409, "Transaction reference has already been submitted")
    available = purchase.agreed_price - _verified_total(db, purchase.id) - _pending_total(db, purchase.id) - _financing_total(db, purchase.id)
    if payload.amount > available: raise HTTPException(422, f"Payment exceeds the remaining balance of {_money(available)}")
    payment = PropertyPayment(reference=_ref("PPM"), purchase_id=purchase.id, recorded_by_id=actor.id, **payload.model_dump())
    db.add(payment)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "This payment submission conflicts with an existing transaction") from exc
    db.refresh(payment)
    return {"id": payment.id, "reference": payment.reference, "status": payment.status}


@router.get("/api/v1/admin/property-applications")
def admin_property_applications(db: Session = Depends(get_db), user: User = Depends(require_permissions("applications.view"))):
    _admin_property(db, user); rows = db.scalars(select(PropertyApplication).order_by(PropertyApplication.created_at.desc())).all()
    return [{"id": row.id, "reference": row.reference, "property_id": row.property_id, "customer_id": row.customer_id, "loan_product_id": row.loan_product_id, "loan_application_id": row.loan_application_id, "purchase_model": row.purchase_model, "proposed_price": _money(row.proposed_price), "initial_deposit": _money(row.initial_deposit), "status": row.status, "notes": row.notes, "created_at": row.created_at.isoformat()} for row in rows]


@router.patch("/api/v1/admin/property-applications/{application_id}/approve")
def approve_property_application(application_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.applications.review"); application = db.get(PropertyApplication, application_id)
    if not application or application.status != "submitted": raise HTTPException(409, "Application is not awaiting review")
    prop = db.scalar(select(Property).where(Property.id == application.property_id).with_for_update())
    if not prop or prop.status != "published" or _active_purchase(db, prop.id): raise HTTPException(409, "Property is no longer available")
    application.status = "approved"; application.reviewed_by_id = user.id; application.reviewed_at = _now()
    purchase = PropertyPurchase(reference=_ref("PUR"), property_id=prop.id, application_id=application.id, customer_id=application.customer_id, purchase_model=application.purchase_model, agreed_price=application.proposed_price, initial_deposit=application.initial_deposit, loan_application_id=application.loan_application_id, status="reserved", reservation_expires_at=_now() + timedelta(days=30))
    db.add(purchase); db.flush(); _create_schedule(db, purchase, prop.duration_months)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Property is already reserved by another approved application") from exc
    db.refresh(purchase)
    return purchase_payload(db, purchase)


@router.patch("/api/v1/admin/property-applications/{application_id}/reject")
def reject_property_application(application_id: int, payload: PropertyActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.applications.review"); application = db.get(PropertyApplication, application_id)
    if not application or application.status != "submitted": raise HTTPException(409, "Application is not awaiting review")
    application.status = "rejected"; application.reviewed_by_id = user.id; application.reviewed_at = _now(); application.notes = payload.reason or application.notes; db.commit()
    return {"id": application.id, "status": application.status}


@router.get("/api/v1/admin/property-purchases")
def admin_purchases(db: Session = Depends(get_db), user: User = Depends(require_permissions("loan_products.view"))):
    _admin_property(db, user); return [purchase_payload(db, item, include_private_documents=True) for item in db.scalars(select(PropertyPurchase).order_by(PropertyPurchase.created_at.desc())).all()]


@router.post("/api/v1/admin/property-purchases/{purchase_id}/payments", status_code=201)
def admin_record_payment(purchase_id: int, payload: PropertyPaymentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.payments.record"); purchase = db.scalar(select(PropertyPurchase).where(PropertyPurchase.id == purchase_id).with_for_update())
    if not purchase: raise HTTPException(404, "Purchase not found")
    return _submit_payment(db, purchase, payload, user)


@router.get("/api/v1/admin/property-payments")
def admin_property_payments(db: Session = Depends(get_db), user: User = Depends(require_permissions("loan_products.view"))):
    _admin_property(db, user); return [{"id": p.id, "reference": p.reference, "purchase_id": p.purchase_id, "amount": _money(p.amount), "status": p.status, "payment_method": p.payment_method, "transaction_reference": p.transaction_reference, "payment_date": p.payment_date, "created_at": p.created_at.isoformat()} for p in db.scalars(select(PropertyPayment).order_by(PropertyPayment.created_at.desc())).all()]


@router.patch("/api/v1/admin/property-payments/{payment_id}/verify")
def verify_property_payment(payment_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.payments.verify"); payment = db.scalar(select(PropertyPayment).where(PropertyPayment.id == payment_id).with_for_update())
    if not payment or payment.status != "pending": raise HTTPException(409, "Payment is not pending verification")
    payment.status = "verified"; payment.verified_by_id = user.id; payment.verified_at = _now(); payment.receipt_reference = payment.receipt_reference or _ref("RCT")
    purchase = db.get(PropertyPurchase, payment.purchase_id); _refresh_purchase_status(db, purchase); db.commit()
    return purchase_payload(db, purchase)


@router.patch("/api/v1/admin/property-payments/{payment_id}/reject")
def reject_property_payment(payment_id: int, payload: PropertyActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.payments.verify"); payment = db.scalar(select(PropertyPayment).where(PropertyPayment.id == payment_id).with_for_update())
    if not payment or payment.status != "pending": raise HTTPException(409, "Payment is not pending rejection")
    payment.status = "rejected"; payment.rejection_reason = payload.reason or "Payment evidence was not accepted"; db.commit(); return {"id": payment.id, "status": payment.status}


@router.patch("/api/v1/admin/property-payments/{payment_id}/reverse")
def reverse_property_payment(payment_id: int, payload: PropertyActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.payments.verify"); payment = db.scalar(select(PropertyPayment).where(PropertyPayment.id == payment_id).with_for_update())
    if not payment or payment.status != "verified": raise HTTPException(409, "Only verified payments can be reversed")
    payment.status = "reversed"; payment.reversed_at = _now(); payment.reversal_reason = payload.reason or "Payment reversed"; purchase = db.get(PropertyPurchase, payment.purchase_id); _refresh_purchase_status(db, purchase); db.commit(); return purchase_payload(db, purchase)


@router.post("/api/v1/admin/property-purchases/{purchase_id}/documents", status_code=201)
def create_property_document(purchase_id: int, payload: PropertyDocumentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.documents.manage"); purchase = db.get(PropertyPurchase, purchase_id)
    if not purchase: raise HTTPException(404, "Purchase not found")
    document = PropertyDocument(purchase_id=purchase_id, **payload.model_dump()); db.add(document); db.commit(); db.refresh(document); return {"id": document.id, "status": document.status, "name": document.name, "document_type": document.document_type, "customer_visible": document.customer_visible}


@router.patch("/api/v1/admin/property-documents/{document_id}/issue")
def issue_property_document(document_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.documents.manage"); document = db.get(PropertyDocument, document_id)
    if not document: raise HTTPException(404, "Document not found")
    document.status = "issued"; document.approved_by_id = user.id; document.approved_at = _now(); document.issued_at = _now(); document.customer_visible = True
    purchase = db.get(PropertyPurchase, document.purchase_id)
    db.flush()
    if not db.scalar(select(PropertyDocument.id).where(PropertyDocument.purchase_id == purchase.id, PropertyDocument.status != "issued")): purchase.documents_issued_at = _now()
    db.commit(); return {"id": document.id, "status": document.status, "issued_at": document.issued_at.isoformat()}


@router.post("/api/v1/admin/property-purchases/{purchase_id}/handover/complete")
def complete_property_handover(purchase_id: int, payload: PropertyHandoverIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user); _permission(db, user, "property.handover.complete"); purchase = db.scalar(select(PropertyPurchase).where(PropertyPurchase.id == purchase_id).with_for_update())
    if not purchase: raise HTTPException(404, "Purchase not found")
    if purchase.status != "fully_paid": raise HTTPException(409, "Purchase must be fully paid before handover")
    handover = db.scalar(select(PropertyHandover).where(PropertyHandover.purchase_id == purchase_id)) or PropertyHandover(purchase_id=purchase_id)
    handover.status = "completed"; handover.checklist_json = json.dumps(payload.checklist); handover.notes = payload.notes; handover.completed_by_id = user.id; handover.completed_at = _now(); db.add(handover); purchase.handover_completed_at = handover.completed_at; db.commit(); return purchase_payload(db, purchase)


@router.post("/api/v1/admin/property-purchases/{purchase_id}/finalise")
def finalise_property_sale(purchase_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    user = _actor(auth); _admin_property(db, user)
    _permission(db, user, "property.sale.finalise")
    purchase = db.scalar(select(PropertyPurchase).where(PropertyPurchase.id == purchase_id).with_for_update()); prop = db.scalar(select(Property).where(Property.id == purchase.property_id).with_for_update()) if purchase else None
    if not purchase or not prop: raise HTTPException(404, "Purchase not found")
    if purchase.status != "fully_paid" or not purchase.documents_issued_at or not purchase.handover_completed_at: raise HTTPException(409, "Payment, documents and handover must be complete before sale finalisation")
    purchase.status = "completed"; purchase.finalised_by_id = user.id; purchase.finalised_at = _now(); purchase.sale_reference = purchase.sale_reference or _ref("SALE"); prop.status = "sold_out"; db.commit(); return purchase_payload(db, purchase)


def _pdf(title: str, lines: list[str]) -> bytes:
    import pymupdf as fitz
    document = fitz.open(); page = document.new_page(width=595, height=842); page.insert_text((48, 55), "ATBRIDGE", fontsize=18, fontname="hebo", color=(0.02, 0.33, 0.25)); page.insert_text((48, 80), title, fontsize=13, fontname="hebo"); page.insert_textbox((48, 110, 545, 780), "\n".join(lines), fontsize=10, fontname="helv", lineheight=1.35); return document.tobytes()


@router.get("/api/v1/customer/property-payments/{payment_id}/receipt")
def customer_property_receipt(payment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    payment = db.get(PropertyPayment, payment_id); purchase = db.get(PropertyPurchase, payment.purchase_id) if payment else None
    if not payment or not purchase or purchase.customer_id != user.id or payment.status != "verified": raise HTTPException(404, "Verified receipt not found")
    return Response(content=_pdf("PROPERTY PAYMENT RECEIPT", [f"Receipt: {payment.receipt_reference or payment.reference}", f"Purchase: {purchase.reference}", f"Amount: NGN {_money(payment.amount)}", f"Payment date: {payment.payment_date or payment.created_at.date()}", "Status: Verified"]), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{payment.receipt_reference or payment.reference}.pdf"'})


@router.get("/api/v1/customer/property-purchases/{purchase_id}/statement")
def customer_property_statement(purchase_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    purchase = db.get(PropertyPurchase, purchase_id)
    if not purchase or purchase.customer_id != user.id: raise HTTPException(404, "Purchase not found")
    verified_payments = _verified_total(db, purchase.id)
    financing_funded = _financing_total(db, purchase.id)
    outstanding = max(Decimal(0), purchase.agreed_price - verified_payments - financing_funded)
    return Response(content=_pdf("PROPERTY PURCHASE STATEMENT", [f"Purchase: {purchase.reference}", f"Agreed price: NGN {_money(purchase.agreed_price)}", f"Verified customer payments: NGN {_money(verified_payments)}", f"Verified financing funding: NGN {_money(financing_funded)}", f"Outstanding property funding: NGN {_money(outstanding)}"]), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{purchase.reference}-statement.pdf"'})
