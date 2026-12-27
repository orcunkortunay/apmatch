# Setting up a company

Go through the steps in order and run `apmatch validate acme` after each one. It names the file, the field and the problem. Typos in
setting names are reported too.

| You want to | Change |
|---|---|
| use your own column names, number and date formats | `data` |
| read from a database | `data.connector: sql` |
| skip goods receipts | `matching.mode: two_way` |
| allow small differences | `tolerances`, `tolerance_overrides` |
| turn a check off, or make it stricter | `checks` |
| add a simple rule | `custom_rules` |
| add a rule that needs calculation or several tables | `plugins.py` |
| change who may approve what | `approval` |
| connect an ERP by API | your own connector |

## 1. Create the company

```bash
apmatch new acme
```

`companies/acme` now contains working sample data. Change these two settings first:

- `legal_names`: every spelling of your company name that vendors use. Invoices to anyone else are stopped.
- `country`: two letters, such as `DE`. It switches on two VAT checks: a vendor abroad that charges VAT, and a vendor at home that charges
  none without giving a reason.

## 2. Connect your data

apmatch needs five tables. Export them as CSV or query them with SQL.

| Table | Required | Optional |
|---|---|---|
| `vendors` | vendor_id, name | aliases, tax_id, ibans, status, category, payment_terms_days, email |
| `orders` | po_number, vendor_id, currency | status, order_date, requester, cost_center |
| `order_lines` | po_number, line_no, description, quantity, unit_price | sku, vendor_sku, unit, receipt_required |
| `receipts` | receipt_no, po_number, po_line, quantity | received_on |
| `posted_invoices` | vendor_id, invoice_number | invoice_date, gross_total, currency, po_number, po_line, quantity, line_total, doc_type, credits_invoice, account, cost_center |

Without `receipts`, invoices are compared with orders only. Without `posted_invoices`, only duplicates inside apmatch are found.

Some optional columns of `posted_invoices` switch something on:

- `line_total`, the net amount of the order line: small price rises are added up over all invoices of the line.
- `doc_type: credit_note`, or the original invoice number in `credits_invoice`: see below.
- `account` and `cost_center`: suggested for invoices without an order, if most of the vendor's last invoices were booked there.

### Credit notes

All credits of one invoice are added up. A credited quantity can be invoiced again if `line_total` shows that it was credited at the full
order price. A smaller credit only corrects the price. For returned goods, also book a goods receipt with a negative quantity,
otherwise the new delivery looks like too much.

### Vendors with the same tax ID

`validate` lists them. They count as one business, because a vendor that was entered twice is a common way to pay twice. An order may name
either number. The same invoice number with the same total is stopped. With another total a person looks, since companies
of a group can share a tax ID.

### Other names and codes

`columns` maps our column names to yours, and `values` maps your codes to ours:

```yaml
orders:
  source: EKKO.csv
  columns: {po_number: EBELN, vendor_id: LIFNR, currency: WAERS, status: STATU}
  values: {status: {A: open, E: closed, L: cancelled}}
```

Vendors are `active` or `blocked`. Orders are `open`, `closed` or `cancelled`. Several bank accounts or aliases in one cell are
separated by `|` (`list_separator`).

### SAP

The files of Nordwerk only imitate SAP. A real export needs more work:

- Bank accounts are not in LFA1. Take them from LFBK, and the IBAN from TIBAN.
- Invoice date and gross amount are in the header RBKP, order line and quantity in RSEG. Join them.
- Goods receipts from MSEG or EKBE need the movement type: a reversal (102, 122) must be a negative quantity.
- NETPR is the price per PEINH units. Divide it, because `unit_price` is the price of one unit.
- Whether an order is open follows from the flags for deletion and final invoice (LOEKZ, EREKZ), not from one status field.

### SQL

Set `connector: sql` and `location: path/to/file.db`, and write a query as `source`. The database is opened read-only. SQLite is
built in. For others, such as PostgreSQL, subclass `SqliteConnector` and override `_connect`.
[Harborline](../companies/harborline/company.yaml) is an example.

### API

Subclass `apmatch.connectors.Connector`, implement its five read methods, and set `connector: my_package.sap:SapConnector`. Your own
settings go into `data.options`.

## 3. Matching and units

`three_way` compares the invoice with the order and the receipts, `two_way` only with the order. A single order
line can differ through its `receipt_required` field.

If vendors bill in other units than you order:

```yaml
matching:
  unit_conversions:
    - {from_unit: case, to_unit: ea, factor: 12}
    - {from_unit: case, to_unit: ea, factor: 24, sku: "8710000000024"}   # this item only, wins over the line above
```

Common spellings (pcs, each, hrs, kgs) and the unit codes of e-invoices are known. `unit_aliases` adds more. If a conversion is
missing, a person looks at the invoice.

## 4. Tolerances

A difference passes only if it is inside every limit. With `price_pct: 2` and `price_abs: 50`, a price that is 1.5% too high still
stops if it costs more than 50.

| Limit | Meaning |
|---|---|
| `price_pct`, `price_abs` | price above the order, per order line. With `line_total`, earlier invoices count too |
| `quantity_pct` | quantity above the ordered one |
| `received_pct` | quantity above the received one. Leave it at 0 to pay only for what arrived |
| `charges_abs` | freight, surcharges and similar costs together. Costs with their own order line are compared with that line |

Absolute limits are in the currency of the invoice. `tolerance_overrides` change the limits for a vendor `category` or for single
`vendors`. Single vendors win.

## 5. Checks

The Rules page lists every check with its code. For each code you can set:

```yaml
checks:
  terms.shorter: {severity: review}               # info: note only, review: a person looks, block: do not pay
  document.too_old: {params: {max_days: 180}}
  document.scanned: {severity: info}              # a readable scan is fine; an unreadable one still stops
  line.price: {owner: budget_owner, policy: "purchasing.md#Price differences"}
  order.after_invoice: {severity: review}         # the order must exist first. Default: note only
  tax.rate_not_allowed: {enabled: false}
```

| Parameter | Default | Meaning |
|---|---|---|
| `document.missing_field: also_require` | none | more fields that must be present, e.g. `[due_date, vendor_tax_id]` |
| `document.too_old: max_days` | 365 | |
| `duplicate.possible: days` | 30 | how far apart two similar invoices may be |
| `order.missing: exempt_categories` | none | vendor categories that need no order, e.g. `[utilities]` |

## 6. Your own rules

```yaml
custom_rules:
  - id: large_software
    message: Software above GBP 5,000 needs a security review.
    when:                      # all conditions must hold
      - {field: vendor.category, op: "==", value: software}
      - {field: amount_base, op: ">", value: 5000}
    owner: security
  - id: hardware_on_services
    message: A consultancy is charging for hardware.
    when:
      - {field: vendor.category, op: "==", value: consulting}
      - {field: lines.description, op: contains, value: [laptop, monitor]}
    confirm: true              # the model may say that it does not apply, e.g. to "laptop training"
```

Use `confirm` only for rules that look for words. If the model clears a rule, it stays visible as a note. `confirm` and
`severity: block` cannot be combined.

Fields: `amount_base` (total in your currency), and any field of `invoice`, `vendor`, `order`, `lines` or
`charges`, for example `lines.description`. With `lines` and `charges`, one matching entry is enough. Operators:
`== != > >= < <= in not_in contains is_empty not_empty`.

For anything else, write a function in `plugins.py`. [Harborline's](../companies/harborline/plugins.py) is about
20 lines. This file runs as normal Python with full access, so review it like any other code.

## 7. Policies

Put your purchasing and payment rules into `policies/*.md`, one `##` heading per rule. The best fitting section is
shown next to each finding. `validate` lists checks without a fitting text. If the wrong section appears, name the
right one with `policy:` (see step 5).

## 8. Approval

```yaml
approval:
  levels:
    - {up_to: 1000, role: team_lead}
    - {up_to: null, role: cfo}       # the last level has no limit
  override_role: cfo                 # may approve an invoice marked "Do not pay". Default: the highest level
```

Limits are in `base_currency`. For other currencies set `fx_rates`. An invoice without a rate goes to the highest level.

With `four_eyes: true`, nobody can approve an invoice that they added or corrected. This needs [users](SERVER.md#users), and it does not cover
invoices that were added before the first user existed.

The role that places orders should not approve their invoices.

### Corrections

Everyone except a `viewer` can correct what was read. Then the invoice is checked again.

- After a missing order number was added, the invoice can be ready to approve, because the order has to exist and to fit.
- After any other change, somebody has to compare it with the document and approve the invoice with a comment (`correction.compare`).
- If the recommendation was "Do not pay", the invoice still needs the `override_role`. Otherwise a new invoice number could hide a duplicate.
- The bank account cannot be corrected. If it was misread, approve the invoice with a comment.
- An invoice cannot be turned into a credit note or back.

### Export

"Export approved" on the page of decided invoices gives a CSV file with one row per invoice. Each invoice is exported once, so that it is
not posted twice. If a file was lost, `/api/acme/approved.csv` lists all approved invoices with the time of their export.

- `due_date` is the later one of the printed date and the date from the terms in your vendor data.
- Credit notes have negative amounts, and `credits_invoice` names the original invoice.
- `discount_until`, `discount_percent` and `discount_amount` are filled if the invoice offers a cash discount.
- `suggested_account` is filled for invoices without an order.
- If a file could not be read, type the invoice in before you approve it. Otherwise its row has only the name in `file`.
- After the export a decision cannot be undone, because the ERP already has the invoice.

## 9. The model

```yaml
llm:
  mode: auto            # off: never, required: fail without it, auto: use it when credentials exist
  judge_meaning: true       # false: lines with other words than the order always go to a person
  second_check: approvals   # never: the rules decide alone
  investigate: exceptions   # always, never
  prices: {input: 4, output: 20}   # USD per million tokens of your model. Only for the cost on the Figures page
  guidance: |
    - Receiving books goods the next working day.
```

The default `model` is `claude-opus-5-6`. `claude-haiku-5-5` is much cheaper, see [the test results](EVALUATION.md). Opus 5.6 requires that
Anthropic keeps the data for 30 days. If Opus refuses a request, another model takes over. Haiku has no such replacement, so the invoice
goes to a person.

- `judge_meaning`: the model says which order line is meant when code cannot tell, and whether a rule with `confirm: true` applies. Code
  then compares the numbers. Two different item numbers are never paired.
- `second_check`: the model looks at every invoice that the rules would approve. It can object, but it cannot clear a finding. This costs
  about as much as the reading.
- `guidance`: what a new colleague would have to be told, because it is neither in the data nor in the policies.

If invoices may not leave your network, use `mode: off`. E-invoices and tidy PDFs still work, and `layout.labels` teaches the
offline reader other labels.

## 10. Test it with your own invoices

1. Take 50 to 100 real invoices, including every kind of mistake you have seen.
2. Write down the right answer for each before you run the program. Copy the format of `evals/nordwerk/gold.json`.
3. Run `apmatch eval acme --llm`. The command fails if a problem invoice was recommended for approval.
4. Run it again after every change of settings.
