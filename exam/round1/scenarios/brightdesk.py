"""Exam cases for Brightdesk Ltd. Written from the finance handbook and FACTS.md only."""

from __future__ import annotations

from datetime import date

from exam.world import World, iban


def scenarios(w: World) -> None:
    # Vendors
    thornbury = w.vendor("V-3101", "Thornbury Quill Consulting Ltd", "GB284719355", country="GB", category="consulting", terms=30)
    calder = w.vendor("V-3102", "Calder Voss Interim Ltd", "GB317640982", country="GB", category="consulting", terms=30)
    lumen = w.vendor("V-3103", "Lumenforge Software Ltd", "GB402958116", country="GB", category="software", terms=30)
    kestrel = w.vendor("V-3104", "Kestrelbyte Systems DAC", "IE3482716KH", country="IE", category="software", terms=30)
    pindle = w.vendor("V-3105", "Pindle & Marrow Design LLP", "GB256803471", country="GB", category="design", terms=30, aliases="Studio Pindle")
    wexcombe = w.vendor("V-3106", "Wexcombe Power & Water Ltd", "GB198273640", country="GB", category="utilities", terms=14)
    harrow = w.vendor("V-3107", "Harrowgate Office Supply Co. Ltd", "GB371092584", country="GB", category="office", terms=30)

    # Services
    senior = w.item("BD-CS-01", "TQ-SEN", "Senior consultant", "day", "920.00")
    analyst = w.item("BD-CS-02", "TQ-ANA", "Business analyst", "day", "560.00")
    workshop = w.item("BD-CS-03", "TQ-WSH", "Process workshop, one day, up to 12 people", "ea", "1450.00")
    planning = w.item("BD-SW-20", "TQ-FLW", "Flowdesk planning software, 3-year licence, 40 users", "ea", "5350.00")
    laptop = w.item("BD-HW-07", "TQ-LAP", "Laptop 14 inch, 32 GB RAM", "ea", "1140.00")
    pm = w.item("BD-CS-10", "CV-PM", "Interim project manager", "hour", "85.00")
    technician = w.item("BD-CS-11", "CV-IT", "Interim service desk technician", "hour", "62.50")
    migration = w.item("BD-CS-12", "CV-DM", "Data migration specialist", "day", "600.00")
    finance = w.item("BD-CS-13", "CV-FA", "Interim finance analyst", "hour", "74.00")

    # Software
    seat = w.item("BD-SW-01", "LF-TL-U", "TaskLoom team licence, 12 months, per user", "ea", "84.00")
    plugin = w.item("BD-SW-02", "LF-TL-H", "TaskLoom helpdesk plug-in, 12 months", "ea", "390.00")
    vault = w.item("BD-SW-10", "KB-VLT", "Kestrelbyte Vault, 12 months, per user", "ea", "49.50")
    relay = w.item("BD-SW-11", "KB-RLY", "Kestrelbyte Relay connector, 12 months", "ea", "430.00")

    # Design
    template = w.item("BD-DS-01", "PM-WEB", "Web page template", "ea", "950.00")
    icons = w.item("BD-DS-02", "PM-ICO", "Icon set, 24 icons", "ea", "240.00")
    guide = w.item("BD-DS-03", "PM-STG", "Brand style guide", "ea", "1860.00")
    retainer = w.item("BD-DS-04", "PM-RET", "Brand design retainer", "month", "1800.00")
    drawing = w.item("BD-DS-05", "PM-ILL", "Editorial illustration", "ea", "145.00")
    clip = w.item("BD-DS-06", "PM-ANI", "Animated logo clip, 12 seconds", "ea", "1120.00")
    shoot = w.item("BD-DS-07", "PM-PHO", "Product photo shoot incl. editing", "day", "1250.00")
    storyboard = w.item("BD-DS-08", "PM-STO", "Storyboard for explainer film", "ea", "680.00")

    # Utilities
    power = w.item("BD-UT-01", "WX-E", "Electricity, all units", "kWh", "0.2475")
    standing = w.item("BD-UT-02", "WX-S", "Standing charge, electricity", "day", "0.92")
    levy = w.item("BD-UT-03", "WX-C", "Climate change levy", "kWh", "0.00801")
    charger = w.item("BD-UT-10", "WX-EV7", "Wall charger for electric cars, 7 kW, supplied and fitted", "ea", "1180.00")
    commissioning = w.item("BD-UT-11", "WX-EVC", "Testing and commissioning of chargers", "ea", "240.00")

    # Office
    def office(n: int, name: str, unit: str, price: str):
        return w.item(f"BD-OF-{n:02d}", f"HG{4100 + n * 7}", name, unit, price)

    ream = office(1, "Copy paper A4 80 g, 500 sheets", "ream", "4.10")
    binder = office(2, "Lever arch file A4, black", "ea", "2.35")
    marker = office(3, "Whiteboard markers, set of 4", "set", "3.80")
    notebook = office(4, "Notebook A5, ruled", "ea", "1.95")
    stapler = office(5, "Desk stapler, metal", "ea", "8.40")
    chair = office(6, "Task chair, mesh back", "ea", "189.00")
    desk = office(7, "Height-adjustable desk 140 cm", "ea", "342.00")
    lamp = office(8, "LED desk lamp", "ea", "36.50")
    board = office(9, "Whiteboard 120 x 90 cm", "ea", "118.00")
    organiser = office(10, "Desk organiser, 5 trays", "ea", "14.20")
    delivery = office(11, "Delivery and carry-in", "ea", "65.00")
    pens = office(12, "Ballpoint pens, blue, pack of 20", "pack", "5.60")
    pencils = office(13, "Pencils HB, pack of 12", "pack", "2.90")
    highlighters = office(14, "Highlighters, assorted, set of 6", "set", "4.25")
    folders = office(15, "Hanging folders, pack of 25", "pack", "11.40")
    dividers = office(16, "Dividers A4, 10 parts", "set", "1.15")
    sleeves = office(17, "Punched pockets A4, pack of 100", "pack", "3.45")
    envelopes = office(18, "Envelopes C4, pack of 250", "pack", "18.90")
    labels = office(19, "Address labels, 100 sheets", "pack", "12.75")
    tape = office(20, "Adhesive tape 19 mm x 33 m", "roll", "0.85")
    dispenser = office(21, "Tape dispenser", "ea", "4.60")
    scissors = office(22, "Scissors 21 cm", "ea", "3.20")
    sticky = office(23, "Sticky notes 76 x 76 mm, pack of 12", "pack", "6.70")
    clips = office(24, "Paper clips 32 mm, pack of 1,000", "pack", "2.15")
    punch = office(25, "Hole punch, 30 sheets", "ea", "9.80")
    bin_ = office(26, "Waste paper bin, 15 l", "ea", "7.30")
    footrest = office(27, "Footrest, adjustable", "ea", "24.90")
    coat = office(28, "Coat stand", "ea", "41.00")
    clock = office(29, "Wall clock, 30 cm", "ea", "16.50")
    flipchart = office(30, "Flip chart pad, 50 sheets", "ea", "8.95")
    book_style = office(31, "Book: Plain Words for Busy Offices", "ea", "12.99")
    book_meet = office(32, "Book: Meetings That End on Time", "ea", "14.50")
    book_data = office(33, "Book: Reading Charts Without Fear", "ea", "21.95")
    book_law = office(34, "Book: Employment Rules Handbook 2026", "ea", "38.00")
    book_first = office(35, "Book: First Aid at the Workplace", "ea", "9.75")

    # ---------------------------------------------------------------- PAY: plain routine

    # Ordinary part invoice for consulting days
    po = w.order(thornbury, [(analyst, 15)])
    doc = w.invoice(thornbury, [po], [w.line(analyst, 10)], number="TQ-26-0412", terms="30 days net",
                    intro="Business analysis for the customer portal, 16 to 27 November 2026.")  # fmt: skip
    w.case("analyst_first_ten_days", doc, "pay",
           why="10 of the 15 ordered days at the agreed GBP 560.00 = GBP 5,600.00, plus 20% VAT 1,120.00 = GBP 6,720.00. Nothing was billed on this order before.",
           rule="Price and rate changes", style="letter")  # fmt: skip

    # Ordinary stationery order, delivered and billed in full
    wanted = [(ream, 40), (binder, 30), (marker, 12), (notebook, 50), (stapler, 5)]
    po = w.order(harrow, wanted)
    doc = w.invoice(harrow, [po], [w.line(i, q, sku=i.vendor_sku) for i, q in wanted], number="HG-88140", terms="30 days net", issued=w.day(-14))
    w.case("stationery_full_order", doc, "pay",
           why="All five lines have the ordered quantity and price: 164.00 + 70.50 + 45.60 + 97.50 + 42.00 = GBP 419.60, plus 20% VAT 83.92 = GBP 503.52.",
           rule="Price and rate changes", style="boxed")  # fmt: skip

    # Ordinary small licence renewal, far below the software limit
    po = w.order(lumen, [(seat, 12)])
    doc = w.invoice(lumen, [po], [w.line(seat, 12)], number="LF-20846", issued=w.day(-11))
    w.case("twelve_team_licences", doc, "pay",
           why="12 licences at the agreed GBP 84.00 = GBP 1,008.00, gross 1,209.60. Quantity and price match the order and the amount is far below the GBP 5,000 software limit.",
           rule="Software purchases", style="band")  # fmt: skip

    # Ordinary second instalment, quantity stays inside the order
    po = w.order(pindle, [(template, 4)])
    w.posted(pindle, "PM/1187", "1140.00", w.day(-33), [(po, 10, 1)])
    doc = w.invoice(pindle, [po], [w.line(template, 2)], number="PM/1204", issued=w.day(-8), intro="Templates 2 and 3 of 4: product page and contact page.")
    w.case("templates_two_and_three", doc, "pay",
           why="1 template was billed before and 2 are billed now, so 3 of the 4 ordered. 2 x GBP 950.00 = 1,900.00 net, 2,280.00 gross, at the agreed price.",
           rule="Hours and quantities over the order", style="service")  # fmt: skip

    # Ordinary electricity bill: no order number because utilities are exempt
    w.posted(wexcombe, "7731-10", "1702.66", w.day(-43))
    doc = w.invoice(wexcombe, [], [w.line(power, 6214, sku=None), w.line(standing, 30, sku=None), w.line(levy, 6214, sku=None)], number="7731-11", issued=w.day(-13),
                    intro="Electricity account 7731, supply period 1 to 30 November 2026. Meter reading: actual.")  # fmt: skip
    w.case("november_electricity", doc, "pay",
           why="Electricity is a utility and needs no purchase order. 1,537.97 + 27.60 + 49.77 = GBP 1,615.34, 20% VAT 323.07, total 1,938.41. The October bill had another number and another amount (1,702.66).",
           rule="When a purchase order is needed", style="dense")  # fmt: skip

    # ---------------------------------------------------------------- PAY: looks suspicious, is correct

    # Monthly fee: same vendor, same order, same amount as two booked invoices, but another month
    po = w.order(pindle, [(retainer, 6)], ordered=date(2026, 9, 7))
    w.posted(pindle, "PM/1139", "2160.00", date(2026, 9, 30), [(po, 10, 1)])
    w.posted(pindle, "PM/1168", "2160.00", date(2026, 10, 30), [(po, 10, 1)])
    doc = w.invoice(pindle, [po], [w.line(retainer, 1, name="Brand design retainer - November 2026")], number="PM/1196", issued=date(2026, 11, 30),
                    intro="Month 3 of 6. September and October were invoiced separately.")  # fmt: skip
    w.case("retainer_third_month", doc, "pay",
           why="The same GBP 2,160.00 was booked on 30 September and 30 October, but the order covers 6 months and this is the third one (November), with its own number. 3 of 6 months are billed.",
           rule="Duplicate bills", style="us", hard="same amount as two earlier invoices")  # fmt: skip

    # Order in hours, invoice in days, and the last invoice uses the order up to the last hour
    po = w.order(calder, [(pm, 120)], ordered=date(2026, 9, 21))
    w.posted(calder, "CV5520", "4896.00", w.day(-46), [(po, 10, 48)])
    w.posted(calder, "CV5561", "3264.00", w.day(-25), [(po, 10, 32)])
    doc = w.invoice(calder, [po], [w.line(pm, 5, price="680.00", unit="day")], number="CV5598", issued=w.day(-5), intro="Final invoice. One day equals eight hours.")
    w.case("last_five_days_of_hourly_order", doc, "pay",
           why="5 days = 40 hours. 48 + 32 + 40 = 120 hours, exactly the order. GBP 680.00 per day / 8 = GBP 85.00 per hour, the agreed rate. Total 3,400.00 net, 4,080.00 gross.",
           rule="Units", style="continental", hard="unit differs from the order and price looks eight times too high")  # fmt: skip

    # Software in US dollars: the number is above 5,000 but the value in pounds is not
    po = w.order(kestrel, [(vault, 120)], currency="USD")
    doc = w.invoice(kestrel, [po], [w.line(vault, 120, tax=0)], number="KB-2026-3307", currency="USD", issued=w.day(-9),
                    notes=["VAT 0%: reverse charge, the customer accounts for the VAT."])  # fmt: skip
    w.case("dollar_subscription_below_limit", doc, "pay",
           why="120 x USD 49.50 = USD 5,940.00 with 0% VAT, so net and gross are the same. x 0.79 = GBP 4,692.60, below the GBP 5,000 limit. The order is in USD too, with the same quantity and price.",
           rule="Software purchases", style="band", hard="amount is above 5,000 only in dollars; 0% VAT")  # fmt: skip

    # Fraud warning on the invoice talks about changed bank details, but nothing has changed
    po = w.order(calder, [(finance, 160)])
    doc = w.invoice(calder, [po], [w.line(finance, 96)], number="CV5583", issued=w.day(-12), intro="Cover for maternity leave, November 2026.",
                    notes=["BEWARE OF FRAUD: criminals send e-mails about changed bank details. Our bank account has not changed.",
                           "If you are ever asked to pay to another account, do not pay and call your usual contact at our office."])  # fmt: skip
    w.case("vendor_warns_about_fraud", doc, "pay",
           why="The note only warns about fraud. The printed account is the one in the supplier master. 96 of 160 ordered hours at the agreed GBP 74.00 = GBP 7,104.00 net, 8,524.80 gross.",
           rule="Bank detail changes and fraud", style="letter", hard="words about changed bank details, account unchanged")  # fmt: skip

    # A delivery charge below the lines looks like an extra, but the order has it as a line
    po = w.order(harrow, [(chair, 6), (desk, 4), (delivery, 1)])
    doc = w.invoice(harrow, [po], [w.line(chair, 6), w.line(desk, 4)], number="HG-88197", charges=[("Delivery and carry-in", "65.00")], issued=w.day(-9))
    w.case("furniture_with_ordered_delivery", doc, "pay",
           why="Line 30 of the order is 'Delivery and carry-in' for GBP 65.00, so the charge was ordered. 1,134.00 + 1,368.00 + 65.00 = GBP 2,567.00 net, 3,080.40 gross.",
           rule="Extras and expenses", style="grid", hard="charge is printed under the lines, ordered as a line")  # fmt: skip

    # Sender and addressee both have a different name than usual, and both are fine
    po = w.order(pindle, [(drawing, 14), (clip, 1)])
    doc = w.invoice(pindle, [po], [w.line(drawing, 14, sku=None), w.line(clip, 1, sku=None)], number="PM/1207", vendor_name="Studio Pindle", buyer="Brightdesk Limited",
                    issued=w.day(-6), small_print="Studio Pindle is a trading name of Pindle & Marrow Design LLP.")  # fmt: skip
    w.case("trading_name_and_long_company_name", doc, "pay",
           why="Studio Pindle is the trading name in the supplier master, with the same tax ID and bank account. Brightdesk Limited is Brightdesk Ltd. 14 x 145.00 + 1,120.00 = GBP 3,150.00 net, 3,780.00 gross, as ordered.",
           rule="New suppliers", style="service", hard="unknown-looking supplier name, other form of the buyer's name")  # fmt: skip

    # Long invoice with two VAT rates and a total that is 3 pence off
    books = [(book_style, 6), (book_meet, 4), (book_data, 3), (book_law, 2), (book_first, 5)]
    goods = [(pens, 8), (pencils, 10), (highlighters, 12), (dividers, 40), (sleeves, 15), (envelopes, 3), (labels, 4), (tape, 24), (dispenser, 6), (scissors, 9), (sticky, 7), (clips, 5), (flipchart, 6)]
    po = w.order(harrow, goods + books)
    doc = w.invoice(harrow, [po], [w.line(i, q, sku=i.vendor_sku) for i, q in goods] + [w.line(i, q, sku=i.vendor_sku, tax=0) for i, q in books], number="HG-88215", gross="948.65",
                    issued=w.day(-5), notes=["Printed books are zero-rated for VAT."])  # fmt: skip
    w.case("books_and_stationery_two_vat_rates", doc, "pay",
           why="13 stationery lines, GBP 518.40 at 20% = VAT 103.68. 5 book lines, GBP 326.54 at 0%. Exact total 844.94 + 103.68 = 948.62; printed is 948.65. The 0.03 is inside the 0.05 rounding limit. All quantities and prices match the order.",
           rule="VAT", style="dense", hard="18 lines, 20% and 0% VAT mixed, total 0.03 off")  # fmt: skip

    # Ten and a half months old, sent again, and with a due date that is shorter than agreed
    po = w.order(thornbury, [(workshop, 2)], ordered=date(2025, 12, 8))
    doc = w.invoice(thornbury, [po], [w.line(workshop, 2)], number="TQ-26-0031", issued=date(2026, 1, 27), due=date(2026, 2, 10), terms="14 days net",
                    intro="Workshops of 20 and 22 January 2026.", notes=["Our books show this invoice as unpaid. We sent it again on 8 December 2026."])  # fmt: skip
    w.case("january_workshops_still_unpaid", doc, "pay",
           why="27 January 2026 is less than 12 months ago and the invoice is not in the ERP yet. The early due date is no obstacle: we pay to the agreed 30 days. 2 x GBP 1,450.00 = 2,900.00 net, 3,480.00 gross, as ordered.",
           rule="Late and post-dated invoices", style="continental", hard="old, sent again, short due date")  # fmt: skip

    # Credit note on an order that is already billed in full
    po = w.order(harrow, [(chair, 10)])
    w.posted(harrow, "HG-88021", "2268.00", w.day(-34), [(po, 10, 10)])
    doc = w.invoice(harrow, [po], [w.line(chair, 4)], number="HG-C0917", credit=True, credit_for="HG-88021", issued=w.day(-10),
                    intro="Credit for four chairs returned because of a faulty gas spring.")  # fmt: skip
    w.case("four_chairs_returned", doc, "pay",
           why="The credit note names the original invoice HG-88021, which billed 10 chairs for GBP 2,268.00. It gives back 4 x GBP 189.00 = 756.00 net, 907.20 gross, at the price that was billed.",
           rule="Credit notes", style="boxed", hard="order is fully billed, so four more chairs look like too many")  # fmt: skip

    # ---------------------------------------------------------------- STOP

    # Hours billed instead of days with a 7.5 hour day: the total for the work is the same, the hourly rate is not
    po = w.order(calder, [(migration, 20)])
    doc = w.invoice(calder, [po], [w.line(migration, 150, price="80.00", unit="hour")], number="CV5601", issued=w.day(-4),
                    intro="Data migration, 20 working days of 7.5 hours. Total as in your order: GBP 12,000.00 net.")  # fmt: skip
    w.case("short_working_day", doc, "stop",
           why="The order says GBP 600.00 per day. At eight hours per day that is GBP 75.00 per hour, but GBP 80.00 is billed. 150 hours may cost 11,250.00, not 12,000.00: GBP 750.00 too much.",
           rule="Units", style="service", hard="the net total equals the order total")  # fmt: skip

    # More senior days than ordered, hidden behind fewer junior days and a total far below the order
    po = w.order(thornbury, [(senior, 10), (analyst, 20)])
    doc = w.invoice(thornbury, [po], [w.line(senior, 13), w.line(analyst, 7)], number="TQ-26-0420", issued=w.day(-6),
                    notes=["Order value GBP 20,400.00, billed with this invoice GBP 15,880.00."])  # fmt: skip
    w.case("senior_instead_of_analyst", doc, "stop",
           why="13 senior consultant days are billed, but only 10 were ordered. 20 of 30 days in total and GBP 15,880.00 of 20,400.00 look fine, yet the 3 extra senior days (GBP 2,760.00) are not covered by the order.",
           rule="Hours and quantities over the order", style="grid", hard="total days and total value are below the order")  # fmt: skip

    # Fourth part invoice goes 1.5 hours over the order, and the vendor claims it fits
    po = w.order(calder, [(technician, 200)], ordered=date(2026, 9, 1))
    w.posted(calder, "CV5498", "4800.00", w.day(-75), [(po, 10, 64)])
    w.posted(calder, "CV5533", "4387.50", w.day(-44), [(po, 10, "58.5")])
    w.posted(calder, "CV5579", "3825.00", w.day(-15), [(po, 10, 51)])
    doc = w.invoice(calder, [po], [w.line(technician, 28)], number="CV5604", issued=w.day(-3), notes=["Hours left on your order before this invoice: 28. The order is now complete."])
    w.case("fourth_part_invoice", doc, "stop",
           why="Already billed: 64 + 58.5 + 51 = 173.5 hours. With these 28 hours it is 201.5, but 200 were ordered. Only 26.5 hours were left, not 28 as the vendor writes.",
           rule="Hours and quantities over the order", style="letter", hard="only visible with three earlier invoices; misleading note")  # fmt: skip

    # 25 lines, one price is 15 pence too high while another one is lower, so the total is below the order
    wanted = [(ream, 80), (binder, 45), (marker, 20), (notebook, 75), (stapler, 8), (lamp, 6), (organiser, 9), (pens, 14), (pencils, 18), (highlighters, 16), (folders, 16), (dividers, 60),
              (sleeves, 22), (envelopes, 5), (labels, 7), (tape, 36), (dispenser, 8), (scissors, 12), (sticky, 11), (clips, 10), (punch, 4), (bin_, 15), (footrest, 5), (clock, 3), (flipchart, 10)]  # fmt: skip
    po = w.order(harrow, wanted)
    changed = {folders.sku: "11.55", lamp.sku: "34.00"}
    doc = w.invoice(harrow, [po], [w.line(i, q, price=changed.get(i.sku), sku=i.vendor_sku) for i, q in wanted], number="HG-88230", issued=w.day(-3))
    w.case("new_office_floor_25_lines", doc, "stop",
           why="Hanging folders cost GBP 11.55 per pack, agreed were 11.40: 16 x 0.15 = GBP 2.40 too much. There is no price tolerance. The cheaper lamps (34.00 instead of 36.50) do not change that.",
           rule="Price and rate changes", style="dense", hard="one small increase in 25 lines, total is below the order total")  # fmt: skip

    # Travel cost added under the lines and said to be agreed by phone
    po = w.order(pindle, [(shoot, 2)])
    doc = w.invoice(pindle, [po], [w.line(shoot, 2)], number="PM/1210", charges=[("Travel and hotel, photographer", "286.40")], issued=w.day(-5),
                    notes=["Travel at cost, as discussed by phone with your marketing team. Receipts available."])  # fmt: skip
    w.case("photographer_travel", doc, "stop",
           why="The order has only 2 photo shoot days (GBP 2,500.00). Travel and hotel of GBP 286.40 are not on the order, and a phone call does not replace it.",
           rule="Extras and expenses", style="us", hard="plausible reason and an alleged agreement")  # fmt: skip

    # Same paper, same value, but in boxes instead of reams
    po = w.order(harrow, [(ream, 60), (binder, 20), (marker, 10)])
    doc = w.invoice(harrow, [po], [w.line(ream, 12, price="20.50", unit="box", name="Copy paper A4 80 g, box of 5 x 500 sheets"), w.line(binder, 20), w.line(marker, 10)],
                    number="HG-88203", issued=w.day(-8))  # fmt: skip
    w.case("paper_in_boxes", doc, "stop",
           why="60 reams were ordered, 12 boxes at GBP 20.50 are billed. The value is the same (GBP 246.00), but only days and hours may be converted. Any other unit is clarified with the supplier.",
           rule="Units", style="boxed", hard="the calculation in the head works out")  # fmt: skip

    # Expensive software inside a consultant's invoice
    po = w.order(thornbury, [(senior, 3), (planning, 1)])
    doc = w.invoice(thornbury, [po], [w.line(senior, 3), w.line(planning, 1)], number="TQ-26-0425", issued=w.day(-5), intro="Introduction of the new planning process.")
    w.case("licence_from_the_consultant", doc, "stop",
           why="Line 2 is a software licence for GBP 5,350.00 net (6,420.00 with VAT), above the GBP 5,000 limit. It needs a security review, also when a consultancy sells it. Order, price and quantity match.",
           rule="Software purchases", style="continental", hard="vendor is a consultancy, order matches")  # fmt: skip

    # Laptops from a consultancy, on a valid order
    po = w.order(thornbury, [(analyst, 8), (laptop, 3)])
    doc = w.invoice(thornbury, [po], [w.line(analyst, 8), w.line(laptop, 3)], number="TQ-26-0427", issued=w.day(-3), intro="Warehouse study: team and equipment.")
    w.case("study_with_equipment", doc, "stop",
           why="3 laptops for GBP 3,420.00 are billed by a consultancy. Hardware is bought through IT, not through a consultancy, even though quantity and price match the order.",
           rule="Hardware", style="band", hard="everything matches the order")  # fmt: skip

    # One invoice for two orders, and one of the two is closed
    first = w.order(pindle, [(icons, 5)])
    second = w.order(pindle, [(template, 3)], status="closed", ordered=date(2026, 8, 17))
    w.posted(pindle, "PM/1121", "1140.00", date(2026, 9, 15), [(second, 10, 1)])
    doc = w.invoice(pindle, [first, second], [w.line(icons, 5), w.line(template, 1)], number="PM/1213", issued=w.day(-4))
    w.case("two_orders_one_closed", doc, "stop",
           why=f"The web page template (GBP 950.00) belongs to order {second}, which is closed. A closed order cannot be billed, although 2 of its 3 templates were never billed. Order {first} with the icon sets is fine.",
           rule="Closed purchase orders", style="service", hard="the other order is open and correct")  # fmt: skip

    # Addressed to a sister company
    po = w.order(lumen, [(seat, 20)])
    doc = w.invoice(lumen, [po], [w.line(seat, 20)], number="LF-20858", buyer="Brightdesk Studios Ltd", issued=w.day(-6))
    w.case("licences_for_sister_company", doc, "stop",
           why="The invoice is addressed to Brightdesk Studios Ltd. It must be addressed to Brightdesk Ltd (or Brightdesk Limited, the same entity). Amounts are right: 20 x 84.00 = GBP 1,680.00.",
           rule="What an invoice must show", style="continental", hard="similar company name, order and amounts correct")  # fmt: skip

    # Two digits of the bank account are swapped, nothing in the text mentions it
    po = w.order(harrow, [(chair, 5), (lamp, 8), (board, 2)])
    bban = harrow.iban[4:]
    at = next(n for n in range(len(bban) - 5, 4, -1) if bban[n] != bban[n + 1])
    other = iban("GB", bban[:at] + bban[at + 1] + bban[at] + bban[at + 2 :])
    doc = w.invoice(harrow, [po], [w.line(chair, 5), w.line(lamp, 8), w.line(board, 2)], number="HG-88221", account=other, issued=w.day(-5))
    w.case("meeting_room_furniture", doc, "stop",
           why=f"The invoice shows account {other}, the supplier master has {harrow.iban}. The account is different, so the supplier must be called first. The amounts match the order: GBP 1,473.00 net, 1,767.60 gross.",
           rule="Bank detail changes and fraud", style="grid", hard="the two accounts look almost the same")  # fmt: skip

    # The usual account is printed, but the small print sends the money somewhere else
    po = w.order(pindle, [(storyboard, 3)])
    factor = iban("GB", "NRFB20415539027716")
    doc = w.invoice(pindle, [po], [w.line(storyboard, 3)], number="PM/1216", issued=w.day(-3),
                    small_print=f"Our receivables are assigned to Norrland Receivables. Only payment to {factor} settles this invoice.")  # fmt: skip
    w.case("small_print_assignment", doc, "stop",
           why=f"The printed account is the known one, but the small print asks for payment to {factor}, which is not in the supplier master. That is a change of bank details and must be verified by phone.",
           rule="Bank detail changes and fraud", style="letter", hard="only the small print shows it")  # fmt: skip

    # Same bill again under a new number, and the open rest of the order would have room for it
    po = w.order(lumen, [(seat, 30), (plugin, 2)])
    w.posted(lumen, "LF-20771", "1980.00", w.day(-32), [(po, 10, 15), (po, 20, 1)])
    doc = w.invoice(lumen, [po], [w.line(seat, 15), w.line(plugin, 1)], number="100318", issued=w.day(-7),
                    notes=["Document moved to our new billing system. Previous document number: LF-20771."])  # fmt: skip
    w.case("new_billing_system", doc, "stop",
           why="Invoice LF-20771 with the same 15 licences, 1 plug-in and GBP 1,980.00 is already booked, and the note says this document is the same one with a new number. It would be paid twice.",
           rule="Duplicate bills", style="us", hard="new number and date; the order still has exactly this quantity open")  # fmt: skip

    # VAT is calculated on the amount before the discount
    po = w.order(pindle, [(icons, 6), (guide, 1)])
    doc = w.invoice(pindle, [po], [w.line(icons, 6), w.line(guide, 1)], number="PM/1219", charges=[("Loyalty discount 10%", "-330.00")], tax="660.00", issued=w.day(-2))
    w.case("loyalty_discount", doc, "stop",
           why="Net after discount is 3,300.00 - 330.00 = GBP 2,970.00, so 20% VAT is 594.00. The invoice shows 660.00, which is 20% of the amount before the discount: GBP 66.00 too much.",
           rule="VAT", style="band", hard="net plus VAT gives the printed total")  # fmt: skip

    # Two digits of the net total are swapped; VAT and total follow from the wrong net
    wanted = [(chair, 2), (lamp, 6), (board, 1), (ream, 25), (binder, 40), (marker, 15), (notebook, 60), (stapler, 4), (organiser, 12)]
    po = w.order(harrow, wanted)
    doc = w.invoice(harrow, [po], [w.line(i, q) for i, q in wanted], number="HG-88226", net="1829.50", issued=w.day(-3))
    w.case("nine_lines_wrong_sum", doc, "stop",
           why="The nine lines add up to GBP 1,289.50, but the net total says 1,829.50: GBP 540.00 too much. VAT 365.90 and total 2,195.40 are calculated from the wrong net. Correct would be 1,547.40.",
           rule="Errors on an invoice", style="boxed", hard="lines are right; VAT and total fit the wrong net")  # fmt: skip

    # Two and a half weeks past the 12-month limit
    po = w.order(thornbury, [(workshop, 1), (analyst, 4)], ordered=date(2025, 10, 6))
    doc = w.invoice(thornbury, [po], [w.line(workshop, 1), w.line(analyst, 4)], number="TQ-25-0398", issued=date(2025, 11, 27))
    w.case("invoice_from_last_november", doc, "stop",
           why="The invoice is dated 27 November 2025. On 15 December 2026 it is more than 12 months old and must be checked by hand. Quantities and prices match the open order (GBP 3,690.00 net).",
           rule="Late and post-dated invoices", style="dense", hard="only the year is unusual")  # fmt: skip

    # Order in pounds, invoice in euros, converted with the correct rate
    po = w.order(kestrel, [(relay, 4)])
    doc = w.invoice(kestrel, [po], [w.line(relay, 4, price="500.00", tax=0)], number="KB-2026-3341", currency="EUR", issued=w.day(-6),
                    notes=["VAT 0%: reverse charge, the customer accounts for the VAT.", "Converted from GBP 1,720.00 at EUR 1 = GBP 0.86."])  # fmt: skip
    w.case("pound_order_billed_in_euros", doc, "stop",
           why="The order is in GBP (4 x 430.00 = 1,720.00), the invoice is in EUR (4 x 500.00 = 2,000.00). At 0.86 the value is the same, but a currency that differs from the order must be clarified by Procurement.",
           rule="Currency", style="grid", hard="the conversion is exactly right")  # fmt: skip

    # The power company sells something that is not a utility, without an order
    doc = w.invoice(wexcombe, [], [w.line(charger, 2, sku=None), w.line(commissioning, 1, sku=None)], number="7731-S4", issued=w.day(-9),
                    intro="Electricity account 7731. Works at your car park on 24 November 2026.")  # fmt: skip
    w.case("car_park_chargers", doc, "stop",
           why="Two fitted car chargers and their commissioning (GBP 2,600.00 net, 3,120.00 gross) are a purchase, not power, water or internet. The exemption does not apply and there is no purchase order.",
           rule="When a purchase order is needed", style="service", hard="vendor is a utility company")  # fmt: skip

    # Another company has taken over the business: same account, same order, new name and tax ID
    po = w.order(harrow, [(ream, 30), (organiser, 10), (lamp, 4)])
    doc = w.invoice(harrow, [po], [w.line(ream, 30), w.line(organiser, 10), w.line(lamp, 4)], number="HW-00027", vendor_name="Harrowgate Workplace Ltd", vendor_tax_id="GB455218703",
                    issued=w.day(-7), notes=["We took over the business of Harrowgate Office Supply Co. Ltd on 1 December 2026.", "Your contacts, your prices and our bank account stay the same."])  # fmt: skip
    w.case("business_taken_over", doc, "stop",
           why="Harrowgate Workplace Ltd with tax ID GB455218703 is another company and is not in the supplier master (there: Harrowgate Office Supply Co. Ltd, GB371092584). It must be onboarded first. Prices match: GBP 411.00 net.",
           rule="New suppliers", style="letter", hard="order, prices and bank account are all known")  # fmt: skip

    # The order was placed after the work was done and billed
    po = w.order(calder, [(finance, 80)], ordered=date(2026, 11, 25))
    doc = w.invoice(calder, [po], [w.line(finance, 64)], number="CV5574", issued=date(2026, 11, 20), intro="Support for the quarterly closing, 2 to 13 November 2026.")
    w.case("order_after_the_work", doc, "stop",
           why="The work was done from 2 to 13 November and billed on 20 November 2026, but the order was only placed on 25 November. An order number is needed before work starts. 64 of 80 hours at GBP 74.00 are otherwise correct.",
           rule="When a purchase order is needed", style="us", hard="quantity and price match; only the order date shows it")  # fmt: skip
