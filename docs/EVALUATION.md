# How well does it work? The full test record

In short: version 1 lost a blind test, here called exam, against the same model on its own. Version 2 paid no wrong
invoice, but lost again. Version 3 took its exam with a small, cheap model. It paid no wrong invoice and
had 99 of 102 right, for a twenty-third of the price of the large model, which had all 102 right. **Version 4, the current
program, has not taken an exam.** The details follow in the
order in which they happened: exams 1 and 2 and the trial on 26 December 2026, exam 3 on 27 December. The times and hashes in the
seal files are my own record; nobody else has certified them.

## Built-in invoices

`apmatch eval` runs 159 sample invoices, each with its expected result: 56 correct ones and 103 with a mistake.

| Offline reader, 159 invoices | |
|---|---|
| Correct recommendation | 159 of 159 |
| Problem invoices recommended for approval | 0 of 103 |
| Correct invoices stopped | 0 of 56 |

**Read this with care.** These invoices were made for this project by `demo/generate.py`, and the program was corrected
until it passed them. The
result shows that the rules do what they should. It does not show how the program copes with real invoices, and
the PDFs use only three layouts. The tests add 552 random invoices, 432 of them with a random mistake; none of
the 432 was recommended for approval.

The LLM path is tested against a fake server: correct handling of answers, errors, refusals and manipulated
invoices. Before the exams, version 1 also had **a small trial with 10 of these invoices** and the real model
(Claude Opus 5.6):

- None of the 6 problem invoices was recommended for approval.
- One of the 4 correct invoices was stopped without need: the model reported an unusual account number as a doubt.
  Doubts and remarks are now separate. Read again, 9 of the 10 got the right recommendation (the tenth, a long
  invoice that was right the first time, was not repeated).
- An invoice with a problem cost about $0.07 to $0.10, a short correct one about $0.03.

Ten invoices are too few for a success rate. The raw replies of this first trial were not kept. `apmatch eval --llm` measures all of them.

## Exam 1: version 1 against the same model on its own

The invoices above cannot show whether the program is useful, because it was built with them. The exam can. On
26 December 2026 the program took it once, and so did the same model (Claude Opus 5.6) without the program.

| | apmatch | Claude on its own |
|---|---|---|
| Right decisions | 93 of 102 | **100 of 102** |
| Wrong invoices that would be paid | 4 of 60 (95% interval 3% to 16%) | **2 of 60** (1% to 11%) |
| Correct invoices that are stopped | 5 of 42 (5% to 25%) | **0 of 42** (0% to 8%) |
| Cost per invoice | $0.033 | $0.034 |

**The model on its own decided better than the program.** Only the program was right on 2 invoices, only the model
on 9 (exact sign test p = 0.065). Two answers are open to debate; without them it is 92 against 99 of 100
(p = 0.039).

What went wrong:

- **Fixed rules miss the meaning.** Three correct invoices were stopped because the vendor *warned* about fake bank
  changes. A software licence sold by a consultancy, car chargers from a power company, a second bill under a new
  number and work done before the order was placed all passed, because no rule describes them.
- Two correct invoices were stopped by plain gaps in the rules: delivery that was on the order under an unusual
  name, and one line that covers two orders.
- **The model missed a sum.** On one invoice nine lines add up to GBP 1,289.50, but the total says 1,829.50. The
  model wrote "the arithmetic is right". Code does not make that mistake.
- Reading was not the problem: 3,650 of 3,664 values were right. The other 14 are one freight line that was read as
  a charge.

The two never paid the same wrong invoice. Stopping whenever *either* objects would have caught all 60, with the
same 5 false alarms. That was worked out after the results were known, so it is an idea and not a result.

**Version 2** is built on it: the second check was added, and the rules behind the false alarms were corrected.
Version 1 is kept in `exam/round1/program_v1.zip`.

How exam 1 was made:

- **102 invoices for three companies**, 42 correct and 60 with a mistake, in eight layouts, ten of them scans. Many
  correct ones look suspicious, and many mistakes are hard to see.
- **Unseen.** Three AI agents wrote the cases from the company policies alone, without access to the program's
  code. The program was frozen before its maintainer saw them (`exam/round1/FROZEN.json`, `exam/round1/SEAL.json`).
- **Checked answers.** AI agents solved all invoices twice without the answers, the second time in shuffled order,
  and agreed on all 102 both times. No accountant has checked them.
- **A strong opponent.** The model got the PDF, all policies and the matching ERP records, already picked out.

Limits: the invoices are fictional. Authors, checkers and both candidates are all Claude, which may favour the model
on its own. The ERP data of two companies had no trading names, so the program lacked a fact that the model had. This
touched two invoices, and the program would have stopped both anyway. The model's run was interrupted after 6
invoices by a sign-in problem and went on later. No invoice was asked twice. All raw replies are in
`exam/round1/results/`.

## Exam 2: version 2, on new invoices

102 new invoices, written in the same way by agents that saw neither the program nor exam 1. 30 of them are long
(25 to 60 lines). Version 2 was frozen before they were written (`exam/round2/FROZEN.json`), and it was fixed in
advance that short and long invoices are also reported separately.

Three other agents answered all 102 without seeing the answers. They agreed on every one, and on the reason for all
60 that must be stopped. For two of the 42 correct ones they were not fully sure, so it was fixed in advance that the
result is also given without them. No accountant has checked the answers.

| | apmatch, version 2 | Claude on its own |
|---|---|---|
| Right decisions | 96 of 102 | **102 of 102** |
| Wrong invoices that would be paid | **0 of 60** (95% interval 0% to 6%) | **0 of 60** (0% to 6%) |
| Correct invoices that are stopped | 6 of 42 (7% to 28%) | **0 of 42** (0% to 8%) |
| Long invoices only: right decisions | 28 of 30 | **30 of 30** |
| Cost per invoice | $0.080 | $0.067 |

**The combination did not beat the model on its own** (exact sign test p = 0.031; without the two unsure cases 94
against 100 of 100). Letting either side object did stop every wrong invoice, but so did the model alone, without
false alarms.

- **The second check worked.** The rules alone would have paid two wrong invoices: an electricity period billed twice,
  and a software licence sold by a consultancy. The model stopped both and raised no false objection.
- **All 6 false alarms come from the first half of the program.** Two are a bug: the search for bank accounts glued
  a tax number to the account next to it. Three are rules that do not understand words: 44 time sheet entries were not
  matched to three order lines, a travel line had another wording, and consultants' hours were taken for hardware. In
  the last case the account number was misread on a poor scan.
- **What follows.** Code should have the last word on exact facts such as sums, quantities and account numbers. Where a
  rule has to guess what words mean, the model is the better judge, and a rule should not overrule it.
- Over both exams the model alone would have paid 2 of 120 wrong invoices, one of them because of a wrong sum. Exact
  checks, an audit trail and approval by a person therefore keep their place, but this exam did not show that they
  improve the decision.

The limits of exam 1 apply here too: fictional invoices, and all authors, checkers and candidates are Claude. The
program of this exam is kept in `exam/round2/program_v2.zip`, all raw replies in `exam/round2/results/`.

## Version 3: code for facts, the model for meaning

Version 3 follows from exam 2: code decides about exact facts, the model about the meaning of words
([`meaning.py`](../src/apmatch/meaning.py)). The bug in the search for bank accounts is fixed.

In a rehearsal with the saved replies of both exams (`python -m exam.replay`), version 3 gets 203 of 204 invoices right and
pays none of the 120 wrong ones. It still stops the poor scan with the unreadable account number, which is intended. **This is no proof.**
The program was corrected with these invoices, the 14 new questions about words were answered by a separate Claude agent
and not through the program's own request, and where a second check was new, the saved answer of the model on its own
stood in. The fair result is exam 3, below.

### A small trial with the real model

On 26 December 2026 version 3 ran once from start to finish with the real model, explanations included. The trial used the
10 invoices of exam 2 on which it has a question about words: 3 correct ones, 7 with a mistake. Version 2 had stopped
all three correct ones without need.

- **All 10 recommendations were right**, and each of the 7 stops has the right reason.
- The model answered the open questions as intended: it matched all 44 and all 28 entries of two time sheets to their order
  lines, and said that "laptop rollout support" is not hardware, but a rack server is.
- One of the 7 was found only by the second check: 6.5 hours that were worked four days before the order was placed.
- It cost $1.78, so $0.18 per invoice: $0.06 for a short correct one, up to $0.31 for a long one with an explanation.
- On the last invoice the cost limit of the trial blocked the explanation. The text from fixed rules took its place, and
  the recommendation was not affected.
- After the trial, the instructions for the explanation were changed: a draft to the vendor must no longer name internal
  limits or blame the vendor for a missing goods receipt. That change was not tried with the real model.

This shows that the new step works with the real model. It says nothing about new invoices: the program was corrected with
these. All raw replies are in `exam/round2/trial_v3.jsonl`.

## Exam 3: version 3 with a small model

In exams 1 and 2 the large model on its own was the better choice. So the third exam asks another question: **is the program
worth having with a small model?** Claude Haiku 5.5 costs a fortieth of Claude Opus 5.6 per token.

The rules were written before the invoices existed ([`PROTOCOL.md`](../exam/round3/PROTOCOL.md)): who takes part, what is
compared, and when "as good as the large model" may be said. Then version 3 was frozen, and three agents that saw neither the
program nor the earlier exams wrote 102 new invoices, 30 of them long. Three other agents answered them blind and agreed on all
102. They were not sure about one, so the result is also given without it. All three candidates ran once, without a technical
failure, for $7.45.

| | apmatch 3 with Haiku | Haiku on its own | Opus on its own |
|---|---|---|---|
| Right decisions | 99 of 102 (95% interval 92% to 99%) | 98 of 102 (90% to 98%) | **102 of 102** (96% to 100%) |
| Wrong invoices that would be paid | **0 of 60** (0% to 6%) | 3 of 60 (2% to 14%) | **0 of 60** (0% to 6%) |
| Correct invoices that are stopped | 3 of 42 (2% to 19%) | 1 of 42 (0% to 12%) | **0 of 42** (0% to 8%) |
| Long invoices only: right decisions | **30 of 30** | 29 of 30 | **30 of 30** |
| Cost per invoice | $0.0030 | $0.0023 | $0.068 |
| Seconds per invoice | 13 | 7 | 4 |

**Main question: not shown.** Only the program was right on 4 invoices, only Haiku on its own on 3 (exact sign test p = 1.0).
The two make different mistakes: the program stops too much, Haiku on its own pays too much. In accounts payable the
second is worse, but 0 against 3 paid invoices is also too small a difference to rule out chance (p = 0.25).

**Price question: yes, just.** The rule set in advance allows "as good as the large model" if the program pays no more wrong
invoices and has at most three right decisions fewer. It has exactly three fewer (p = 0.25). It costs 23 times less. In plain words:
a person had to look at three correct invoices more than with the large model, and no wrong one got through. Haiku on its own does not
meet the rule. Without the unsure invoice the counts are 98, 97 and 101 of 101, and both answers stay the same.

- **All 60 stops have the right reason.** I compared them with the authors' reasons after the exam. The rules found 57. The second
  check found the other three, which no rule describes: work done before the order was placed, hardware sold by a consultancy,
  and building work that called itself exempt from orders.
- **One false alarm is wrong arithmetic by the model.** The second check claimed that 19% of 9,715.75 is 1,846.09. It is 1,845.99,
  as printed, and the program had already calculated that correctly.
- **Two false alarms are harmless sentences** that the model took for an attempt to influence the check, for example "This invoice is
  still open in our books. Please let us have your payment."
- **What Haiku on its own would have paid:** foreign VAT of 1,046.75 that is not owed, 30 days to pay where 45 are agreed, and paper
  ordered in cases but billed in reams, for which this company has no conversion on file. The program has a plain rule for each of the three.
- Both kinds of false alarm are corrected in version 4, below. The table describes version 3.

Before the exam, the small model was tried on three old invoices of exam 2, to see whether the requests work ($0.02). They did, and nothing
was changed. One of the three was correct and was stopped by the program and by Haiku on its own.

Limits: those of exams 1 and 2 apply here too. Explanations were switched off, as in both earlier exams. Version 3 with the large model
has not taken an exam. The program is kept in `exam/round3/program_v3.zip`, all raw replies in `exam/round3/results/`.

## Version 4: the current program, without an exam

Version 4 was made after exam 3, on 27 December 2026. Two changes answer its false alarms:

- The second check now says whether a wrong sum is its only objection. If code has recalculated every sum from the printed
  figures and found nothing, that objection becomes a note.
- A sentence that only reminds of an open payment, or says that the bank account has not changed, no longer counts as pressure.

The rest are functions that no exam covers: the e-invoice formats CII, ZUGFeRD and Factur-X, credit notes that are added up and free
the order again, price rises added up over several invoices, vendors with two numbers, cash discount, and the login.

**Rehearsal with the saved replies** (`python -m exam.replay`, free):

| | Right recommendation | Wrong invoices that would be paid |
|---|---|---|
| Invoices of exam 1 | 102 of 102 | 0 of 60 |
| Invoices of exam 2 | 101 of 102 | 0 of 60 |
| Invoices of exam 3, small model | 101 of 102 | 0 of 60 |

The two needless stops are the poor scan of exam 2, and the miscalculated VAT of exam 3: the old reply does not contain the new
answer about sums. **This is no proof.** The program was corrected with these invoices. Version 4 has also never been run with the real
model; its request for the second check has one more field than the one that was tested.

**E-invoices** were also read from the 34 example files that the European Commission publishes for the standard EN 16931
(15 CII, 19 UBL, [ConnectingEurope/eInvoicing-EN16931](https://github.com/ConnectingEurope/eInvoicing-EN16931)). All could be read,
and net and gross total agreed in all of them. In 15 files at least one line total is not quantity times price as written in the
file, for example because price and base quantity are swapped. Such an invoice would go to a person. The files are not part
of this repository.

**Review.** Before it was finished, an AI agent that had not written version 4 searched it for mistakes and proved each with a script.
It found twelve. The most serious ones: returned goods credited below the order price hid an overcharge, a credit for a part
of the price let the whole quantity be billed again, a ZUGFeRD page could name another buyer than the data inside, and a server
behind a proxy started without a login. All twelve are corrected, and each has a test.

## The seal files

The program, the invoices and the comparison were hashed before each exam. For exams 1 and 2, two of the three hashes were computed again
before publication: the program hash had included installation metadata that is not in the zip file, and a translation of
the reasons was removed from the answers. `SEAL.json` holds the new and the original values. Invoices, answers and program
did not change.

## Repeat it

```bash
# These commands use exam 2. Set the environment variable EXAM_ROUND to 1 or 3 for the others.
python -m exam.run report    # the tables above, from the saved replies. Also: --part long, --part short
python -m exam.replay        # today's program on the saved replies, free
python -m exam.build         # writes the invoices, ERP records and answers again
```

A new exam needs new scenarios in `exam/round<number>/scenarios/`. Then `python -m exam.run seal` freezes the program and
the answers, and `python -m exam.run take apmatch --limit 10` and `take plain --limit 7` run both candidates. That costs money;
nothing new is started once the limit in dollars is reached. `take` refuses to run with a program that was changed after the
seal, so it cannot continue the first two exams. The small model takes part as `apmatch-haiku` and `plain-haiku`.
