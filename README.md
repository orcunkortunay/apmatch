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

1. **Invoices arrive** as PDF, scan or European e-invoice (XRechnung, Peppol, ZUGFeRD, Factur-X), and are added in the browser.
2. **Each one is checked** against orders, goods receipts, vendor master data and earlier invoices from your ERP export.
3. **You get a sorted list.** Problems come first, each with its reason and the team it belongs to: a price difference goes to
   Procurement, a missing delivery to Receiving, a new bank account to Security.
4. **You decide**: approve, put on hold, return to vendor or reject. Approval limits apply, and approving against the
   recommendation needs a comment. If a goods receipt was booked late, *Check again* uses the new data.
5. **Approved invoices leave as CSV** for your ERP, each one only once, with due date, cost centre and the last day for a cash
   discount. Credit notes are negative. Invoices without an order get the account where this vendor is usually booked.
6. **The [Figures page](docs/images/figures.png)** shows how often people disagreed. A check that is overruled again and again is
   too strict. A stopped invoice that no check had found needs a new rule.

A short delivery looks like this. Partial deliveries, several orders on one invoice, and other units (boxes of 100, days
against hours) are handled too.

![Three-way match: 5 shaft couplings invoiced, 5 ordered, 3 received. The line is highlighted and the invoice is on hold.](docs/images/match.png)

## What it checks

| Area | Examples |
|---|---|
| Order and delivery | price, quantity, goods not received, already invoiced, items or freight that nobody ordered, closed orders, small price rises that add up over several invoices |
| Duplicates | same number, same amount under a similar number, same number in a later year, same vendor under a second vendor number |
| Credit notes | the original invoice is known, all credits together are not larger than it |
| Vendor and fraud | bank account not on file, invalid IBAN, blocked or unknown vendor, tax ID of someone else |
| Document | missing details, addressed to another company, sums that do not add up, too old, a PDF that shows other figures than the e-invoice data inside it |
| VAT | unusual rate, wrong amount, VAT from a vendor abroad, a domestic vendor that charges no VAT and gives no reason |
| Your own rules | for example "software above GBP 5,000 needs a security review" |

Tolerances, owners and severity of all 46 checks are settings. Each finding quotes the company policy behind it.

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
  has no such text, so by default a scan goes to a person. E-invoices are read by code, without AI.
- When fraud is suspected, no email to the vendor is drafted: the address may be the fraudster's.
- If the AI fails, the checks still run, but nothing is recommended for payment.

## How well does it work?

Three blind tests, each with 102 new fictional invoices (60 wrong, 42 correct), against the AI model working without this program:

| | Wrong invoices that would be paid | False alarms | Right decisions | Cost per invoice |
|---|---|---|---|---|
| Test 1: apmatch, version 1, large model | 4 of 60 | 5 of 42 | 93 of 102 | $0.033 |
| Test 1: large model on its own | 2 of 60 | 0 of 42 | **100 of 102** | $0.034 |
| Test 2: apmatch, version 2, large model | **0 of 60** | 6 of 42 | 96 of 102 | $0.080 |
| Test 2: large model on its own | **0 of 60** | 0 of 42 | **102 of 102** | $0.067 |
| Test 3: apmatch, version 3, **small model** | **0 of 60** | 3 of 42 | 99 of 102 | **$0.003** |
| Test 3: small model on its own | 3 of 60 | 1 of 42 | 98 of 102 | **$0.002** |
| Test 3: large model on its own | **0 of 60** | 0 of 42 | **102 of 102** | $0.068 |

*Large: Claude Opus 5.6. Small: Claude Haiku 5.5. Costs are for the recommendation, without the written explanation.*

- **With the large model, the program does not decide better.** The model on its own won tests 1 and 2. I did not hope for that,
  and it changed the design: in version 3 the model decides what words mean, and code decides about facts.
- **With the small model, the program comes close to the large one for a twenty-third of the price.** It paid no wrong invoice and
  stopped all 60 for the right reason. The price is three false alarms, just within the limit that was set before the test.
- **It is not shown that the program makes the small model better.** The small model on its own would have paid three wrong
  invoices, but 99 against 98 right decisions can be chance.

**The program has changed since test 3.** Version 4 corrects the causes of its three false alarms and adds e-invoice formats, credit
notes and a login. It has not taken a blind test, so the table does not describe it. On the saved replies of all three
tests it pays none of the 180 wrong invoices, but it was corrected with these invoices, so that proves little.

What the program adds in any case is exact arithmetic, a documented reason for every stop, approval limits and an audit trail.

The invoices and answers were made and checked by AI agents, not by an accountant. With explanations, the large model costs
roughly $0.06 to $0.30 per invoice. Method, every mistake and all raw replies: [docs/EVALUATION.md](docs/EVALUATION.md).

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
apmatch eval                      # the 159 built-in invoices
```

`--offline` works without AI: it reads XML and tidy PDFs, and the rules decide alone. Leave it out to use Claude, which needs
access to the API and costs money:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

The default model, Claude Opus 5.6, requires 30-day data retention. The model can be changed per company
(`llm.model`), for example to `claude-haiku-5-5`, the small model of test 3. For Opus, the server-side fallback for refused
requests is switched on. Haiku has none, so an invoice that it refuses goes to a person.

**For several people:** as soon as a user exists, everyone has to sign in. Names and roles then come from the login.

```bash
docker compose run --rm apmatch user add "Your Name" --role nordwerk=cfo     # without Docker: apmatch user add ...
docker compose up -d                                                         # open http://localhost:8000
```

A clerk adds invoices but approves nothing, a viewer only looks, and with `four_eyes` nobody approves an invoice that they added.
[Before others use it](docs/ADAPTING.md#before-others-use-it) explains HTTPS, tokens for programs and backups.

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

- **ERP and email.** No automatic email intake and no posting. Data comes in as an export and goes out as CSV.
- **Single sign-on** and a second factor. The built-in login has names, passwords and roles.
- **Tax codes** are not suggested. The suggested account only repeats where earlier invoices of the vendor were booked.
- **Down payments** are not calculated. An e-invoice that names one goes to a person.
- **VAT** is only checked for plausibility. Date of supply, addresses and the customer's VAT ID are not checked.
- **E-invoices** are compared with your orders, but not tested against the official rules of XRechnung or Peppol.
- Exchange rates are fixed in the settings and only used for approval limits.

## Project layout

```
companies/<name>/   settings, policies, data and optional plugins.py of each company
src/apmatch/        extraction/  connectors/  matching.py  meaning.py  checks.py  investigator.py  store.py  users.py  web/
evals/              159 sample invoices with expected results (gold.json)
exam/               the three blind tests, with all raw replies
docs/               ADAPTING.md for new companies, EVALUATION.md for all test results
demo/               generator for the sample invoices and ERP data
tests/              pytest, runs without API access
```

Python, FastAPI, Pydantic, SQLite and the Anthropic SDK. Built with the help of Claude Code.
All companies, people, tax numbers and bank accounts are fictional.

## License

[MIT](LICENSE)
