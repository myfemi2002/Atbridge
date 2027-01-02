# Identity document management

Identity documents are private, authenticated records. New customer identity documents are submitted through a browser camera capture session. The backend issues a short-lived, single-use session bound to the authenticated customer, document type and side, and records `CUSTOMER_CAMERA` as the source. Customer file-upload requests for identity document types are rejected.

Staff with `customers.documents.capture` may use the admin camera endpoint. Staff with `customers.documents.upload` may upload an existing JPG, PNG or PDF. The backend records `ADMIN_CAMERA` or `ADMIN_FILE_UPLOAD`; clients cannot choose the source. Supporting documents that are not identity documents retain the conventional customer upload flow.

Front/back or single/biodata sides are stored separately. Replacements create a new version and preserve the superseded record. Files are stored privately and served only through authenticated authorization checks. Camera capture is an evidence collection method; it does not prove physical authenticity or prevent fraud.
