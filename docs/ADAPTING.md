# Fitting apmatch to a company

Work from top to bottom and run `apmatch validate <id>` after each step. It names the file, the field and the
problem. Unknown settings are errors, so a typo cannot go unnoticed.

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

`companies/acme` now contains working sample data. `legal_names` must list every spelling of your company name
that vendors use. Invoices to anyone else are stopped.

`country` (two letters, such as `DE`) switches on two VAT checks: a vendor abroad that charges VAT, and a vendor at home
that charges none without giving a reason such as reverse charge.

## 2. Connect your data

apmatch needs five tables. Export them as CSV or query them with SQL.

| Table | Required | Optional |
|---|---|---|
| `vendors` | vendor_id, name | aliases, tax_id, ibans, status, category, payment_terms_days, email |
| `orders` | po_number, vendor_id, currency | status, order_date, requester, cost_center |
| `order_lines` | po_number, line_no, description, quantity, unit_price | sku, vendor_sku, unit, receipt_required |
| `receipts` | receipt_no, po_number, po_line, quantity | received_on |
| `posted_invoices` | vendor_id, invoice_number | invoice_date, gross_total, currency, po_number, po_line, quantity, line_total, doc_type, credits_invoice, account, cost_center |

`receipts` can be left out for two-way matching. Without `posted_invoices`, only duplicates inside apmatch are
found. Each optional column of it switches something on:

- `line_total` (net amount of the order line): small price rises are added up over all invoices of the order line.
- `credits_invoice` (the number of the original invoice) or `doc_type: credit_note`: marks credit notes. Their quantities can have
  either sign. All credits of one invoice are added up. A credited quantity may be invoiced again, but only if `line_total` shows
  that it was credited at the full order price: a credit for a part of the price is a correction, and the goods stay. For
  returned goods, book the return in the goods receipts as well (negative quantity), otherwise the new delivery looks like too much.
- `account` and `cost_center`: suggested for invoices without an order, if most of the vendor's last invoices were booked there.

`validate` lists vendors that share a tax ID. They count as one business: an order may name the other number, and their invoices are
compared with each other, because the same business entered twice is a common way to pay twice. The same invoice number with
the same total is stopped. With another total a person looks, since companies of a group may share a tax ID.

**Other column names:** `columns` maps our name to yours. **Other codes:** `values` maps your value to ours.

```yaml
orders:
  source: EKKO.csv
  columns: {po_number: EBELN, vendor_id: LIFNR, currency: WAERS, status: STATU}
  values: {status: {A: open, E: closed, L: cancelled}}
```

**From SAP:** the field names of Nordwerk are only an example, and its files are simplified. Prepare a real export like this:

- Bank accounts are not in LFA1. Take them from LFBK, and the IBAN from TIBAN.
- Invoice date and gross amount are in the header RBKP, order line and quantity in RSEG. Join them.
- Goods receipts from MSEG or EKBE need the movement type: a reversal (102, 122) must be a negative quantity.
- NETPR is the price per PEINH units. Divide it, because `unit_price` is the price of one unit.
- Whether an order is open follows from the flags for deletion and final invoice (LOEKZ, EREKZ), not from one status field.

Vendor status is `active` or `blocked`. Order status is `open`, `closed` or `cancelled`. Several bank accounts or
aliases in one cell are separated by `|` (`list_separator`).

**SQL:** set `connector: sql`, `location: path/to/file.db`, and write a query as `source`. Only SELECT works, and
the database is opened read-only. SQLite is built in. For PostgreSQL, SQL Server or others, subclass
`SqliteConnector` and override `_connect`. [Harborline](../companies/harborline/company.yaml) is an example.

**API:** subclass `apmatch.connectors.Connector`, implement its five read methods, and set
`connector: my_package.sap:SapConnector`. Your own settings go into `data.options`.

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

Common spellings (pcs, each, hrs, kgs) and e-invoice unit codes are known. `unit_aliases` adds more. A unit
without a conversion goes to a person. It is never guessed.

## 4. Tolerances

A difference passes only if it is inside **every** limit that is set. With `price_pct: 2` and `price_abs: 50`, a
price that is 1.5% too high still stops if it costs more than 50 on that order line.

`tolerance_overrides` change them for a vendor `category` or for single `vendors`. Single vendors win.
Absolute limits are in the currency of the invoice.

`quantity_pct` is what you accept above the **ordered** quantity, `received_pct` above the **received** one. Leave
the second at 0 if you only pay for what arrived. Freight, surcharges and similar costs share the limit
`charges_abs`, no matter whether the vendor prints them as a line or below the table. Costs that have their own
line on the order are compared with that line instead.

`price_abs` counts for the order line, not for the invoice: what earlier invoices cost too much is added, if `posted_invoices` has
`line_total`.

## 5. Checks

The **Rules** page of the web screen lists every check with its code. For each code you can set:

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

Use `confirm` only for rules that look for words. A rule that the model clears stays visible as a note. It is not
allowed together with `severity: block`.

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
  override_role: cfo                 # may approve an invoice marked "Stop". Default: the highest level
```

Limits are in `base_currency`. For other currencies set `fx_rates`. An invoice without a rate goes to the
highest level.

With `four_eyes: true`, whoever added an invoice may not approve it. This needs users (see below). For invoices that were added
before the first user existed, nobody knows who it was, so the rule does not apply to them.

Separate the duties: the role that places orders should not be the role that approves their invoices.

The export (`Export approved`) is a CSV file with one row per invoice. Each invoice is exported once, so that it cannot be
posted twice. If a file was lost, `/api/<id>/approved.csv` lists all approved invoices with the time of their export. `due_date` is the later one of the printed date and
the date from the terms in your vendor data. Amounts of credit notes are negative, and
`credits_invoice` names the original invoice. `discount_until`, `discount_percent` and `discount_amount` are filled if the invoice
offers a cash discount, and `suggested_account` for invoices without an order. If somebody approved a file that could not be read, its
row only has the name in `file`, and the amounts must be typed in.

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

`judge_meaning` asks the model only about lines and charges that code could not pair with the order, and about rules
with `confirm: true`. It says which order line is meant, and code compares the numbers. Two different item numbers are
never paired.

`second_check` lets the model judge every invoice that the rules would approve. It gets the document, all policies,
and this vendor's records, orders and earlier invoices. It can object, but it cannot clear a finding. It costs about
as much as the reading.

`guidance` tells the model things that are neither in the data nor in the policies. Write down what a new colleague
would have to be told, for example how a limit is meant. If invoices may not leave your network, use
`mode: off`. XML invoices and tidy PDFs still work, and `layout.labels` teaches the offline reader other labels.

## 10. Measure before you rely on it

1. Take 50 to 100 real invoices, including every kind of mistake you have seen.
2. Write down the right answer for each, **before** running the program. Copy the format of
   `evals/nordwerk/gold.json`.
3. Run `apmatch eval acme --llm`. The command fails if a problem invoice was recommended for approval.
4. Run it again after every change of settings.

## Before others use it

**Users.** Without users, the server only answers on its own computer and believes every name. With the first user, everyone has to
sign in, and roles come from the login:

```bash
apmatch user add "Ada Keller" --role acme=cfo --role other=viewer    # asks for a password of 12 or more characters
apmatch user add "Mail import" --role acme=clerk --no-password       # a program
apmatch user token "Mail import"                                     # its key for the API, valid for a year
apmatch user list
```

A role is one of your approval levels, `clerk` (adds, holds, returns and rejects, but approves nothing) or `viewer` (changes nothing).
Users only see the companies they have a role for. `user add` with a known name replaces roles and password and signs that person
out. After 5 wrong passwords a name is locked for 15 minutes. There is no single sign-on.

**Other computers.** `apmatch serve --host 0.0.0.0 --allow-host invoices.example.com` lets them in, but refuses to start
without users. The same holds for `--allow-host` alone, since a proxy on the same computer opens the program to others. The program itself speaks plain HTTP, so put a proxy with HTTPS in front. For
[Caddy](https://caddyserver.com) this is the whole configuration:

```
invoices.example.com {
    reverse_proxy localhost:8000
}
```

Other proxies must pass on the `Host` header and set `X-Forwarded-Proto`. If the proxy runs on another machine or in another
container, name its address in the environment variable `FORWARDED_ALLOW_IPS`; otherwise the cookie is not marked as HTTPS only.

**Docker.** `compose.yaml` in the main folder starts everything. It reads `companies/` from your disk, keeps its own data in the volume
`data`, and is only reachable from the same computer until you change `ports` and add `--allow-host`.

**Records**

- Back up the `var` folder (in Docker the volume `data`). It holds the invoices, the audit trail and the users.
- `apmatch verify-audit` shows whether an entry in the history was changed. Someone who can write to the file and
  knows the code could rebuild the whole chain, so store the backups where they cannot be changed.
- The regulations for keeping invoices differ by country. Ask your tax adviser.
