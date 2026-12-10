# External integrations and the credentials they need

CalERP itself needs no external service to run. The integrations below are optional; each lists what to obtain and where to enter it. Never commit any of these values to git: enter them in the CalERP settings or in `deploy/.env` on the server.

| Integration | What you need | Where to enter it |
| --- | --- | --- |
| Outgoing email (quotes, invoices, notifications) | SMTP host, port, username, password, TLS setting (e.g. Google Workspace, Microsoft 365, Amazon SES, Zoho) | `deploy/.env` (`SMTP_*`) or *Settings* > *Technical* > *Outgoing Mail Servers* |
| Incoming email (replies into the chatter, helpdesk tickets by email) | IMAP host, username, password; an email alias domain | *Settings* > *Technical* > *Incoming Mail Servers*; *Settings* > *General* > *Alias Domain* |
| Google or Microsoft sign-in for email (OAuth instead of passwords) | Google Cloud OAuth client ID and secret, or Azure app ID and secret | *Settings* > *General* > *Gmail* / *Outlook* |
| GST e-invoicing (IRN) and e-way bills | An IRP/NIC API account via a GST Suvidha Provider (GSP): username, password, client ID and secret | Not included: Odoo's `l10n_in_edi` connects through Odoo's IAP service, which needs an Odoo subscription. A GSP connector is the recommended next module (see KNOWN_LIMITATIONS). |
| Bank feeds (automatic statement sync) | A bank API or aggregator (e.g. Account Aggregator / bank's corporate API) | Not included; statements are imported as CSV/XLSX/CAMT/OFX files today. |
| Payment links on invoices (Razorpay, Stripe, PayPal) | Merchant key ID and secret from the provider | *Accounting/Invoicing* > *Configuration* > *Payment Providers* (Stripe, PayPal, Razorpay providers ship with Odoo Community) |
| Maps / address autocomplete | Google Places API key | *Settings* > *Integrations* (Google Address Autocomplete) |
| SMS | Odoo IAP credits (paid) or a custom SMS gateway | *Settings* > *Technical* > *SMS* |
