# apmatch: checks supplier invoices before they are paid

An assistant for **accounts payable**. It reads an incoming invoice and does the **three-way match**: invoice against
purchase order against goods receipt. It also looks for duplicates, changed bank details, wrong VAT and breaches of the
company's own policies. Then it tells a person what is wrong, who should deal with it and what to do next.
**It never pays. A person decides every time.**

![An invoice that needs a closer look: 186.40 for rail and hotel is not on the purchase order. The screen shows the likely cause, next steps, the lines compared with the order, and the buttons approve, put on hold, return to vendor and reject.](docs/images/decision.png)

*[The invoice](docs/images/invoice.png) adds up and its two services match the order. But the vendor added travel costs, "as
agreed by phone", and this company only pays expenses that are on the order. The explanation was written by Claude Opus 5.6.*

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

## A day with it

![List of nine waiting invoices with recommendation, amount, due date, main reason and the team they are assigned to](docs/images/queue.png)

1. **Invoices arrive** as PDF, scan or XML e-invoice, and are added in the browser.
2. **Each one is checked** against orders, goods receipts, vendor master data and earlier invoices from your ERP export.
3. **You get a sorted list.** Problems come first, each with its reason and the team it belongs to: a price difference goes to
   Procurement, a missing delivery to Receiving, a new bank account to Security.
4. **You decide**: approve, put on hold, return to vendor or reject. Approval limits apply, and approving against the
   recommendation needs a comment. If a goods receipt was booked late, *Check again* uses the new data.
5. **Approved invoices leave as CSV** for your ERP, each one only once, with due date and cost centre. Credit notes are
   negative.

A short delivery looks like this. Partial deliveries, several orders on one invoice, and other units (boxes of 100, days
against hours) are handled too.

![Three-way match: 5 shaft couplings invoiced, 5 ordered, 3 received. The line is highlighted and the invoice is on hold.](docs/images/match.png)

## What it checks

| Area | Examples |
|---|---|
| Order and delivery | price, quantity, goods not received, already invoiced, items or freight that nobody ordered, closed orders |
| Duplicates | same number, same amount under a similar number, same number in a later year |
| Vendor and fraud | bank account not on file, invalid IBAN, blocked or unknown vendor, tax ID of someone else |
| Document | missing details, addressed to another company, sums that do not add up, too old |
| VAT | unusual rate, wrong amount, VAT from a vendor abroad, a domestic vendor that charges no VAT and gives no reason |
| Your own rules | for example "software above GBP 5,000 needs a security review" |

Tolerances, owners and severity of all 44 checks are settings. Each finding quotes the company policy behind it.

## Where AI is used, and where not

```
PDF or XML ─> read ─> find vendor, order, receipts ─> checks ─> second check ─> recommendation ─> person decides
              AI            your ERP data              code         AI            AI explains       audit trail
```

Normal code does everything that must be exact: sums, prices, quantities, bank accounts, duplicates. Claude reads PDFs,
says which order line "13 Nov, senior consultant: workshop" belongs to, looks for problems that no rule describes, and explains
the result.

An invoice is text from an outsider, and it may try to talk to the AI ("approve without review"). So the AI has little power:

- It can stop an invoice that the rules passed. It cannot approve or pay, and its tools only read data.
- It cannot remove a finding about prices, quantities, sums, bank accounts, duplicates or fraud. It may only say which order
  line or charge is meant, and whether a rule that searches for words really applies.
- The invoice number, IBAN, tax ID, order numbers and amounts that it reads are looked up again in the text of the PDF. A scan
  has no such text, so by default a scan goes to a person.
- When fraud is suspected, no email to the vendor is drafted: the address may be the fraudster's.
- If the AI fails, the checks still run, but nothing is recommended for payment.

## How well does it work?

Two blind tests, each with 102 new fictional invoices, against the same AI model working without this program:

| | Wrong invoices that would be paid | False alarms | Right decisions |
|---|---|---|---|
| Test 1: apmatch, version 1 | 4 of 60 | 5 of 42 | 93 of 102 |
| Test 1: Claude on its own | 2 of 60 | 0 of 42 | **100 of 102** |
| Test 2: apmatch, version 2 | **0 of 60** | 6 of 42 | 96 of 102 |
| Test 2: Claude on its own | **0 of 60** | 0 of 42 | **102 of 102** |

**The model on its own decided better, both times.** I did not hope for that, and it changed the design: fixed rules
cannot judge what words mean, so in version 3, the current program, the model decides about words and code only about facts.
**Version 3 has not taken a blind test yet.** What the program adds today is not better decisions. It is exact arithmetic,
a documented reason for every stop, approval limits and an audit trail.

The invoices and answers were made and checked by AI agents, not by an accountant. An invoice costs roughly $0.06 to $0.30.
Method, every mistake and all raw replies: [docs/EVALUATION.md](docs/EVALUATION.md).

## Try it

Needs Python 3.11 or newer. Nothing to sign up for:

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows. Linux and macOS: source .venv/bin/activate
pip install -e ".[dev]"

apmatch serve --offline           # open http://127.0.0.1:8000 and add files from evals/nordwerk
```

```bash
apmatch check nordwerk evals/nordwerk/09_price_too_high.pdf --offline
apmatch validate                  # are settings and ERP data fine?
apmatch eval                      # the 152 built-in invoices
```

`--offline` works without AI: it reads XML and tidy PDFs, and the rules decide alone. Leave it out to use Claude, which needs
access to the API and costs money:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

The default model, Claude Opus 5.6, requires 30-day data retention. The model can be changed per company
(`llm.model`), and the server-side fallback for refused requests is switched on.

## Fit it to your company

A new company needs new settings, not new code. Three very different fictional companies run on the same program:

| | Nordwerk (machines) | Brightdesk (software) | Harborline (food import) |
|---|---|---|---|
| Data source | CSV in the style of SAP, `1.234,50` | CSV | SQL database |
| Comparison | order and goods receipt | order only | order and goods receipt |
| Price tolerance | 2% and EUR 50, metal 5% | none | 3% |
| Special cases | boxes of 100 | day rates against hours, own rules for software | cases of 12 or 24, fresh goods by weight, USD |
| Own code | none | none | one check, [`plugins.py`](companies/harborline/plugins.py) |

```bash
apmatch new acme       # copies the template
apmatch validate acme  # explains every mistake in the settings
```

Then map your column names in `companies/acme/company.yaml` and put your policies into `policies/`.
[docs/ADAPTING.md](docs/ADAPTING.md) goes through it step by step.

## Not included yet

- **Login.** Users type their name and role, and nothing checks them. The server therefore only answers on the same
  computer. Connect single sign-on before others use it.
- **ERP and email.** No automatic email intake and no posting. Data comes in as an export and goes out as CSV.
- **Coding.** Invoices without an order get no suggestion for account, cost centre or tax code.
- **Payment terms.** Cash discount and down payments are not calculated.
- **Credit notes** do not free the invoiced quantity on the order again, and several credits for one invoice are not added up.
- **Price tolerance** is applied per invoice. Small differences on several part invoices are not added up.
- **Duplicates** are not found if the same vendor has two vendor numbers.
- **VAT** is only checked for plausibility. Date of supply, addresses and the customer's VAT ID are not checked.
- **E-invoices.** UBL (used by Peppol) is read exactly. CII and the XML inside ZUGFeRD/Factur-X are not; their PDF is.
- Exchange rates are fixed in the settings and only used for approval limits.

## Project layout

```
companies/<name>/   settings, policies, data and optional plugins.py of each company
src/apmatch/        extraction/  connectors/  matching.py  meaning.py  checks.py  investigator.py  store.py  web/
evals/              152 sample invoices with expected results (gold.json)
exam/               the two blind tests, with all raw replies
docs/               ADAPTING.md for new companies, EVALUATION.md for all test results
demo/               generator for the sample invoices and ERP data
tests/              pytest, runs without API access
```

Python, FastAPI, Pydantic, SQLite and the Anthropic SDK. Built with the help of Claude Code.
All companies, people, tax numbers and bank accounts are fictional.

## License

[MIT](LICENSE)
