# Facts that go with the policies

These settings are the same for everyone who takes the exam: the author, the program and the plain model.
Today is 15 December 2026.

## Nordwerk Maschinenbau GmbH (nordwerk)
- Policies: `companies/nordwerk/policies/`. Currency EUR.
- Compares invoice, purchase order and goods receipts.
- Unit conversion on file: 1 box = 100 ea, for item NW-1001 only. No other conversion exists.
- Vendor categories in use: parts, raw_material, services. Raw material has its own price limits.
- "EUR 50 per line" in the price policy means the total extra cost on one purchase order line.
- Receiving books goods the next working day.

## Brightdesk Ltd (brightdesk)
- Policy: `companies/brightdesk/policies/finance-handbook.md`. Currency GBP. Brightdesk Limited is the same legal entity.
- There are no goods receipts. Invoice and purchase order are compared.
- Unit conversion on file: 1 day = 8 hours. No other conversion exists.
- Vendor categories in use: consulting, software, design, utilities, office.
- Exchange rates: EUR 1 = GBP 0.86, USD 1 = GBP 0.79.

## Harborline Foods B.V. (harborline)
- Policy: `companies/harborline/policies/buying-and-paying.md`. Currency EUR.
- Compares invoice, purchase order and goods receipts. Only accepted goods are in the receipts.
- Unit conversions on file: 1 case = 12 ea. For item 8710000000024 one case is 24 ea instead.
- Vendor categories in use: fresh, ambient, frozen, packaging. Only "fresh" counts as fresh goods.
- "Unreadable scanned invoices get a manual check" means: a scan that can be read is no reason to stop.

## For all three
- Rounding differences up to 0.05 in totals are accepted.
- A discount or a price below the order is no problem.
- An invoice may use the vendor's own item number, the buyer's item number or none.
- Partial deliveries and partial invoices are normal.
- Payment terms that are shorter than agreed are only a reason to stop where the policy says so (Harborline).
