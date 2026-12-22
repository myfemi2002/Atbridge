"""Offer-letter template utilities and the imported Service Connect master draft."""

from __future__ import annotations

from html import escape
from html.parser import HTMLParser
import hashlib
import re
from textwrap import dedent


ALLOWED_VARIABLES = (
    "company_name", "company_address", "offer_date", "customer_full_name", "home_address",
    "shop_address", "phone_number", "loan_amount", "loan_purpose", "loan_tenor", "interest_rate",
    "interest_calculation_method", "interest_rate_period", "management_fee", "late_repayment_penalty",
    "repayment_source", "repayment_frequency", "collateral_details", "signatory_name",
    "signatory_designation", "offer_validity", "customer_signature", "acceptance_date", "witness_name",
    "witness_signature", "witness_date", "witness_address",
    "customer_reference", "customer_address", "loan_reference", "loan_product_name", "original_loan_amount", "disbursement_date", "maturity_date", "settlement_date", "settlement_reference", "total_principal_repaid", "total_interest_paid", "total_amount_repaid", "outstanding_balance", "settlement_type", "authorised_signatory", "document_reference",
)


class _SafeHTMLParser(HTMLParser):
    allowed_tags = {
        "p", "br", "div", "span", "strong", "b", "em", "i", "u", "s", "h1", "h2", "h3",
        "h4", "ol", "ul", "li", "table", "thead", "tbody", "tr", "th", "td", "pre", "hr",
    }
    allowed_attributes = {"data-page-break", "colspan", "rowspan", "style"}
    allowed_styles = {"text-align", "font-weight", "font-style", "text-decoration", "font-size", "line-height"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.output: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "iframe", "object", "embed", "form", "svg", "img", "a"}:
            self.skip_depth += 1
            return
        if self.skip_depth or tag not in self.allowed_tags:
            return
        safe_attrs: list[str] = []
        for key, value in attrs:
            key = key.lower()
            if key not in self.allowed_attributes or value is None:
                continue
            if key == "style":
                declarations = []
                for declaration in value.split(";"):
                    if ":" not in declaration:
                        continue
                    name, css_value = declaration.split(":", 1)
                    name = name.strip().lower()
                    css_value = css_value.strip()
                    if name in self.allowed_styles and not re.search(r"url\s*\(|expression\s*\(|javascript:", css_value, re.I):
                        declarations.append(f"{name}: {escape(css_value, quote=True)}")
                if declarations:
                    safe_attrs.append('style="' + '; '.join(declarations) + '"')
            else:
                safe_attrs.append(f'{key}="{escape(value, quote=True)}"')
        self.output.append(f"<{tag}{(' ' + ' '.join(safe_attrs)) if safe_attrs else ''}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if self.output and tag.lower() in self.allowed_tags:
            self.output.append(f"</{tag.lower()}>")

    def handle_endtag(self, tag: str) -> None:
        if self.skip_depth:
            if tag.lower() in {"script", "style", "iframe", "object", "embed", "form", "svg", "img", "a"}:
                self.skip_depth -= 1
            return
        if tag.lower() in self.allowed_tags:
            self.output.append(f"</{tag.lower()}>")

    def handle_data(self, data: str) -> None:
        if not self.skip_depth:
            self.output.append(escape(data))


def sanitize_html(content_html: str) -> str:
    parser = _SafeHTMLParser()
    parser.feed(content_html)
    parser.close()
    return "".join(parser.output).strip()


def html_to_text(content_html: str) -> str:
    safe = sanitize_html(content_html)
    parser = HTMLParser(convert_charrefs=True)
    chunks: list[str] = []

    class TextParser(HTMLParser):
        def handle_data(self, data: str) -> None:
            chunks.append(data)

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag in {"p", "div", "h1", "h2", "h3", "h4", "li", "tr", "br", "hr"}:
                chunks.append("\n")

        def handle_endtag(self, tag: str) -> None:
            if tag in {"p", "div", "h1", "h2", "h3", "h4", "li", "tr", "br", "hr"}:
                chunks.append("\n")

    parser = TextParser()
    parser.feed(safe)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(" ".join(line.split()) for line in "".join(chunks).splitlines())).strip()


def content_hash(content_html: str) -> str:
    return hashlib.sha256(sanitize_html(content_html).encode("utf-8")).hexdigest()


# This is the blank four-page Service Connect master supplied for import.  It is
# deliberately kept as source text so admins can edit it before publication.
SERVICE_CONNECT_MASTER_TEXT = dedent("""
August,… 2021

Name:……….………………………………………….
Home Address: …….. ……………………………….
Shop Address: Shop ………………………………..
Phone No: …………………………………………….

LETTER OF OFFER

Further to your application for a credit facility and our subsequent discussions, we are pleased to inform you that Service Connect Limited (“the Lender”), a duly registered Money Lending Company, has approved a Time loan (“facility”) under the following terms and conditions:

Borrower: ……………………………………………….
Amount: ₦……………………………………………..
Purpose: To augment working capital required to stock up products for trading.
Tenor: 34 days
Interest Rate: The interest rate for the facility shall be 10% flat per month
Management fee: Maximum 1% flat payable upfront
Penal Rate for Late 20% flat per month on unpaid instalment in addition to the current
Repayment: interest rate applied on the outstanding debt.
Repayment Source:
i) Cash flow from normal business transaction
ii) Inflows from other sources acceptable.
Principal & Interest: Daily repayment in line with the contribution card attached hereto.

Collateral Security / Support:
The facility shall be secured with the following:
1. Original Shop receipt of the borrower.
2. Stock in trade in the borrower’s shop.

Availability / Utilization: This facility shall be available for utilization only upon satisfactory compliance with the conditions precedent to draw down

Conditions Precedents to Disbursement:
1. Loan application form
2. Execution of this offer letter.
3. Submission of Original Shop receipt

Commencement Date: This facility shall commence upon draw down or on the date of disbursement notwithstanding the date on the offer letter or date of execution.

Other Conditions: The Lender reserves the right to withhold further disbursement, recall or cancel the facility for reasons of default or non-compliance with the Covenants hereunder and the occurrence of any or all of the following events:
1. If the Borrower fails to utilize the facility for the purpose for which it was granted.
2. If the Borrower shall commit any breach or fail to observe or perform the other obligations on its part as contained in this offer letter or fails to keep to the agreed repayment terms.
3. The Lender may upon three (3) days notice to the Borrower, vary some or all the terms and conditions of the offer to reflect the prevailing conditions in monetary authorities’ regulations
4. If any daily collection on the facility is not paid on the date thereof, same shall immediately be added to the principal sum outstanding and shall accordingly attract interest at the rate herein stated.
5. Availability of funds is subject to the lender’s ability to accommodate this facility within its lending limit.
6. The renewal of the facility shall be subject to the lender’s being satisfied that the facility was properly utilized and liquidated.

Events of Default:
Notwithstanding anything herein before contained, the facility or balance thereof and other monies herein covenanted to be paid whether by way of interest or otherwise shall become immediately due and payable on the demand being made in respect of such on the occurrence of any of the following events:
1. If the Borrower shall fail to pay any sum outstanding as and when due
2. If the Borrower commits any breach or fail to observe or perform the other obligations on its part contained in this offer letter.
3. If any representation or warranty given or made by the Borrower in this Agreement or in any notice or certificate or statement, delivered or made pursuant herein is inaccurate in any respect when made or delivered.
4. If there should in the opinion of the Lender be a material adverse change in the financial condition of the Borrower;
5. If any government consent required by law for the validity, enforceability or legality of this offer letter or the performance of the terms thereof ceases to be or is not for any reason in full force and effect. In any such event and at any time thereafter if any such event shall be continuing, the Lender shall by written notice to the Borrower, declare that, that portion of the facility outstanding has become immediately payable whereupon the same shall become so payable together with interest accrued thereon.

RIGHT OF SET-OFF:
The Borrower covenants that in addition to any general lien or similar right to which Service Connect Limited as a lender may be entitled by law, Service Connect may at anytime and without notice to the borrower combine or consolidate all or any of the borrower’s accounts with any liabilities and set off or transfer any sum or sums standing to the credit of anyone or more of such accounts in or towards satisfaction of the Borrower’s liabilities to Service Connect Limited or any other respect whether such liabilities be actual or contingent, primary or collateral and several or joint.

COVENANTS: The Borrower hereby covenants with the Lender as follows:
1. That the facility account / current account would be sufficiently funded up-front to absorb interest, commission and other charges.
2. That the Borrower hereby irrevocably and unconditionally undertakes to provide the lender with the Bank Verification Number (BVN) and all other relevant information including without limitation, Name, Address, Date of Birth, Gender, amongst others for the purpose of retaining such information and data on the CRMS portal.
3. That the Borrower hereby irrevocably and unconditionally authorises the Lender to disclose all information and/or document relating to the Company and/or any of its directors or officers to CRMS for the purpose of retaining such information and/or document on the CRMS portal.
4. By signing this offer letter/loan agreement and by drawing on the loan, the borrower covenants to repay the loan as and when due. In the event that the borrower fails to repay the loan as agreed, and the loan becomes delinquent, the Lender shall have the right to report the delinquent loan to the CBN through the Credit Risk Management System (CRMS) or by any means, and request the CBN to exercise its regulatory power to direct all Banks and other financial institutions under its regulatory purview to set-off the borrower’s indebtedness from any money standing to the borrower’s credit in any bank account and from any money standing to the borrower’s credit in any bank account and from any other financial assets they may be available in any Nigeria Bank.
5. That this facility gives the Lender the right to share the borrower’s information and/or document (“Data”) with any service provide or third party engaged by the Lender to provide any service or support to the Lender and/or Customer pursuant to this Facility. Consequently, by accepting the facility, the Customer hereby consents to the collection, processing, use and transfer of its Data, within or outside Nigeria, for the purposes stated herein.

LEGAL AND OTHER EXPENSES:
The Borrower shall reimburse the Lender for all reasonable out of pocket expenses, costs, and charges incurred by the Lender in connection with the preparation , execution, administration and enforcement of the terms of this offer letter, including but not limited to Solicitors fees, Stamp Duties and Registration fees. Such charges and costs shall in the event of non-payment by the Borrower on demand be added to the facility and other moneys owing under the terms of this offer letter and shall bear interest accordingly.

INSURANCE:
The Lender shall provide a pool of at least three insurance companies (for the Borrower to choose one) to provide annual insurance.
The Borrower shall maintain a comprehensive insurance against loss or damage by fire, earthquake, rain or windstorm, tornado, civil commotion and such other risks as the Lender may from time to time consider necessary from any of the list of insurance companies to be provided by the Lender in the joint names of the Lender and the Borrower shall duly pay all premiums for keeping such insurance. The Lender’s interest as first loss payee must be duly endorsed on the insurance policy.

REPRESENTATIONS AND WARRANTIES: The Borrower represents and warrants that:
1 The Borrower has the right to accept this facility and has taken all necessary actions to authorise same upon the terms and conditions herein.
2 The Borrower is not in default or under any obligation in respect of any borrowed money that the acceptance of this facility will not be or result in a breach of or default under any provisions of any other agreement to which the Borrower is a party.
3 It is agreed that the facility herein granted shall be cancelled and the outstanding sums shall become payable forthwith upon demand thereof if any event or series of events (including without limitation, any material adverse change in the business, assets or financial condition of the Borrower) occurs, which in the opinion of the Lender may affect the ability or willingness of the Borrower to repay the facility.

CHANGE IN CIRCUMSTANCE:
If the Lender has determined that the introduction of or change in any applicable law or government or other regulatory authority charged with the administration thereof or court of competent jurisdiction or if any extra-ordinary situation arises such that the continuance of the facility transaction in the opinion of the lender makes it impossible for the Lender to continue with the facility transaction or to discharge its obligations herein, or makes it apparent that it is unlawful or illegal for the Borrower or the Lender to fund or maintain or perform their obligations as contemplated by the terms of this Offer Letter, the Lender shall forthwith give notice of such occurrence to the Borrower and the commitment shall forthwith be cancelled or discharged and the Borrower shall on the next succeeding payment date or such earlier date as may be required repay to the Lender the principal amount so disbursed together with accrued interest, if any, and other amount due to the Lender hereunder.

REMEDIES AND WAIVERS:
Failure or delay by the Lender in exercising any remedy, power or right as a Lender shall not be considered as a waiver or impairment thereof nor shall it affect or impair any such remedies, powers or rights in respect of any default.

VALIDITY:
This offer elapses if not accepted within 4 (four) days from the date of the offer and if upon acceptance the conditions precedent in the offer are not met within 5 (five) days from the date of the offer.
If the terms and conditions stated above are acceptable to you, kindly indicate your acceptance by executing this offer letter as provided hereunder and return same.

Yours faithfully,
For: Service Connect Limited
---------------------------------
Obinna Obiekwe
Managing Director

I, ………………………………………….. HEREBY ACCEPT THIS OFFER AND HOLD MYSELF BOUND BY THE TERMS AND CONDITIONS HEREIN STATED.
NAME __________________________
SIGNATURE_____________________
DATE___________________________

IN THE PRESENCE OF
NAME: _______________________________
SIGNATURE: _________________________
DATE________________________________
ADDRESS____________________________
""").strip()


def master_text_to_html(text: str = SERVICE_CONNECT_MASTER_TEXT) -> str:
    blocks: list[str] = []
    headings = {"LETTER OF OFFER", "Collateral Security / Support:", "Availability / Utilization:", "Conditions Precedents to Disbursement:", "Commencement Date:", "Other Conditions:", "Events of Default:", "RIGHT OF SET-OFF:", "COVENANTS: The Borrower hereby covenants with the Lender as follows:", "LEGAL AND OTHER EXPENSES:", "INSURANCE:", "REPRESENTATIONS AND WARRANTIES: The Borrower represents and warrants that:", "CHANGE IN CIRCUMSTANCE:", "REMEDIES AND WAIVERS:", "VALIDITY:", "IN THE PRESENCE OF"}
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        value = "\n".join(lines)
        escaped = escape(value).replace("\n", "<br>")
        if lines[0] in headings or lines[0].rstrip(":") in {heading.rstrip(":") for heading in headings}:
            blocks.append(f"<h2>{escaped}</h2>")
        else:
            blocks.append(f"<p>{escaped}</p>")
    return "\n".join(blocks)


DEFAULT_MASTER_HTML = master_text_to_html()
