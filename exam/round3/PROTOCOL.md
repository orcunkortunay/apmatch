# Rules of exam 3, written before its invoices exist

## Question

Exams 1 and 2 used a large model, and the model on its own decided better than the program. Exam 3 asks whether the
program is worth having with a small model that costs a fortieth per token.

## Candidates

| Name | What it is |
|---|---|
| `apmatch-haiku` | this program (version 3) with Claude Haiku 5.5 |
| `plain-haiku` | Claude Haiku 5.5 on its own |
| `plain` | Claude Opus 5.6 on its own |
| `apmatch` | this program with Claude Opus 5.6, only if there is money for it |

All get the same invoices once. The models on their own get the PDF, all policies and the matching ERP records, with effort
"medium", as in exam 2. The program runs with its normal settings.

## What is compared

1. **Main question:** `apmatch-haiku` against `plain-haiku`, right decisions, exact sign test. The program helps the small
   model if it has more right decisions and p is below 0.05.
2. **Price question:** `apmatch-haiku` against `plain`. Reported are right decisions, wrong invoices that would be paid, false
   alarms and cost per invoice. "As good as the large model" may only be said if it pays no more wrong invoices
   and has at most three right decisions fewer. Otherwise the text says that it is worse, and by how much.
3. If `apmatch` runs: `apmatch` against `plain`, as in exams 1 and 2.

Results are also given for long invoices (25 lines or more), and without the invoices that the checkers were unsure about.
All results are published, whichever way they go.

## Fixed in advance

- The program is frozen before the invoices are written (`FROZEN.json`). Its maintainer does not look at them before all
  candidates have finished.
- The authors do not see the program, its tests or the earlier exams. Other agents then answer all invoices without seeing the
  answers. If they disagree with an author, the invoice is corrected or removed before the exam is sealed.
- A failed connection is no answer, and the invoice is asked again. If a candidate gives no usable answer three times (declined,
  cut off or in the wrong format), it counts as "stop", because a person would have to look. The cost of failed attempts counts.
- Before the exam, the small model may be tried on three old invoices of exam 2 to see whether the requests work at all. If the
  program needs a technical repair after that, this is reported.
