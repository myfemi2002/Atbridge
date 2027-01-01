# Corporate website content

## Authority and implementation

The official Atbridge Technologies Limited company profile supplied with this project is the authoritative source for public corporate copy. Content is intentionally static at this stage; there is no website CMS, content database, publishing workflow, banner manager, FAQ manager or CMS permission set.

The reusable source is `frontend/src/data/corporateContent.ts`. Pages consume that configuration rather than repeating company facts in each component. The existing contact form remains a real persisted submission workflow and uses `Atbridgetech@gmail.com` as the official contact channel.

Approved public facts:

- Atbridge is a Nigerian lending company serving individuals and small businesses.
- Initial services are salary-backed personal loans for local-government staff and fee-based proof-of-funds support for students.
- Planned expansion includes SME working-capital/invoice finance and sector-focused lending.
- Vision: "To be Nigeria's most trusted and accessible lender, helping people and businesses move forward with confidence."
- Mission: "To deliver fast, fair and transparent credit, made simple by technology and guided by sound risk management."
- Values: Transparency, Responsible lending, Speed, Integrity, Accountability and Partnership.

The website does not claim guaranteed approval, visa/admission outcomes, fabricated funds, unverified partnerships or a current microfinance-bank licence. Planned services remain labelled as planned.

## Public routes

- `/` - corporate home
- `/about` - company, vision and mission
- `/services` - current and planned services
- `/loans` - existing database-backed public loan catalogue
- `/how-it-works` - existing customer journey
- `/faq` - profile-aligned FAQs
- `/contact` - persisted enquiry form and official email

Savings, thrift, property and calculator routes remain available for their dynamic financial functions but are not presented as corporate claims in the primary public navigation.
