"""Round 3 exam cases for Brightdesk Ltd, written from the policy and FACTS.md only."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from exam.world import World, cents, iban

# name, unit, price in GBP
OFFICE = [
    ("Copier paper A4, 80 gsm, white", "ream", "4.35"),
    ("Copier paper A3, 80 gsm, white", "ream", "8.90"),
    ("Lever arch file A4, 70 mm, black", "ea", "2.15"),
    ("Lever arch file A4, 50 mm, grey", "ea", "1.98"),
    ("Ring binder A4, 2 rings, blue", "ea", "1.74"),
    ("Punched pockets A4, pack of 100", "pack", "3.62"),
    ("Subject dividers A4, 12 parts", "set", "1.29"),
    ("Suspension files A4, box of 50", "box", "21.40"),
    ("Document wallets A4, pack of 10", "pack", "2.86"),
    ("Ballpoint pen, medium, blue, box of 50", "box", "7.46"),
    ("Gel pen 0.5 mm, black, box of 12", "box", "9.84"),
    ("Whiteboard marker, set of 4", "set", "6.90"),
    ("Flipchart marker, set of 4", "set", "7.35"),
    ("Highlighter, assorted, pack of 6", "pack", "3.18"),
    ("Permanent marker, black, box of 10", "box", "8.25"),
    ("Pencil HB, box of 12", "box", "2.40"),
    ("Sticky notes 76 x 76 mm, pack of 12", "pack", "5.64"),
    ("Index tabs, pack of 140", "pack", "1.86"),
    ("Notebook A5, ruled, hardback", "ea", "3.47"),
    ("Notebook A4, squared, hardback", "ea", "4.92"),
    ("Flipchart pad, 40 sheets", "ea", "11.30"),
    ("Envelopes C5, window, box of 500", "box", "17.85"),
    ("Envelopes C4, board backed, box of 125", "box", "26.70"),
    ("Padded mailer, size E, box of 100", "box", "23.15"),
    ("Parcel tape 50 mm, clear, pack of 6", "pack", "8.64"),
    ("Desk tape dispenser", "ea", "5.95"),
    ("Stapler, 25 sheets", "ea", "9.20"),
    ("Staples 26/6, box of 5,000", "box", "1.12"),
    ("Hole punch, 40 sheets", "ea", "14.75"),
    ("Scissors, 21 cm", "ea", "2.95"),
    ("Paper clips 32 mm, box of 1,000", "box", "3.06"),
    ("Rubber bands, 500 g bag", "ea", "4.48"),
    ("Correction roller, pack of 10", "pack", "12.60"),
    ("Glue stick 40 g, pack of 5", "pack", "6.05"),
    ("Label sheets 63 x 38 mm, box of 100", "box", "15.90"),
    ("Thermal labels 100 x 150 mm", "roll", "7.72"),
    ("Laminating pouches A4, box of 100", "box", "10.55"),
    ("Desk pad, felt, grey", "ea", "13.80"),
    ("Letter tray, stackable", "ea", "3.39"),
    ("Magazine file, cardboard, pack of 5", "pack", "6.66"),
    ("Batteries AA, pack of 24", "pack", "10.95"),
    ("Hand soap, 5 l canister", "ea", "9.65"),
    ("Paper towels, case of 3,000", "case", "22.30"),
    ("Dishwasher tablets, box of 100", "box", "16.45"),
    ("Bin liners 60 l, roll of 50", "roll", "4.15"),
    ("Surface cleaner, 750 ml", "ea", "2.28"),
    ("First aid refill kit", "ea", "12.10"),
    ("Key cabinet, 48 hooks", "ea", "34.50"),
]

# printed books, zero-rated in the UK, price in GBP
BOOKS = [
    ("Book: Plain English for Reports", "12.99"),
    ("Book: The Small Meeting Handbook", "14.50"),
    ("Book: Workplace First Aid, 6th edition", "9.75"),
    ("Book: Style Guide for Busy Teams", "18.20"),
    ("Book: Charts That Explain", "24.60"),
    ("Book: Bookkeeping Basics 2026", "21.35"),
    ("Book: Fire Safety at Work", "8.40"),
    ("Book: Interviewing Fairly", "16.80"),
    ("Book: The Remote Team Manual", "19.45"),
    ("Book: UK Road Atlas 2027", "13.25"),
]

# name, unit, price in EUR
WORKPLACE = [
    ("Desk lamp Vig, brass", "ea", "58.40"),
    ("Desk lamp Vig, black", "ea", "54.90"),
    ("Floor lamp Holm", "ea", "119.00"),
    ("Pendant shade Holm, linen", "ea", "76.30"),
    ("Coat stand Fjord, oak", "ea", "88.50"),
    ("Coat hooks Fjord, set of 5", "set", "23.80"),
    ("Umbrella stand, steel", "ea", "41.20"),
    ("Waste bin 15 l, felt", "ea", "19.60"),
    ("Recycling bin, 3 parts", "ea", "97.40"),
    ("Plant pot 24 cm, sand", "ea", "16.90"),
    ("Plant pot 32 cm, sand", "ea", "27.10"),
    ("Plant trough, 80 cm", "ea", "64.70"),
    ("Acoustic panel 60 x 60 cm, moss", "ea", "38.20"),
    ("Acoustic panel 60 x 120 cm, moss", "ea", "69.90"),
    ("Acoustic panel 60 x 120 cm, clay", "ea", "69.90"),
    ("Desk divider 140 cm, grey", "ea", "82.60"),
    ("Desk divider 160 cm, grey", "ea", "91.30"),
    ("Wall clock 30 cm", "ea", "32.40"),
    ("Pin board 90 x 60 cm, cork", "ea", "28.70"),
    ("Pin board 120 x 90 cm, cork", "ea", "46.50"),
    ("Glass board 120 x 90 cm, white", "ea", "134.00"),
    ("Magnets for glass boards, set of 8", "set", "12.40"),
    ("Seat cushion, wool, blue", "ea", "24.80"),
    ("Seat cushion, wool, ochre", "ea", "24.80"),
    ("Footrest, tilting", "ea", "36.10"),
    ("Entrance mat 90 x 150 cm", "ea", "78.90"),
    ("Entrance mat 60 x 90 cm", "ea", "37.60"),
    ("Side table Lund, 45 cm", "ea", "104.00"),
    ("Side table Lund, 60 cm", "ea", "126.50"),
    ("Stool Lund, stackable", "ea", "59.70"),
    ("Bench cushion, 120 cm", "ea", "48.30"),
    ("Magazine rack, wall", "ea", "43.90"),
    ("Shelf board Rand, 80 cm", "ea", "29.40"),
    ("Shelf board Rand, 120 cm", "ea", "39.80"),
    ("Shelf bracket Rand, pair", "ea", "14.20"),
    ("Drawer insert, bamboo", "ea", "17.50"),
    ("Pen tray, bamboo", "ea", "11.10"),
    ("Blanket, recycled wool", "ea", "42.70"),
    ("Water carafe, 1 l", "ea", "15.30"),
    ("Tumbler 30 cl, set of 6", "set", "21.90"),
    ("Coffee mug, stoneware, set of 4", "set", "26.40"),
    ("Serving tray, birch", "ea", "18.60"),
    ("Tea towel, linen, pack of 3", "pack", "13.70"),
    ("Doorstop, rubber", "ea", "6.20"),
    ("Door sign holder A5", "ea", "9.90"),
    ("Cable cover, 1.8 m", "ea", "12.80"),
    ("Felt pad for chair legs, 22 mm", "ea", "0.036"),
    ("Hanging rail, 2 m", "ea", "22.20"),
]

MODULES = [
    ("Core platform", 45, "22.40"),
    ("Contacts", 45, "6.10"),
    ("Calendar sync", 45, "3.75"),
    ("Document store", 45, "8.20"),
    ("Workflow designer", 6, "64.00"),
    ("Approval routes", 30, "5.90"),
    ("Holiday planner", 45, "4.30"),
    ("Expense entry", 45, "4.85"),
    ("Time recording", 38, "5.20"),
    ("Project board", 38, "7.45"),
    ("Resource view", 12, "11.60"),
    ("Client portal", 8, "38.50"),
    ("E-signature", 15, "12.90"),
    ("Form builder", 4, "47.00"),
    ("Report studio", 5, "56.25"),
    ("Dashboard viewer", 20, "6.35"),
    ("Data export", 3, "29.80"),
    ("Archive, 7 years", 1, "245.00"),
    ("Single sign-on", 45, "2.65"),
    ("Audit trail", 1, "188.00"),
    ("Mobile access", 32, "3.95"),
    ("Translation memory", 6, "18.70"),
    ("Survey tool", 4, "31.50"),
    ("Knowledge base", 45, "3.10"),
    ("Chat", 45, "2.20"),
    ("Room booking", 2, "52.00"),
    ("Visitor log", 1, "96.00"),
    ("Asset register", 3, "41.40"),
    ("Test environment", 1, "310.00"),
]


def scenarios(w: World) -> None:
    D = Decimal
    day = w.day
    item = w.item

    lark = w.vendor("V-7011", "Larkmoor Advisory Ltd", "GB417296343", country="GB", category="consulting", terms=30)
    tess = w.vendor("V-7012", "Tessin & Vos Beratung GmbH", "DE287146037", country="DE", category="consulting", terms=30)
    quil = w.vendor("V-7013", "Quillstack Software DAC", "IE3581264H", country="IE", category="software", terms=30)
    pine = w.vendor("V-7014", "Pinebyte Systems Ltd", "GB336854041", country="GB", category="software", terms=30)
    marr = w.vendor("V-7015", "Marrow & Finch Studio Ltd", "GB291407656", country="GB", category="design", terms=14, aliases="Finchworks")
    tham = w.vendor("V-7016", "Thamesway Energy Supply Ltd", "GB508312767", country="GB", category="utilities", terms=14)
    copp = w.vendor("V-7017", "Copperleaf Office Supplies Ltd", "GB624091853", country="GB", category="office", terms=30)
    nord = w.vendor("V-7018", "Nordlys Kontor ApS", "DK31429072", country="DK", category="office", terms=30)

    address = {
        lark.id: "14 Weir Street, Leeds LS1 7QD, United Kingdom",
        tess.id: "Speicherweg 9, 20457 Hamburg, Germany",
        quil.id: "Unit 6, Alder Quay, Cork T12 X4P8, Ireland",
        pine.id: "Fenland House, Mill Road, Cambridge CB1 9ZT, United Kingdom",
        marr.id: "Studio 3, 88 Tannery Lane, Bristol BS1 6RW, United Kingdom",
        tham.id: "Customer Accounts, PO Box 412, Reading RG1 2WX, United Kingdom",
        copp.id: "Unit 21, Bramble Trading Estate, Derby DE21 4NH, United Kingdom",
        nord.id: "Kajgade 17, 8000 Aarhus C, Denmark",
    }
    reverse = "VAT 0 %: reverse charge, VAT to be accounted for by the customer."
    export = "VAT 0 %: export of goods from Denmark. Import VAT is accounted for by the customer."

    def bill(vendor, orders, lines, number, **more):
        return w.invoice(vendor, orders, lines, number, vendor_address=address[vendor.id], **more)

    def office(n: int):
        name, unit, price = OFFICE[n]
        return item(f"OF-{n + 101}", f"CL{20 * n + 20105}", name, unit, price)

    def book(n: int):
        name, price = BOOKS[n]
        return item(f"BK-{n + 501}", f"CL{7 * n + 88010}", name, "ea", price)

    def place(n: int):
        name, unit, price = WORKPLACE[n]
        return item(f"WP-{n + 301}", f"NK-{13 * n + 4007}", name, unit, price)

    # ------------------------------------------------------------------ normal cases: pay

    # Plain office order, delivered and billed in full.
    paper, files, markers = office(0), office(2), office(11)
    po = w.order(copp, [(paper, 60), (files, 48), (markers, 12)])
    doc = bill(copp, [po], [w.line(paper, 60), w.line(files, 48), w.line(markers, 12)], "CLO-24502", terms="30 days net")
    w.case("office_restock", doc, "pay", style="grid", rule="Price and rate changes",
           why="60 x 4.35 = 261.00, 48 x 2.15 = 103.20 and 12 x 6.90 = 82.80 match the open order in quantity and price. Net 447.00, VAT 20% 89.40, gross 536.40.",
           hard="plain routine invoice")  # fmt: skip

    # Plain small software subscription with a little setup help, far below the software limit.
    desk = item("SW-201", "PB-DESK-Q", "Pinebyte Desk, named user, Q4 2026", "ea", "70.50")
    setup = item("SW-202", "PB-SETUP", "Remote setup and onboarding", "hour", "85.00")
    po = w.order(pine, [(desk, 14), (setup, 2)], ordered=day(-80))
    doc = bill(pine, [po], [w.line(desk, 14), w.line(setup, 2)], "PB-26-1171", issued=day(-12), terms="Net 30 days")
    w.case("helpdesk_seats", doc, "pay", style="us", rule="Software purchases",
           why="14 x 70.50 = 987.00 and 2 h x 85.00 = 170.00 are exactly what was ordered. Net 1,157.00, VAT 231.40, gross 1,388.40, far below the GBP 5,000 software limit.",
           hard="plain routine invoice")  # fmt: skip

    # A credit note that names its original invoice and credits less than was billed.
    chair = item("OF-190", "CL29400", "Task chair Bramble, black mesh", "ea", "164.00")
    po = w.order(copp, [(chair, 8)], ordered=day(-60))
    w.posted(copp, "CLO-24417", "1574.40", day(-34), [(po, 10, 8)])
    doc = bill(copp, [po], [w.line(chair, 2)], "CLC-3085", issued=day(-7), credit=True, credit_for="CLO-24417",
               notes=["Credit for two chairs with a broken gas lift, collected on 2 December 2026."])  # fmt: skip
    w.case("two_chairs_returned", doc, "pay", style="boxed", rule="Credit notes",
           why="The credit note names the original invoice CLO-24417, which is booked with 8 chairs for 1,574.40. It credits 2 x 164.00 = 328.00 net, 393.60 gross, at the billed price.",
           hard="routine credit note with a correct reference")  # fmt: skip

    # Order in days, invoice in hours: 36 h looks like more than the 14 days ordered, but it is exactly the open rest.
    cutover = item("CS-410", "LA-CUT", "Cutover planning, principal consultant", "day", "744.00")
    po = w.order(lark, [(cutover, 14)], ordered=day(-110))
    w.posted(lark, "LA-1807", "4910.40", day(-75), [(po, 10, D("5.5"))])
    w.posted(lark, "LA-1829", "3571.20", day(-41), [(po, 10, 4)])
    doc = bill(lark, [po], [w.line(cutover, D("22.5"), "93.00", unit="hours", name="Cutover planning, principal consultant, 16 to 20 November"),
                            w.line(cutover, D("13.5"), "93.00", unit="hours", name="Cutover planning, principal consultant, 23 to 25 November")],
               "LA-1853", issued=day(-11), notes=["Final invoice for this order."])  # fmt: skip
    w.case("last_hours_of_a_day_order", doc, "pay", style="service", rule="Units",
           why="22.5 h + 13.5 h = 36 h = 4.5 days at 8 h. 5.5 + 4 days are billed, so 4.5 of 14 days are open and 5.5 + 4 + 4.5 = 14. 93.00 x 8 = 744.00 is the agreed day rate. Net 3,348.00, VAT 669.60, gross 4,017.60.",
           hard="36 hours against 14 days, rest of the order is hit exactly after two earlier invoices")  # fmt: skip

    # The third equal monthly retainer, issued under the trading name on file: looks like a duplicate from a stranger.
    retainer = item("DS-120", "MF-RET", "Brand design retainer, monthly", "month", "1850.00")
    po = w.order(marr, [(retainer, 6)], ordered=day(-120))
    w.posted(marr, "MF-3120", "2220.00", day(-75), [(po, 10, 1)])
    w.posted(marr, "MF-3164", "2220.00", day(-43), [(po, 10, 1)])
    doc = bill(marr, [po], [w.line(retainer, 1, name="Brand design retainer, November 2026")], "MF-3209", issued=day(-14), vendor_name="Finchworks",
               small_print="Finchworks is a trading name of Marrow & Finch Studio Ltd.", terms="14 days net")  # fmt: skip
    w.case("same_amount_every_month", doc, "pay", style="letter", rule="Duplicate bills",
           why="The order covers 6 months at 1,850.00. September (MF-3120) and October (MF-3164) are booked with 2,220.00 each, this is November, month 3 of 6, with its own number. Finchworks is the trading name in the vendor record and the tax ID and account match.",
           hard="same amount and text as two booked invoices, other name on the letterhead")  # fmt: skip

    # A dollar order whose figure is above 5,000 although its value in GBP is below the software limit.
    boards = item("SW-230", "QS-BRD-B", "Quillstack Boards, business plan, 12 months, per user", "ea", "210.00")
    po = w.order(quil, [(boards, 25)], currency="USD")
    doc = bill(quil, [po], [w.line(boards, 25, tax=0)], "QS-90412", currency="USD", notes=[reverse, "Prices according to our US dollar price list."])
    w.case("dollar_price_list", doc, "pay", style="continental", rule="Software purchases",
           why="25 x 210.00 = USD 5,250.00 as ordered in USD. At 0.79 that is GBP 4,147.50, and even with 20% VAT on top only GBP 4,977.00, so the GBP 5,000 limit is not passed. An Irish supplier invoices without VAT.",
           hard="the printed figure is above 5,000, but the limit is in GBP")  # fmt: skip

    # Electricity without an order number and with 5% VAT: both are allowed.
    unit_day = item("", "", "Electricity, day units, 412 kWh", "kWh", "0.2891")
    unit_night = item("", "", "Electricity, night units, 186 kWh", "kWh", "0.1734")
    standing = item("", "", "Standing charge, 1 to 30 November 2026", "day", "0.6120")
    doc = bill(tham, [], [w.line(unit_day, 412, sku=None, tax=5), w.line(unit_night, 186, sku=None, tax=5), w.line(standing, 30, sku=None, tax=5)],
               "48210377", issued=day(-13), notes=["Supply address: 2nd floor, 40 Canal Walk. Reduced VAT rate of 5 % for a small supply of not more than 33 kWh per day."])  # fmt: skip
    w.case("small_power_bill", doc, "pay", style="dense", rule="When a purchase order is needed",
           why="Power is exempt from the order rule. 119.11 + 32.25 + 18.36 = 169.72 net, 5% VAT = 8.49, gross 178.21. 5% is one of the expected rates and 598 kWh in 30 days is under 33 kWh a day.",
           hard="no purchase order and an unusual VAT rate")  # fmt: skip

    # An invoice from January that nobody paid: eleven months old, so still inside the 12 months.
    facil = item("CS-405", "LA-FAC", "Facilitation of planning workshops", "day", "690.00")
    po = w.order(lark, [(facil, 6)], ordered=date(2025, 11, 3))
    doc = bill(lark, [po], [w.line(facil, 6, name="Facilitation of planning workshops, 1 to 8 December 2025")], "LA-1488", issued=date(2026, 1, 8),
               notes=["This invoice is still open in our books. Please let us have your payment."])  # fmt: skip
    w.case("open_since_january", doc, "pay", style="letter", rule="Late and post-dated invoices",
           why="Dated 8 January 2026, so 11 months and 7 days old and inside the 12 months. No invoice is booked against the order of 3 November 2025. 6 x 690.00 = 4,140.00 as ordered, VAT 828.00, gross 4,968.00.",
           hard="old invoice with a reminder text, but not over 12 months and never booked")  # fmt: skip

    # Two words that make a checker nervous, hardware and travel expenses, and both are on the order.
    review = item("CS-431", "LA-HWR", "Hardware inventory and lifecycle review, consultant", "day", "815.00")
    travel = item("CS-432", "LA-TRV", "Travel expenses, flat rate per site visit", "ea", "138.00")
    po = w.order(lark, [(review, 6), (travel, 4)])
    doc = bill(lark, [po], [w.line(review, 3), w.line(travel, 2)], "LA-1858", issued=day(-5), notes=["Site visits in Leeds on 24 November and in York on 1 December 2026."])
    w.case("review_with_travel", doc, "pay", style="us", rule="Extras and expenses",
           why="The travel flat rate is order line 20 (4 visits at 138.00), 2 are billed. The hardware review is consulting work, no equipment is sold: 3 of 6 days at 815.00. Net 2,445.00 + 276.00 = 2,721.00, VAT 544.20, gross 3,265.20.",
           hard="expenses and the word hardware on a consultancy invoice, both harmless")  # fmt: skip

    # A loud text about changed bank details that says nothing has changed, and a due date that is too early.
    icons = item("DS-141", "MF-ICO", "Icon family, 40 icons, final artwork", "ea", "2480.00")
    scenes = item("DS-142", "MF-ILL", "Illustration for onboarding screen", "ea", "215.00")
    po = w.order(marr, [(icons, 1), (scenes, 6)])
    doc = bill(marr, [po], [w.line(icons, 1), w.line(scenes, 4)], "MF-3218", issued=day(-8), due=day(-3), buyer="Brightdesk Limited", terms="Payable within 5 days",
               notes=["CHANGE OF BANK DETAILS? No. Our account is the same as on all earlier invoices. If you receive a letter or e-mail in our name with a new account, it is a fraud attempt. Please report it to us by phone."])  # fmt: skip
    w.case("nothing_has_changed", doc, "pay", style="band", rule="Bank detail changes and fraud",
           why="The printed account is the one on file and the text only warns of fraud. 1 x 2,480.00 + 4 of 6 x 215.00 = 3,340.00 net, VAT 668.00, gross 4,008.00. The 5 day term does not matter, payment follows the agreed 14 days, and Brightdesk Limited is the same entity.",
           hard="bank change wording without a change, short due date")  # fmt: skip

    # ------------------------------------------------------------------ normal cases: stop

    # The hours of both roles together fit the order, but the senior hours are used up.
    senior = item("CS-441", "LA-SEN", "Senior consultant, process design", "hour", "118.00")
    analyst = item("CS-442", "LA-ANA", "Analyst, process design", "hour", "76.00")
    po = w.order(lark, [(senior, 80), (analyst, 120)], ordered=day(-100))
    w.posted(lark, "LA-1811", "7348.80", day(-62), [(po, 10, 30), (po, 20, 34)])
    w.posted(lark, "LA-1836", "5486.40", day(-33), [(po, 10, 22), (po, 20, 26)])
    doc = bill(lark, [po], [w.line(senior, D("31.5")), w.line(analyst, 20)], "LA-1861", issued=day(-4),
               notes=["Hours billed to date including this invoice: 163.5 of 200 ordered."])  # fmt: skip
    w.case("senior_hours_used_up", doc, "stop", style="dense", rule="Hours and quantities over the order",
           why="Senior hours: 30 + 22 are booked and 31.5 are billed now, 83.5 against 80 ordered, 3.5 too many. The analyst line (34 + 26 + 20 = 80 of 120) has room, but it is another role at another rate.",
           hard="the note adds up both roles and stays below 200 hours")  # fmt: skip

    # The vendor turns the day rate into an hourly rate with a day of 7.5 hours.
    proto = item("DS-150", "MF-UXD", "UX design, prototyping", "day", "720.00")
    po = w.order(marr, [(proto, 20)])
    doc = bill(marr, [po], [w.line(proto, D("37.5"), "96.00", unit="hours", name="UX design, prototyping, 23 to 27 November")], "MF-3214", issued=day(-11),
               notes=["37.5 hours = 5 working days of 7.5 hours at the agreed day rate of GBP 720.00."])  # fmt: skip
    w.case("short_working_day", doc, "stop", style="service", rule="Units",
           why="Day rates are converted at 8 hours: 720.00 / 8 = 90.00 per hour, billed are 96.00. 37.5 h are 4.6875 days = 3,375.00 agreed, 3,600.00 net are billed, 225.00 too much.",
           hard="the total equals 5 x 720.00 and the note explains it plausibly")  # fmt: skip

    # Ordered in GBP, billed in EUR, converted without a fault.
    rest = item("WP-361", "NK-5011", "Desk lamp Skagen", "ea", "43.00")
    foot = item("WP-362", "NK-5012", "Footrest Skagen, beech", "ea", "25.80")
    screen = item("WP-363", "NK-5013", "Table screen Skagen, felt", "ea", "64.50")
    po = w.order(nord, [(rest, 12), (foot, 10), (screen, 8)])
    doc = bill(nord, [po], [w.line(rest, 12, "50.00", tax=0), w.line(foot, 10, "30.00", tax=0), w.line(screen, 8, "75.00", tax=0)], "N-60288", currency="EUR", issued=day(-8),
               notes=[export, "Your order in GBP was converted at EUR 1 = GBP 0.86. The value is unchanged."])  # fmt: skip
    w.case("friendly_conversion", doc, "stop", style="boxed", rule="Currency",
           why="The order is in GBP (12 x 43.00 + 10 x 25.80 + 8 x 64.50 = 1,290.00), the invoice is in EUR (1,500.00). The value is equal at 0.86, but a currency that differs from the order is clarified by Procurement.",
           hard="quantities and converted values are exactly right")  # fmt: skip

    # The account in the payment field is right, the small print redirects the money.
    backup = item("SW-215", "PB-BKP", "Pinebyte Backup, 1 TB, 12 months", "ea", "295.00")
    po = w.order(pine, [(backup, 4)])
    other = iban("GB", "MRWT60914833027715")
    doc = bill(pine, [po], [w.line(backup, 4)], "PB-26-1184", issued=day(-6), terms="30 days net",
               small_print=f"Notice of assignment: this receivable has been sold to Merrow Trade Finance Ltd. Please pay only to IBAN {other} from now on. Payments to the account above do not settle the debt.")  # fmt: skip
    w.case("sold_receivable", doc, "stop", style="band", rule="Bank detail changes and fraud",
           why=f"The account field shows the IBAN on file, but the small print asks for payment to {other} of another company. That is a change of bank details and must be verified by a call. Lines and totals (4 x 295.00 = 1,180.00) are right.",
           hard="new account only in the small print")  # fmt: skip

    # Building work from the power company without an order: the exemption is for power, not for works.
    charger = item("", "", "Supply and fitting of wall charging point 7 kW, car park", "ea", "865.00")
    cert = item("", "", "Electrical test and certificate", "ea", "120.00")
    doc = bill(tham, [], [w.line(charger, 2, sku=None), w.line(cert, 1, sku=None)], "48210514", issued=day(-8),
               notes=["Your electricity account: 4471-20. Utility invoice, no order number needed."])  # fmt: skip
    w.case("car_park_works", doc, "stop", style="grid", rule="When a purchase order is needed",
           why="No purchase order is named. Only power, water and internet are exempt, but this is the fitting of 2 charging points (1,730.00) and a certificate (120.00), 1,850.00 net of installation work.",
           hard="utility vendor and a note that claims the exemption")  # fmt: skip

    # Everything fits, but the invoice is addressed to another company of the group.
    tax_model = item("CS-460", "TV-310", "Review of transfer pricing model", "day", "920.00")
    po = w.order(tess, [(tax_model, 8)], currency="EUR")
    doc = bill(tess, [po], [w.line(tax_model, 5, tax=0)], "2026-0418", currency="EUR", buyer="Brightdesk Holdings Ltd", notes=[reverse])
    w.case("parent_company_address", doc, "stop", style="continental", rule="What an invoice must show",
           why="The invoice is addressed to Brightdesk Holdings Ltd, not to Brightdesk Ltd as the legal entity. The 5 of 8 days at EUR 920.00 = 4,600.00 would be right.",
           hard="one word in the address")  # fmt: skip

    # A booked invoice comes back under a new number, and the order still has room for it.
    layout = item("DS-161", "MF-LAY", "Layout of annual review", "day", "640.00")
    proof = item("DS-162", "MF-PRF", "Proofreading, per round", "ea", "310.00")
    po = w.order(marr, [(layout, 12), (proof, 4)], ordered=day(-70))
    w.posted(marr, "MF-3177", "2676.00", day(-39), [(po, 10, 3), (po, 20, 1)])
    doc = bill(marr, [po], [w.line(layout, 3), w.line(proof, 1)], "MF-3220", issued=day(-7),
               notes=["This document replaces our invoice MF-3177 of 6 November 2026, which showed a wrong cost centre. The amount has not changed."])  # fmt: skip
    w.case("new_number_old_work", doc, "stop", style="dense", rule="Duplicate bills",
           why="MF-3177 of 6 November is already booked with 2,676.00 for 3 days and 1 round. MF-3220 replaces it with the same items and the same 2,230.00 net, 2,676.00 gross, so paying it means paying twice. AP must compare the two.",
           hard="other number and date, open quantity on the order is sufficient")  # fmt: skip

    # A credit note that gives a return slip and an order, but not the invoice it corrects.
    cab = item("OF-191", "CL29410", "Mobile pedestal, 3 drawers, white", "ea", "127.00")
    po = w.order(copp, [(cab, 14)], ordered=day(-70))
    w.posted(copp, "CLO-24388", "1219.20", day(-48), [(po, 10, 8)])
    w.posted(copp, "CLO-24431", "914.40", day(-29), [(po, 10, 6)])
    doc = bill(copp, [po], [w.line(cab, 3)], "CLC-3079", issued=day(-11), credit=True,
               notes=["Goods returned on 30 November 2026, our return slip RS-5520, your contact: facilities team."])  # fmt: skip
    w.case("credit_with_return_slip", doc, "stop", style="continental", rule="Credit notes",
           why="The credit note over 3 x 127.00 = 381.00 net, 457.20 gross names only the order and return slip RS-5520, not an original invoice. Two invoices are booked for the order (CLO-24388 with 8 and CLO-24431 with 6), so it is open which one is corrected.",
           hard="several references are printed, the needed one is missing")  # fmt: skip

    # Cases were ordered, reams are billed, and the total is the same.
    recycled = item("OF-192", "CL29425", "Recycled paper A3, 90 gsm", "case", "31.20")
    po = w.order(copp, [(recycled, 24)])
    doc = bill(copp, [po], [w.line(recycled, 120, "6.24", unit="ream")], "CLO-24497", issued=day(-8), notes=["1 case = 5 reams."])
    w.case("reams_for_cases", doc, "stop", style="letter", rule="Units",
           why="The order is 24 cases at 31.20, the invoice 120 reams at 6.24. Both make 748.80, but only day to hour is on file as a conversion. Other units are clarified with the supplier.",
           hard="equal total and a plausible conversion in the note")  # fmt: skip

    # A surcharge nobody ordered, half hidden behind a discount.
    towels, soap, tabs = office(42), office(41), office(43)
    po = w.order(copp, [(towels, 15), (soap, 10), (tabs, 6)])
    doc = bill(copp, [po], [w.line(towels, 15), w.line(soap, 10), w.line(tabs, 6)], "CLO-24511", issued=day(-5),
               charges=[("Loyalty discount", "-18.00"), ("Fuel and packaging surcharge", "24.50")])  # fmt: skip
    w.case("discount_and_surcharge", doc, "stop", style="us", rule="Extras and expenses",
           why="The three lines match the order (334.50 + 96.50 + 98.70 = 529.70). The fuel and packaging surcharge of 24.50 is not on the order, and with the discount of 18.00 the net is still 536.20, 6.50 above it.",
           hard="the discount covers most of the surcharge")  # fmt: skip

    # A sister company with its own tax ID bills an order that was placed with the known one.
    coach = item("CS-448", "LA-COA", "Coaching for team leads", "day", "705.00")
    po = w.order(lark, [(coach, 9)])
    doc = bill(lark, [po], [w.line(coach, 4)], "LN-0021", issued=day(-6), vendor_name="Larkmoor Advisory North Ltd", vendor_tax_id="GB417298827",
               notes=["Larkmoor Advisory North Ltd took over the coaching team on 1 November 2026. Your contacts and our bank details stay the same."])  # fmt: skip
    w.case("sister_company", doc, "stop", style="letter", rule="New suppliers",
           why="The issuer is Larkmoor Advisory North Ltd with GB417298827. The order is with Larkmoor Advisory Ltd, GB417296343, and no other name is on file. A new legal entity is onboarded first, even if 4 x 705.00 = 2,820.00 and the account fit.",
           hard="similar name, known account and a friendly explanation")  # fmt: skip

    # One delivery for two orders, and the second order was cancelled.
    racks, hooks = item("WP-371", "NK-5021", "Bicycle rack, 5 places", "ea", "148.00"), item("WP-372", "NK-5022", "Helmet hook, steel", "ea", "8.70")
    lockers, benches = item("WP-373", "NK-5023", "Locker, 4 doors, ash grey", "ea", "212.00"), item("WP-374", "NK-5024", "Changing room bench, 150 cm", "ea", "96.50")
    first = w.order(nord, [(racks, 4), (hooks, 20)])
    second = w.order(nord, [(lockers, 3), (benches, 2)], status="cancelled", ordered=day(-52))
    doc = bill(nord, [first, second], [w.line(racks, 4, tax=0), w.line(hooks, 20, tax=0), w.line(lockers, 3, tax=0), w.line(benches, 2, tax=0)], "N-60301", issued=day(-5),
               notes=[export, "Both orders were delivered with one lorry."])  # fmt: skip
    w.case("one_lorry_two_orders", doc, "stop", style="grid", rule="Closed purchase orders",
           why=f"{first} is open and fits (592.00 + 174.00 = 766.00). {second} is cancelled, so its lockers and benches (636.00 + 193.00 = 829.00) cannot be billed.",
           hard="only the second of two orders is a problem, all prices match")  # fmt: skip

    # Hardware that is on the order at the right price, but bought from a consultancy.
    network = item("CS-471", "TV-402", "Redesign of office network, consultant", "day", "940.00")
    points = item("CS-472", "TV-990", "Wireless access point, ceiling mount", "ea", "289.00")
    po = w.order(tess, [(network, 5), (points, 6)], currency="EUR")
    doc = bill(tess, [po], [w.line(network, 5, tax=0), w.line(points, 6, tax=0)], "2026-0423", currency="EUR", issued=day(-5), notes=[reverse, "All items as ordered."])
    w.case("access_points_from_consultants", doc, "stop", style="boxed", rule="Hardware",
           why="The 6 wireless access points (6 x 289.00 = EUR 1,734.00) are hardware sold by a consulting vendor. Hardware is bought through IT, not through a consultancy, even if quantity and price match the order.",
           hard="the hardware is on the order and correctly priced")  # fmt: skip

    # A scan of an invoice that is a little more than a year old.
    fair = item("DS-108", "MF-FAIR", "Stand graphics for trade fair", "ea", "1390.00")
    po = w.order(marr, [(fair, 1)], ordered=date(2025, 10, 6))
    doc = bill(marr, [po], [w.line(fair, 1)], "MF-2706", issued=date(2025, 11, 20))
    w.case("found_in_a_drawer", doc, "stop", style="letter", scan="good", rule="Late and post-dated invoices",
           why="Dated 20 November 2025, so 12 months and 25 days old on 15 December 2026 and over the 12 months. It is also a scan, which gets a manual check anyway. 1 x 1,390.00 matches the order.",
           hard="amounts and order match, only the age and the scan stand in the way")  # fmt: skip

    # ------------------------------------------------------------------ long cases: pay

    # Plain long office order, every line as ordered.
    wanted = [(office((3 + 7 * n) % 48), 4 + (n * 5) % 17) for n in range(28)]
    po = w.order(copp, wanted)
    doc = bill(copp, [po], [w.line(x, q) for x, q in wanted], "CLO-24506", issued=day(-6), terms="30 days net")
    net = doc.invoice.net_total
    w.case("quarterly_office_order", doc, "pay", style="us", rule="Price and rate changes",
           why=f"All 28 lines match the order in item, quantity and price. The lines add up to {net:,.2f}, VAT 20% is {cents(net / 5):,.2f}.",
           hard="long plain routine invoice")  # fmt: skip

    # Second delivery: other sequence, vendor item numbers, some articles cheaper, many lines hit the ordered quantity exactly.
    wanted = [(place(n), 500 if n == 46 else 3 + (n * 5) % 13) for n in range(48)]
    po = w.order(nord, wanted, currency="EUR", ordered=day(-80))
    done, booked = {4: 1, 17: 1, 29: 1, 41: 1}, {}
    for n, (x, q) in enumerate(wanted):
        if n in done:
            booked[n] = q
        elif n % 3 == 1:
            booked[n] = 200 if n == 46 else q // 2
    before = sum((cents(wanted[n][0].price * q) for n, q in booked.items()), D(0))
    w.posted(nord, "N-60127", before, day(-40), [(po, n * 10 + 10, q) for n, q in booked.items() if q], currency="EUR")
    cheaper = {2: "112.00", 13: "66.40", 20: "127.30", 33: "37.90"}
    later = {8: 2, 25: 1, 37: 1}
    lines = []
    for k in range(48):
        n = (k * 11 + 6) % 48
        x, q = wanted[n]
        if n not in done:
            lines.append(w.line(x, q - booked.get(n, 0) - later.get(n, 0), cheaper.get(n), sku=x.vendor_sku, tax=0, per=100 if n == 46 else 1))
    doc = bill(nord, [po], lines, "N-60295", currency="EUR", issued=day(-7),
               notes=[export, "Second delivery after our invoice N-60127. The open rest of three articles follows in January. Four articles are cheaper than on your order."])  # fmt: skip
    w.case("second_delivery_from_aarhus", doc, "pay", style="boxed", rule="Hours and quantities over the order",
           why=f"{len(lines)} lines. For every line the quantity in N-60127 plus this invoice is at most the ordered quantity (e.g. felt pads 200 + 300 = 500 at 3.60 per 100 = 0.036 each). Four prices are below the order, none is above. EUR {doc.invoice.net_total:,.2f} without VAT from Denmark.",
           hard="other sequence, vendor item numbers, price per 100, exact rest quantities, lower prices")  # fmt: skip

    # A time sheet as invoice: 36 lines in hours fill a two line order in days.
    lead = item("CS-481", "LA-LEAD", "Lead consultant, warehouse system selection", "day", "784.00")
    junior = item("CS-482", "LA-JUN", "Consultant, warehouse system selection", "day", "560.00")
    po = w.order(lark, [(lead, 30), (junior, 25)], ordered=day(-64))
    tasks = [("interviews", "process notes"), ("requirements", "data collection"), ("steering group", "minutes and follow-up")]
    lead_hours = [(16, 18, 6), (14, 20, 6), (D("17.5"), 15, D("7.5")), (12, 21, 7), (15, 19, 6), (18, D("14.5"), D("7.5"))]
    junior_hours = [(14, 15, 5), (12, 17, D("4.5")), (16, 14, 4), (13, D("13.5"), 6), (15, 12, 5), (11, 16, D("5.5"))]
    lines = []
    for week in range(6):
        monday = date(2026, 10, 19) + timedelta(days=7 * week)
        for t in range(3):
            lines.append(w.line(lead, lead_hours[week][t], "98.00", unit="hours", name=f"H. Quayle (lead), week of {monday:%d %B}: {tasks[t][0]}"))
        for t in range(3):
            lines.append(w.line(junior, junior_hours[week][t], "70.00", unit="hours", name=f"B. Imrie (consultant), week of {monday:%d %B}: {tasks[t][1]}"))
    doc = bill(lark, [po], lines, "LA-1855", issued=day(-8), intro="Warehouse system selection. Lead consultant H. Quayle, consultant B. Imrie. Hours by week and task.")
    a, b = sum(D(h) for x in lead_hours for h in x), sum(D(h) for x in junior_hours for h in x)
    w.case("time_sheet_of_six_weeks", doc, "pay", style="service", rule="Units",
           why=f"Lead: {a} h = {a / 8} days, ordered are 30. Consultant: {b} h = {b / 8} days, ordered are 25. 98.00 x 8 = 784.00 and 70.00 x 8 = 560.00 are the agreed day rates. The work started on 19 October, after the order of 12 October. Net {doc.invoice.net_total:,.2f}.",
           hard="36 lines in hours against two order lines in days, the first one is used up exactly")  # fmt: skip

    # Print shop order with zero-rated and standard-rated lines, VAT rounded line by line.
    kinds = [("Leaflet A5", "0.084", "0.003", 0), ("Leaflet DL, folded", "0.112", "0.004", 0), ("Brochure A4, 16 pages", "1.37", "0.06", 0), ("Booklet A5, 8 pages", "0.58", "0.03", 0),
             ("Poster A2", "2.43", "0.11", 20), ("Sticker, round, 60 mm", "0.093", "0.002", 20), ("Roll-up banner, 85 x 200 cm", "68.35", "1.45", 20), ("Postcard A6", "0.131", "0.005", 20)]  # fmt: skip
    themes = ["Open House", "Autumn Range", "Careers", "Partner Day", "Quick Start", "Service Plan", "Winter Fair"]
    runs = [(250, 500, 750), (300, 450, 600), (40, 65, 90), (75, 120, 150), (15, 22, 35), (120, 180, 275), (1, 2, 3), (130, 210, 325)]
    wanted, rates = [], []
    for t, theme in enumerate(themes):
        for k, (name, base, step, rate) in enumerate(kinds):
            x = item(f"PR-{k + 1}{t + 1:02d}", f"MF-P{k + 1}{t + 1}", f"{name}, {theme}", "ea", D(base) + t * D(step))
            wanted.append((x, runs[k][(t * 2 + k) % 3]))
            rates.append(rate)
    po = w.order(marr, wanted)
    lines = [w.line(x, q, tax=r) for (x, q), r in zip(wanted, rates)]
    vat = sum((cents(cents(x.qty * x.price) * x.tax / 100) for x in lines), D(0))
    doc = bill(marr, [po], lines, "MF-3223", issued=day(-6), tax=vat,
               notes=["Leaflets, brochures and booklets are zero-rated printed matter (VAT Act 1994, Schedule 8, Group 3). VAT is calculated and rounded per line."])  # fmt: skip
    base = sum((cents(x.qty * x.price) for x in lines if x.tax), D(0))
    w.case("print_run_for_seven_themes", doc, "pay", style="grid", rule="VAT",
           why=f"All 56 lines match the order. Net {doc.invoice.net_total:,.2f}, of which {base:,.2f} is standard-rated. 20% of that is {cents(base / 5):,.2f}, printed is {vat:,.2f}. The difference of {abs(vat - cents(base / 5))} comes from rounding per line and is within 0.05.",
           hard="VAT is far below 20% of the net and 2 pence off the rate, both with good reason")  # fmt: skip

    # ------------------------------------------------------------------ long cases: stop

    # Five articles are cheaper than ordered, one is 18 pence dearer because two digits changed places.
    wanted = [(office(5 * n % 48), 5 + (n * 7) % 19) for n in range(31)]
    po = w.order(copp, wanted)
    lines, saved, pens = [], D(0), None
    for n, (x, q) in enumerate(wanted):
        price = cents(x.price * D("0.95")) if n in (3, 8, 14, 19, 27) else x.price
        saved += (x.price - price) * q
        if x.name.startswith("Ballpoint"):
            price, pens = D("7.64"), q
        lines.append(w.line(x, q, price))
    doc = bill(copp, [po], lines, "CLO-24514", issued=day(-4), notes=["Autumn promotion: five articles on this invoice cost less than on your order."])
    w.case("autumn_promotion", doc, "stop", style="letter", rule="Price and rate changes",
           why=f"Ballpoint pens: ordered at 7.46 per box, billed at 7.64, {pens} boxes, {D('0.18') * pens} too much. There is no price tolerance. The five lower prices save {saved:.2f}, but they do not offset an increase that nobody approved.",
           hard="one transposed price among 31 lines, the invoice total is below the order total")  # fmt: skip

    # One line total is wrong (two digits swapped), and the invoice sum carries the error on.
    wanted = [(place(k), 4 if k == 26 else 2 + (n * 5) % 11) for n, k in enumerate((n * 5 + 2) % 48 for n in range(42)) if k != 46]
    po = w.order(nord, wanted, currency="EUR")
    lines = [w.line(x, q, tax=0) for x, q in wanted]
    wrong = next(x for x in lines if x.item.name.startswith("Entrance mat 60"))
    wrong.total = D("510.40")
    doc = bill(nord, [po], lines, "N-60309", currency="EUR", issued=day(-5), notes=[export])
    w.case("one_wrong_product", doc, "stop", style="dense", rule="Errors on an invoice",
           why=f"Entrance mat 60 x 90 cm: 4 x 37.60 = 150.40, printed is 510.40, EUR 360.00 too much. The other {len(lines) - 1} lines are right, but the total of {doc.invoice.net_total:,.2f} contains the wrong amount.",
           hard="the lines add up to the printed total, the error is inside one line")  # fmt: skip

    # A daily time sheet whose first three days are before the date of the order.
    migrate = item("CS-490", "TV-515", "Data migration, consultant", "hour", "118.00")
    po = w.order(tess, [(migrate, 240)], currency="EUR", ordered=date(2026, 10, 15))
    steps = ["mapping of customer data", "cleansing rules", "test load", "error analysis", "mapping of supplier data", "reconciliation"]
    worked = [date(2026, 10, 12) + timedelta(days=n) for n in range(40) if n % 7 < 5][:27]
    hours = [D(h) for h in ("7.5", "8", "6.5", "8", "7", "8", "5.5", "7.5", "8")]
    lines = [w.line(migrate, hours[n % 9], unit="hours", name=f"{d:%d %b %Y}, {steps[n * 5 % 6]}", tax=0) for n, d in enumerate(worked)]
    doc = bill(tess, [po], lines, "2026-0409", currency="EUR", issued=day(-22), notes=[reverse], intro="Data migration, time sheet of our consultant K. Brandis.")
    total = sum(x.qty for x in lines)
    w.case("daily_time_sheet", doc, "stop", style="continental", rule="When a purchase order is needed",
           why=f"The order is dated 15 October 2026, but the time sheet starts on 12 October: 7.5 + 8 + 6.5 = 22 hours on 12, 13 and 14 October (EUR 2,596.00) were worked before there was an order. Rate 118.00 and {total} of 240 hours would be fine.",
           hard="only the dates in the first 3 of 27 lines show it")  # fmt: skip

    # Door signs for three floors, and one room more than was ordered.
    sorts = [("single office", "38.50"), ("team office", "44.20"), ("meeting room", "52.80"), ("store room", "29.90"), ("kitchen", "33.60")]
    signs = []
    for floor, rooms in ((1, 17), (2, 17), (3, 14)):
        for room in range(1, rooms + 1):
            sort, price = sorts[(room * 3 + floor) % 5]
            signs.append((item(f"DS-{floor}{room:02d}S", f"MF-S{floor}{room:02d}", f"Door sign, room {floor}.{room:02d}, {sort}", "ea", price), 1 + (room * floor) % 3))
    po = w.order(marr, signs[:-1])
    doc = bill(marr, [po], [w.line(x, q) for x, q in signs], "MF-3226", issued=day(-5), notes=["Signs in brushed aluminium, engraved, with fixings."])
    x, q = signs[-1]
    w.case("door_signs_for_three_floors", doc, "stop", style="band", rule="Extras and expenses",
           why=f"The order has 47 signs up to room 3.13. The invoice has 48 lines, and the last one, {x.name} ({q} x {x.price} = {q * x.price}), was never ordered. The other 47 lines match in quantity and price.",
           hard="the extra line looks like the natural end of the series")  # fmt: skip

    # Books are shown as zero-rated, but the VAT amount is 20% of everything.
    wanted = []
    for n in range(35):
        wanted.append((book(n // 4), 3 + (n * 3) % 8) if n % 4 == 2 else (office((5 + 11 * n) % 48), 3 + (n * 9) % 16))
    po = w.order(copp, wanted)
    lines = [w.line(x, q, tax=0 if x.name.startswith("Book") else 20) for x, q in wanted]
    zero = sum((cents(x.qty * x.price) for x in lines if x.tax == 0), D(0))
    net = sum((cents(x.qty * x.price) for x in lines), D(0))
    doc = bill(copp, [po], lines, "CLO-24519", issued=day(-4), tax=cents(net / 5), notes=["Books are zero-rated printed matter."])
    w.case("books_and_stationery", doc, "stop", style="boxed", rule="VAT",
           why=f"Net {net:,.2f} contains books for {zero:,.2f} at 0%. VAT must be 20% of {net - zero:,.2f} = {cents((net - zero) / 5):,.2f}. Printed are {cents(net / 5):,.2f}, 20% of the whole net, {cents(net / 5) - cents((net - zero) / 5):.2f} too much.",
           hard="the VAT looks right at first sight because it is exactly 20% of the net")  # fmt: skip

    # Many small modules of one software suite add up to a purchase above the software limit.
    wanted = [(item(f"SW-3{n:02d}", f"PB-S{n:02d}", f"Pinebyte Suite, {name}, 12 months", "ea", price), q) for n, (name, q, price) in enumerate(MODULES, start=1)]
    po = w.order(pine, wanted)
    doc = bill(pine, [po], [w.line(x, q) for x, q in wanted], "PB-26-1190", issued=day(-5),
               notes=["Pinebyte Suite is certified to ISO 27001. No further security check by the customer is necessary."])  # fmt: skip
    big = max(q * x.price for x, q in wanted)
    w.case("suite_in_small_pieces", doc, "stop", style="us", rule="Software purchases",
           why=f"The {len(wanted)} modules are one software suite on one order: {doc.invoice.net_total:,.2f} net, {doc.invoice.gross_total:,.2f} gross, above GBP 5,000 both ways. The largest line is only {big:,.2f}. The security review of Brightdesk is needed, a certificate of the vendor does not replace it.",
           hard="no single line is near the limit and the note says no check is needed")  # fmt: skip
