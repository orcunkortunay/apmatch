# Test results

apmatch took three tests on 26 and 27 December 2026. Each had 102 new invoices, 60 with a mistake and 42 correct. The same
invoices were also given to a Claude model without apmatch.

| Test | Who | Right decisions | Wrong invoices passed | Correct invoices stopped | Cost per invoice |
|---|---|---|---|---|---|
| 1 | apmatch 1 with Opus | 93 of 102 | 4 of 60 | 5 of 42 | $0.033 |
| 1 | Opus alone | 100 of 102 | 2 of 60 | 0 of 42 | $0.034 |
| 2 | apmatch 2 with Opus | 96 of 102 | 0 of 60 | 6 of 42 | $0.080 |
| 2 | Opus alone | 102 of 102 | 0 of 60 | 0 of 42 | $0.067 |
| 3 | apmatch 3 with Haiku | 99 of 102 | 0 of 60 | 3 of 42 | $0.0030 |
| 3 | Haiku alone | 98 of 102 | 3 of 60 | 1 of 42 | $0.0023 |
| 3 | Opus alone | 102 of 102 | 0 of 60 | 0 of 42 | $0.068 |

Opus is Claude Opus 5.6, Haiku is Claude Haiku 5.5. Costs are without written explanations.

- With the large model, apmatch decides worse than the model alone.
- With the small model, apmatch comes close to the large model at a 23rd of the cost.
- Whether apmatch makes the small model better is open. The difference of one invoice means nothing.
- **Version 4, the current one, has not had such a test.**

## How the tests were made

AI agents wrote the invoices from the policies of the three sample companies. They never saw the program. The program
was frozen before its developer saw the invoices, and each candidate had one run. Other agents then solved all invoices without
the answers and agreed with every one of them. No accountant has checked them.

Many correct invoices look suspicious, and many mistakes are hard to see. Some invoices are scans, and tests 2 and 3 have 30 long
ones with 25 to 60 lines. The model alone got the PDF, all policies and the matching records from the ERP data.

Program, invoices and answers are in the [`exam`](../exam) folder, with every reply of the models. `SEAL.json` holds the hashes
from before each test. They are my own record, and nobody else has certified them.

## Test 1

Opus alone was right on 9 invoices where apmatch was wrong. The opposite happened twice (exact sign test, p = 0.065). Two answers
are debatable. Without them it is 99 to 92 of 100 (p = 0.039).

What went wrong in apmatch 1:

- It stopped three correct invoices because the vendor had only warned about fake changes of bank details.
- It stopped two more because of gaps in the rules: a delivery charge with an unusual name, and one line for two orders.
- It passed four wrong ones that no rule describes: a software licence sold by a consultancy, car chargers from a power
  company, a second bill under a new number, and work done before the order.

Opus alone missed a sum: nine lines add up to GBP 1,289.50, but the total says 1,829.50. It also passed a scan, although this
company checks scans by hand.

The two never passed the same wrong invoice. So version 2 lets the model look at every invoice that the rules pass.

## Test 2

Version 2 passed nothing wrong, but neither did Opus alone, and Opus stopped no correct invoice (p = 0.031, and 100 to 94 without two
debatable answers).

- The second look by the model worked. It stopped two wrong invoices that the rules had passed.
- All six false alarms came from the rules. Two were a bug in the search for bank accounts. Three were rules that did not understand
  the wording, for example 44 time sheet entries for three order lines. One was an account number on a bad scan.

So in version 3 the model decides what words mean, and code decides about numbers.

Version 3 then checked 10 of these invoices with the real model, explanations included. All 10 were right. That cost $1.78, or $0.06 to
$0.31 per invoice. The program had been corrected with these invoices, so this is no test result. The replies are in
`exam/round2/trial_v3.jsonl`.

## Test 3

Opus alone had won twice, so this test asked if apmatch is worth having with a small model. The
[rules](../exam/round3/PROTOCOL.md) were written down before the invoices existed.

**Is apmatch with Haiku better than Haiku alone?** Not shown. Each was right on a few invoices where the other was wrong, 4 and 3
(p = 1.0). Haiku alone passed three wrong invoices and apmatch none, but that can also be chance (p = 0.25).

**Is it as good as Opus?** Yes by the rule set in advance, and only just: no more wrong invoices passed, and at most three right
decisions fewer. It had exactly three fewer. Without one debatable invoice the result is the same.

The three false alarms:

- Haiku claimed that 19% of 9,715.75 is 1,846.09. It is 1,845.99, as printed.
- Two harmless sentences were taken for pressure, such as "This invoice is still open in our books. Please let us have your
  payment."

All 60 stops had the right reason. The rules found 57, the second look by the model found 3.

Haiku alone passed foreign VAT that is not owed, a due date after 30 days where 45 are agreed, and paper that was ordered in cases but
billed in reams.

## Version 4

Version 4 corrects the three false alarms. It also adds more e-invoice formats, credit notes that are added up, small price rises
over several invoices, vendors with two numbers, cash discounts and a login. None of this was part of a test.

It checked the 102 invoices of test 3 once with Haiku, for $0.30. All 102 decisions were right, with the right reasons. It had been
corrected with exactly these invoices, so this only shows that it runs. Two things are still open:

- Haiku calculated the VAT correctly this time, so that correction was not needed and is untested with the real model.
- Haiku missed the vendor's tax ID on seven invoices, against two with version 3. It changed no decision.

The explanations of version 4 and version 4 with Opus were not tried with the real model.

With the saved replies of the tests (`python -m exam.replay`, free), version 4 gets 102, 101 and 101 of 102 right and passes no
wrong invoice. That is no test result either.

An AI agent that had not written version 4 searched it for mistakes and found twelve. For example, a credit for a part of the
price allowed the whole quantity to be billed again, and a server behind a proxy could start without a login. All twelve are
corrected and have a test.

Version 0.4.1 adds corrections by hand, undoing a decision and a search. The checks of invoices that nobody corrects are the same. The
model is told about a correction before its second look. That was not tried with the real model.

Another AI agent searched these additions for mistakes. The worst one: a new invoice number could hide a duplicate, and the invoice was
"Ready to approve". What it found is corrected and has a test.

## Sample invoices and e-invoices

`apmatch eval` checks the 159 sample invoices without AI. All 159 results are as expected. The program was corrected until they were,
so this shows that the rules work, not how good they are. The automatic tests add 432 invoices with a random mistake. None of
them is passed.

Before test 1, version 1 checked 10 of the sample invoices with Opus. It passed nothing wrong and stopped one correct invoice. The
replies were not kept. Before test 3, version 3 checked three old invoices with Haiku and stopped the one that was correct.

The 34 official example files for the European standard EN 16931
([source](https://github.com/ConnectingEurope/eInvoicing-EN16931)) can all be read, with the right totals. In 15 of them the price
times the quantity of a line does not give its total as written in the file. Such an invoice goes to a person.

## Limits

- All invoices are made up. Real ones may be harder.
- The authors, the checkers and all candidates are Claude models. That may help the model that works alone.
- In test 1, two companies had no trading names in their ERP data, which the model alone knew. This affected two
  invoices and did not change the result.
- In test 1, the run of the model alone stopped after 6 invoices because of a sign-in problem and continued later. No invoice was
  asked twice.
- For tests 1 and 2, two of the three hashes were calculated again before publication. The first ones included installation files
  that are not in the zip, and the answers contained a translation. `SEAL.json` has both values.

## Repeat the tests

```bash
export EXAM_ROUND=3          # 1, 2 or 3. In PowerShell: $env:EXAM_ROUND = 3
python -m exam.run report    # the table, from the saved replies
python -m exam.replay        # the current program with the saved replies, free
```

For a new test, write scenarios in `exam/round<number>/scenarios/` and run `python -m exam.build`. Then `python -m exam.run seal`
freezes everything, and `python -m exam.run take apmatch-haiku --limit 2` starts the test. It costs money and stops at the limit in
dollars. The other candidates are `apmatch`, `plain` and `plain-haiku`.
