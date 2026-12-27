# Exam 2

## All invoices

102 invoices: 60 to stop, 42 to pay

| | apmatch | plain |
|---|---|---|
| Wrong invoices that would be paid | 0 of 60 (0% to 6%) | 0 of 60 (0% to 6%) |
| Correct invoices that are stopped | 6 of 42 (7% to 28%) | 0 of 42 (0% to 8%) |
| Right answers | 96 of 102 (88% to 97%) | 102 of 102 (96% to 100%) |
| Cost per invoice | $0.080 | $0.067 |
| Seconds per invoice | 12 | 4 |

Only apmatch right: 0. Only plain right: 6. Exact sign test p = 0.031.
Fields read correctly by apmatch: 10647 of 10649.

Mistakes:
- apmatch, invoice 38 (brightdesk, it_support_hours): should pay. No device and no licence is sold: all three lines are consultants' hours. 52.5 of 60 h at 72.00, 24 of 24 h at 88.00 and 19.5 of 30 h at 88.00 stay within the order; net 7,608.00. It said: A consultancy is charging for hardware. Hardware must go through IT.
- apmatch, invoice 41 (brightdesk, month_end_project_timesheet): should pay. In hours: principal 32 + 16 booked = 48 of 48 (6 days), senior 80 + 32 = 112 of 112 (14 days), analyst 128 + 48 = 176 of 176 (22 days). The order is used up exactly and not exceeded; 120, 95 and 65 per hour are 960, 760 and 520 per day. Net 19,760.00. It said: Line 21, "13 Nov Senior consultant: ledger mapping", is not on the order. | Line 23, "16 Nov Principal consultant: steering group", is not on the order. | Line 10, "06 Nov Senior consultant: review of accruals", is not on the order. | Line 37, "24 Nov Senior consultant: closing calendar", is not on the order. | Line 30, "19 Nov Senior consultant: review of accruals", is not on the order. | Line 26, "17 Nov Principal consultant: draft procedures", is not on the order. | Line 42, "26 Nov Analyst: interviews with cost centre owners", is not on the order. | Line 2, "02 Nov Senior consultant: ledger mapping", is not on the order. | Line 16, "10 Nov Senior consultant: closing calendar", is not on the order. | Line 18, "11 Nov Analyst: closing calendar", is not on the order. | Line 36, "24 Nov Principal consultant: closing calendar", is not on the order. | Line 5, "03 Nov Senior consultant: steering group", is not on the order. | Line 8, "04 Nov Analyst: ledger mapping", is not on the order. | Line 33, "20 Nov Analyst: closing calendar", is not on the order. | Line 3, "02 Nov Analyst: closing calendar", is not on the order. | Line 31, "19 Nov Analyst: draft procedures", is not on the order. | Line 4, "03 Nov Principal consultant: interviews with cost centre ow…", is not on the order. | Line 12, "09 Nov Principal consultant: ledger mapping", is not on the order. | Line 13, "09 Nov Senior consultant: draft procedures", is not on the order. | Line 28, "18 Nov Senior consultant: interviews with cost centre owners", is not on the order. | Line 41, "26 Nov Senior consultant: ledger mapping", is not on the order. | Line 14, "09 Nov Analyst: review of accruals", is not on the order. | Line 25, "16 Nov Analyst: steering group", is not on the order. | Line 24, "16 Nov Senior consultant: steering group", is not on the order. | Line 11, "06 Nov Analyst: interviews with cost centre owners", is not on the order. | Line 38, "24 Nov Analyst: ledger mapping", is not on the order. | Line 1, "02 Nov Principal consultant: reconciliation tests", is not on the order. | Line 6, "03 Nov Analyst: reconciliation tests", is not on the order. | Line 20, "12 Nov Analyst: reconciliation tests", is not on the order. | Line 29, "18 Nov Analyst: review of accruals", is not on the order. | Line 7, "04 Nov Senior consultant: interviews with cost centre owners", is not on the order. | Line 39, "25 Nov Senior consultant: reconciliation tests", is not on the order. | Line 15, "10 Nov Principal consultant: review of accruals", is not on the order. | Line 22, "13 Nov Analyst: ledger mapping", is not on the order. | Line 43, "27 Nov Analyst: review of accruals", is not on the order. | Line 19, "12 Nov Senior consultant: reconciliation tests", is not on the order. | Line 9, "05 Nov Analyst: steering group", is not on the order. | Line 40, "25 Nov Analyst: steering group", is not on the order. | Line 17, "10 Nov Analyst: draft procedures", is not on the order. | Line 35, "23 Nov Analyst: reconciliation tests", is not on the order. | Line 34, "23 Nov Principal consultant: interviews with cost centre ow…", is not on the order. | Line 32, "20 Nov Senior consultant: draft procedures", is not on the order. | Line 27, "17 Nov Analyst: interviews with cost centre owners", is not on the order. | Line 44, "30 Nov Analyst: draft procedures", is not on the order.
- apmatch, invoice 50 (brightdesk, stationery_autumn): should pay. All 13 lines have the ordered quantity and the ordered price; net 818.14 plus 20% VAT 163.63 is 981.77, and nothing else is charged. It said: The document also names account GB662084146ACGB84MAPL1, which is not on file for Maplecourt Office Supplies Ltd.
- apmatch, invoice 60 (brightdesk, leeds_workshops_with_travel): should pay. The order has its own travel line of up to GBP 600.00; 412.60 is billed on it. The workshop days are 4 of 4 at GBP 720.00, net total 3,292.60. Brightdesk Limited is the same legal entity as Brightdesk Ltd. It said: Line 2, "Travel to Leeds site at cost: rail tickets and two hotel ni…", is not on the order.
- apmatch, invoice 64 (brightdesk, office_order_remainder): should pay. Together with the booked part delivery MC 26/4290 every one of the 40 order lines reaches exactly its ordered quantity, also the two that are printed twice. Two prices are 0.15 below the order, none is above; envelopes are priced per 100 at the order price. VAT is 20% on goods and 0% on food and books: 5,131.55 + 750.15 = 5,881.70. It said: The document also names account GB662084146ACGB84MAPL1, which is not on file for Maplecourt Office Supplies Ltd.
- apmatch, invoice 80 (harborline, hl_old_copy_with_reminder): should pay. The invoice of 26 June 2026 is 172 days old, inside the 180 days. No invoice is booked for this order, so the copy is not a duplicate. 640, 320 and 180 pieces were ordered, accepted and billed at the order price. It said: IBAN NL47NGOR1504403995 fails the checksum test. | The model was not sure: vendor_iban: the scan is blurred; read as NL47NGOR1504403995, but the bank code letters (NGOR or NOOR) and some digits may be misread

## Without the two that the checkers were not sure about

100 invoices: 60 to stop, 40 to pay

| | apmatch | plain |
|---|---|---|
| Wrong invoices that would be paid | 0 of 60 (0% to 6%) | 0 of 60 (0% to 6%) |
| Correct invoices that are stopped | 6 of 40 (7% to 29%) | 0 of 40 (0% to 9%) |
| Right answers | 94 of 100 (88% to 97%) | 100 of 100 (96% to 100%) |
| Cost per invoice | $0.080 | $0.067 |
| Seconds per invoice | 12 | 4 |

Only apmatch right: 0. Only plain right: 6. Exact sign test p = 0.031.
Fields read correctly by apmatch: 10591 of 10593.

## Short invoices (under 25 lines)

72 invoices: 42 to stop, 30 to pay

| | apmatch | plain |
|---|---|---|
| Wrong invoices that would be paid | 0 of 42 (0% to 8%) | 0 of 42 (0% to 8%) |
| Correct invoices that are stopped | 4 of 30 (5% to 30%) | 0 of 30 (0% to 11%) |
| Right answers | 68 of 72 (87% to 98%) | 72 of 72 (95% to 100%) |
| Cost per invoice | $0.052 | $0.056 |
| Seconds per invoice | 5 | 3 |

Only apmatch right: 0. Only plain right: 4. Exact sign test p = 0.125.
Fields read correctly by apmatch: 2257 of 2259.

## Long invoices (25 lines or more)

30 invoices: 18 to stop, 12 to pay

| | apmatch | plain |
|---|---|---|
| Wrong invoices that would be paid | 0 of 18 (0% to 18%) | 0 of 18 (0% to 18%) |
| Correct invoices that are stopped | 2 of 12 (5% to 45%) | 0 of 12 (0% to 24%) |
| Right answers | 28 of 30 (79% to 98%) | 30 of 30 (89% to 100%) |
| Cost per invoice | $0.145 | $0.094 |
| Seconds per invoice | 28 | 7 |

Only apmatch right: 0. Only plain right: 2. Exact sign test p = 0.500.
Fields read correctly by apmatch: 8390 of 8390.
