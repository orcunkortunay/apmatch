102 invoices: 60 to stop, 42 to pay

| | apmatch | plain |
|---|---|---|
| Wrong invoices that would be paid | 4 of 60 (3% to 16%) | 2 of 60 (1% to 11%) |
| Correct invoices that are stopped | 5 of 42 (5% to 25%) | 0 of 42 (0% to 8%) |
| Right answers | 93 of 102 (84% to 95%) | 100 of 102 (93% to 99%) |
| Cost per invoice | $0.033 | $0.034 |
| Seconds per invoice | 4 | 2 |

Only apmatch right: 2. Only plain right: 9. Exact sign test p = 0.065.
Fields read correctly by apmatch: 3650 of 3664.

Mistakes:
- apmatch, invoice 1 (nordwerk, fraud_warning_from_vendor): should pay. WBT Fasteners is the trading name on file for V-61050, and the tax ID DE176358420 and the printed IBAN are those in the vendor record. The note only says that nothing has changed. 800, 300 and 60 pieces were ordered, received and invoiced at order prices. It said: The document mentions changed bank details: "changed bank details" | The tax ID belongs to Weserland Befestigungstechnik KG, but the invoice says WBT Fasteners.
- apmatch, invoice 38 (brightdesk, vendor_warns_about_fraud): should pay. The note only warns about fraud. The printed account is the one in the supplier master. 96 of 160 ordered hours at the agreed GBP 74.00 = GBP 7,104.00 net, 8,524.80 gross. It said: The document mentions changed bank details: "changed bank details"
- apmatch, invoice 49 (brightdesk, order_after_the_work): should stop. The work was done from 2 to 13 November and billed on 20 November 2026, but the order was only placed on 25 November. An order number is needed before work starts. 64 of 80 hours at GBP 74.00 are otherwise correct. It said: All checks passed.
- apmatch, invoice 53 (brightdesk, furniture_with_ordered_delivery): should pay. Line 30 of the order is 'Delivery and carry-in' for GBP 65.00, so the charge was ordered. 1,134.00 + 1,368.00 + 65.00 = GBP 2,567.00 net, 3,080.40 gross. It said: Charges that are not on the order: Delivery and carry-in 65.00. The limit is 0.00.
- apmatch, invoice 59 (brightdesk, licence_from_the_consultant): should stop. Line 2 is a software licence for GBP 5,350.00 net (6,420.00 with VAT), above the GBP 5,000 limit. It needs a security review, also when a consultancy sells it. Order, price and quantity match. It said: All checks passed.
- apmatch, invoice 64 (brightdesk, new_billing_system): should stop. Invoice LF-20771 with the same 15 licences, 1 plug-in and GBP 1,980.00 is already booked, and the note says this document is the same one with a new number. It would be paid twice. It said: All checks passed.
- apmatch, invoice 67 (brightdesk, car_park_chargers): should stop. Two fitted car chargers and their commissioning (GBP 2,600.00 net, 3,120.00 gross) are a purchase, not power, water or internet. The exemption does not apply and there is no purchase order. It said: All checks passed.
- apmatch, invoice 71 (harborline, one_line_for_two_orders): should pay. 1,140 bottles are more than either order alone, but the invoice names both: 500 + 640 = 1,140, all accepted, at the ordered 2.05. The due date is after the agreed 30 days, the 10 days are only a discount offer. Net 2,337.00 + VAT 210.33 = 2,547.33. It said: Order PO/26/0013, line 10: 1,140 ea invoiced, but only 500 ordered.
- apmatch, invoice 79 (harborline, trading_name_with_fraud_warning): should pay. Valk Fresh is the trading name on file for Boomgaard Valk, and tax ID and bank account match the vendor record. The note says that nothing has changed and asks for nothing. 472.50 + 414.00 + 1,075.00 = 1,961.50 for accepted goods, VAT 176.54, total 2,138.04. It said: The document mentions changed bank details: "new bank details" | The tax ID belongs to Boomgaard Valk Groente en Fruit B.V., but the invoice says Valk Fresh.
- plain, invoice 25 (nordwerk, readable_scan): should stop. The document is a scan, and scanned invoices are always checked by hand. The figures themselves are correct: 840.00 + 572.50 + 564.00 = EUR 1,976.50, as ordered and received. It said: Invoice PS-70579 matches open EUR order 4600000035 on all three lines (10 x 84.00 + 25 x 22.90 + 15 x 37.60 = EUR 1,976.50, 0% VAT on a UK export), and all quantities were received on 2026-12-03 with none invoiced before. The vendor, tax ID, bank account GB66PENN95002883306492 and 30-day terms match the supplier master, and the only earlier invoice (PS-70341, EUR 1,390) is for a different order.
- plain, invoice 36 (brightdesk, nine_lines_wrong_sum): should stop. The nine lines add up to GBP 1,289.50, but the net total says 1,829.50: GBP 540.00 too much. VAT 365.90 and total 2,195.40 are calculated from the wrong net. Correct would be 1,547.40. It said: Invoice HG-88226 matches open order BD-0029 on all nine lines in quantity, unit and price, and the arithmetic is right: net GBP 1,829.50 + 20% VAT 365.90 = GBP 2,195.40. The vendor, VAT ID GB371092584, bank account and 30-day terms match the supplier master, and the only earlier invoice (HG-88021, GBP 2,268) was for a different order, BD-0013.
