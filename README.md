# apmatch

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

apmatch checks supplier invoices before they are paid. It compares each invoice with the purchase order and the delivery
and shows what does not fit. A person then approves or rejects it.

![An invoice next to the result: five shaft couplings were billed and ordered, but only three were received](docs/images/match.png)

Here the vendor billed five shaft couplings, but only three arrived.

## What it finds

- a price or quantity that differs from the order
- goods that were billed but not delivered
- an invoice that was sent twice, even under another number
- a bank account that is not on file for the vendor
- wrong totals and wrong VAT
- anything against your own rules, such as "software above GBP 5,000 needs a security review"

There are 48 checks. Each company sets its own limits, approval levels and responsible teams.

Invoices can be PDFs, scans or e-invoices (XRechnung, Peppol, ZUGFeRD, Factur-X). Orders, deliveries and vendors come from
CSV files or an SQL database. Approved invoices are exported as CSV.

If something was misread or is missing, you can correct it, and the invoice is checked again. A decision can be undone until the
invoice is exported. The history shows who did what, with the old and the new values.

## Try it

You need Python 3.11 or newer. The sample invoices work without an account or API key.

```bash
git clone https://github.com/orcunkortunay/apmatch
cd apmatch
python -m venv .venv
.venv/Scripts/activate          # Linux and macOS: source .venv/bin/activate
pip install -e .
apmatch serve --offline
```

Open http://127.0.0.1:8000, click "Add invoices" and pick some files from `evals/nordwerk`.

![The list of waiting invoices in three groups: do not pay, check first, ready to approve](docs/images/queue.png)

`--offline` uses fixed rules only. Without it, Claude also reads and explains the invoices. That costs money and needs access to
the API: sign in with `ant auth login` ([ant CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)) or set
`ANTHROPIC_API_KEY`.

## What the AI does

Ordinary code compares prices, quantities, sums, bank accounts and earlier invoices. Claude has four jobs:

1. Read PDFs and scans.
2. Match invoice lines to the order when the wording differs.
3. Take a second look at invoices that passed every rule. It can stop them.
4. Explain the problem and suggest what to do ([example](docs/images/decision.png)).

It cannot approve an invoice, and it cannot remove a finding about amounts, bank accounts or duplicates. The numbers it reads
from a PDF are looked up again in the text of the file. A scan has no such text, so a person looks at it
unless the company's settings accept readable scans.

## How well it works

I tested apmatch three times. Each test had 102 new invoices that the program had never seen, 60 of them with a mistake. In
the third test it used a small, cheap model:

| | Wrong invoices passed | Correct invoices stopped | Cost per invoice |
|---|---|---|---|
| apmatch with Claude Haiku 5.5 | 0 of 60 | 3 of 42 | $0.003 |
| Claude Haiku 5.5 alone | 3 of 60 | 1 of 42 | $0.002 |
| Claude Opus 5.6 alone | 0 of 60 | 0 of 42 | $0.068 |

The large model alone made no mistake here, and it also beat apmatch in the first two tests, with 100 to 93 and 102 to 96
right decisions. apmatch comes close to it for a small part of the cost. The gap to the small model alone is too
small to rule out chance. The costs do not include written explanations.

The table is about version 3. Version 4, the current one, corrects the three false alarms but has not had such a test yet. The
invoices and the right answers were written by AI agents, not by an accountant.
[All results and mistakes](docs/EVALUATION.md)

## Use it for your company

```bash
apmatch new acme
apmatch validate acme
```

This creates `companies/acme/company.yaml`, where you enter your column names, limits and rules.
[docs/ADAPTING.md](docs/ADAPTING.md) explains every step. [docs/SERVER.md](docs/SERVER.md) covers users, Docker and HTTPS.

Three made-up companies are included: a machine builder with SAP-style files, a software firm without goods receipts, and a food
importer with an SQL database.

## What is missing

- Invoices are not fetched from email, and nothing is posted to the ERP system.
- Tax codes are not suggested.
- Down payments are not calculated. If an e-invoice names one, a person looks at it.
- VAT is only checked for plausibility.
- E-invoices are not validated against the official XRechnung and Peppol rules.
- There is no single sign-on.

## Code

- `src/apmatch`: the program (Python, FastAPI, Pydantic, SQLite, Anthropic SDK)
- `companies`: settings, policies and data of each company
- `evals`: 159 sample invoices with the expected results
- `exam`: the three tests with all replies of the models
- `tests`: automatic tests, run with `pip install -e ".[dev]"` and `pytest`

All companies, people and bank accounts are made up. [MIT license](LICENSE).
