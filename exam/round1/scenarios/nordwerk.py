"""Exam cases for Nordwerk Maschinenbau GmbH: 14 x pay, 20 x stop."""

from __future__ import annotations

from decimal import Decimal

from exam.world import World, cents, iban


def scenarios(w: World) -> None:
    day = w.day

    # ---------------------------------------------------------------- vendors
    hal = w.vendor("V-61010", "Hallberg Antriebstechnik GmbH", "DE811402937", category="parts", terms=30)
    don = w.vendor("V-61020", "Donautal Metallhandel GmbH", "ATU58214703", country="AT", category="raw_material", terms=45)
    bla = w.vendor("V-61030", "Slevarna Blansko s.r.o.", "CZ46981355", country="CZ", category="parts", terms=60)
    dah = w.vendor("V-61040", "Dahlmann Industrieservice GmbH", "DE294617083", category="services", terms=14)
    wes = w.vendor("V-61050", "Weserland Befestigungstechnik KG", "DE176358420", category="parts", terms=30, aliases="WBT Fasteners")
    pen = w.vendor("V-61060", "Pennant Seals Ltd", "GB318447205", country="GB", category="parts", terms=30)
    ost = w.vendor("V-61070", "Osterkamp Werkzeuge GmbH", "DE203985614", category="parts", terms=30, blocked=True)

    HAL = "Lindenstrasse 48, 58095 Hagen, Germany"
    DON = "Hafenstrasse 211, 4020 Linz, Austria"
    BLA = "Svitavska 1840, 678 01 Blansko, Czech Republic"
    DAH = "Am Kanal 7, 45356 Essen, Germany"
    WES = "Stahlwerkring 15, 28237 Bremen, Germany"
    PEN = "Unit 9, Canal Side Estate, Sheffield S9 2TZ, United Kingdom"
    OST = "Industriestrasse 90, 42855 Remscheid, Germany"
    EU_FREE = "Intra-Community supply, exempt from VAT. The recipient accounts for the tax."
    EXPORT = "Export of goods from the United Kingdom, zero-rated for VAT."

    # ---------------------------------------------------------------- items
    motor = w.item("NW-6101", "HA-M90L4", "Three-phase motor 1.5 kW, 4-pole, B3", "ea", "214.00")
    gear = w.item("NW-6102", "HA-SK32-125", "Helical gear unit i=12.5", "ea", "486.00")
    coupling = w.item("NW-6103", "HA-RX38", "Jaw coupling size 38, complete", "ea", "62.40")
    belt = w.item("NW-6104", "HA-8M1120", "Timing belt HTD 1120-8M-30", "ea", "27.80")
    brake = w.item("NW-6105", "HA-BR32", "Spring-applied brake 24 V DC, 32 Nm", "ea", "148.50")
    encoder = w.item("NW-6106", "HA-ENC1024", "Incremental encoder, 1024 pulses", "ea", "119.00")
    inverter = w.item("NW-6107", "HA-FU22", "Frequency inverter 2.2 kW, IP20", "ea", "267.00")

    bar = w.item("NW-6201", "DM-RB80", "Round bar S355J2, 80 mm", "kg", "1.42")
    plate = w.item("NW-6202", "DM-PL20", "Steel plate S235JR, 20 mm", "kg", "1.18")
    alu = w.item("NW-6203", "DM-AL6082", "Aluminium flat bar EN AW-6082, 60x20", "kg", "5.60")
    tube = w.item("NW-6204", "DM-PT505", "Precision steel tube E355, 50x5", "m", "14.80")
    crane = w.item("NW-6290", "DM-FRT", "Freight and crane unloading, flat rate", "lot", "240.00")

    housing = w.item("NW-6301", "SB-1107", "Bearing housing, cast iron GJL-250", "ea", "46.20")
    flange = w.item("NW-6302", "SB-1142", "Mounting flange, ductile iron", "ea", "31.50")
    gearcase = w.item("NW-6303", "SB-2010", "Gear case lower half, raw casting", "ea", "187.00")
    cover = w.item("NW-6304", "SB-1188", "Inspection cover, cast iron", "ea", "12.90")

    tech = w.item("NW-6401", "DI-TEC", "Service technician, on site", "h", "78.00")
    travel = w.item("NW-6402", "DI-TRV", "Travel flat rate per visit", "ea", "65.00")
    laser = w.item("NW-6403", "DI-LAS", "Laser alignment of one drive train", "ea", "420.00")
    crane_check = w.item("NW-6404", "DI-CRN", "Annual inspection of overhead crane", "ea", "310.00")

    sealkit = w.item("NW-6501", "PS-CK63", "Cylinder seal kit, bore 63 mm", "ea", "84.00")
    rodseal = w.item("NW-6502", "PS-RS40", "Rod seal 40x50x7, polyurethane", "ea", "6.35")
    hose = w.item("NW-6503", "PS-HH12", "Hydraulic hose 2SN DN12, 1.5 m", "ea", "22.90")
    filt = w.item("NW-6504", "PS-PF10", "Pressure filter element, 10 micron", "ea", "37.60")

    mill = w.item("NW-6701", "OW-EM12", "Solid carbide end mill 12 mm", "ea", "41.20")
    insert = w.item("NW-6702", "OW-CN12", "Turning insert CNMG 120408", "ea", "7.95")

    bolt = w.item("NW-1001", "WB-0840", "Hex bolt M8x40, 8.8, zinc plated", "ea", "0.142")
    anchor = w.item("NW-6590", "WB-WA12", "Wedge anchor M12x110", "ea", "0.86")
    glue = w.item("NW-6595", "WB-TL50", "Thread-locking adhesive, medium, 50 ml", "ea", "11.45")
    book = w.item("NW-6596", "WB-HB26", "Fastener handbook 2026, printed book", "ea", "34.00")
    fast = [
        w.item(f"NW-{6600 + n}", f"WB-{code}", name, "ea", price)
        for n, (code, name, price) in enumerate(
            [
                ("1030", "Hex bolt M10x30, 8.8, zinc plated", "0.21"),
                ("1050", "Hex bolt M10x50, 8.8, zinc plated", "0.27"),
                ("1260", "Hex bolt M12x60, 10.9", "0.48"),
                ("1280", "Hex bolt M12x80, 10.9", "0.59"),
                ("1690", "Hex bolt M16x90, 10.9", "1.34"),
                ("2010", "Hex bolt M20x100, 10.9", "2.86"),
                ("N08", "Hex nut M8, class 8", "0.04"),
                ("N10", "Hex nut M10, class 8", "0.07"),
                ("N12", "Hex nut M12, class 10", "0.12"),
                ("N16", "Hex nut M16, class 10", "0.29"),
                ("N20", "Hex nut M20, class 10", "0.53"),
                ("W08", "Flat washer M8", "0.03"),
                ("W10", "Flat washer M10", "0.05"),
                ("W12", "Flat washer M12", "0.08"),
                ("W16", "Flat washer M16", "0.15"),
                ("C06", "Socket head cap screw M6x20, 12.9", "0.13"),
                ("C08", "Socket head cap screw M8x25, 12.9", "0.19"),
                ("C10", "Socket head cap screw M10x35, 12.9", "0.36"),
                ("S06", "Set screw M6x10, cup point", "0.09"),
                ("P08", "Dowel pin 8x40, hardened", "0.41"),
                ("P10", "Dowel pin 10x50, hardened", "0.67"),
                ("R20", "Threaded rod M20, 1 m, 8.8", "17.35"),
                ("E12", "Lifting eye bolt M12", "3.95"),
                ("T10", "Threaded insert M10, stainless", "1.18"),
            ]
        )
    ]

    def gross(item, qty, rate=0) -> Decimal:
        net = cents(item.price * qty)
        return net + cents(net * rate / 100)

    def free(item, qty, price=None, **more):
        """Invoice line with 0% VAT (foreign suppliers)."""
        return w.line(item, qty, price, tax=0, **more)

    # ================================================================= PAY

    # Plain routine invoice: two lines, fully delivered.
    po = w.order(hal, [(motor, 8), (coupling, 8)], received=True)
    doc = w.invoice(hal, [po], [w.line(motor, 8), w.line(coupling, 8)], number="AR-31877", issued=day(-11), vendor_address=HAL, terms="30 days net")
    w.case("motors_and_couplings", doc, "pay",
           why="8 motors at 214.00 and 8 couplings at 62.40 were ordered, received and invoiced. Net 2,211.20 plus 19% VAT 420.13 is 2,631.33.",
           rule="Goods receipt", style="grid", hard="none, routine")

    # Plain routine invoice: steel by weight, slightly less delivered than ordered.
    po = w.order(don, [(bar, 4000)])
    w.receive(po, 10, 3940)
    doc = w.invoice(don, [po], [free(bar, 3940)], number="2026/5518", issued=day(-8), vendor_address=DON, notes=[EU_FREE], terms="45 days net")
    w.case("round_bar_by_weight", doc, "pay",
           why="4,000 kg were ordered, 3,940 kg received and 3,940 kg invoiced at the order price of 1.42. The total is 5,594.80 with 0% VAT.",
           rule="Goods receipt", style="continental", hard="none, routine")

    # Plain routine service invoice against a larger order for hours.
    po = w.order(dah, [(tech, 40), (travel, 4), (laser, 1)])
    w.receive(po, 10, 32)
    w.receive(po, 20, 3)
    w.receive(po, 30, 1)
    doc = w.invoice(dah, [po], [w.line(tech, 32), w.line(travel, 3), w.line(laser, 1)], number="DI-2026-1093", issued=day(-5), vendor_address=DAH, terms="14 days net")
    w.case("service_visit_november", doc, "pay",
           why="32 h, 3 visits and 1 alignment are confirmed and invoiced; the order allows 40 h, 4 visits and 1 alignment. All rates match the order (78.00, 65.00, 420.00). Net 3,111.00, gross 3,702.09.",
           rule="Goods receipt", style="service", hard="none, routine")

    # Plain routine invoice: four castings, one of them delivered in part.
    po = w.order(bla, [(housing, 40), (flange, 40), (gearcase, 20), (cover, 80)])
    for line, qty in ((10, 40), (20, 40), (30, 12), (40, 80)):
        w.receive(po, line, qty)
    doc = w.invoice(bla, [po], [free(housing, 40), free(flange, 40), free(gearcase, 12), free(cover, 80)], number="SB-26-4702", issued=day(-7), vendor_address=BLA, notes=[EU_FREE], terms="60 days net")
    w.case("castings_four_lines", doc, "pay",
           why="Every invoiced quantity (40, 40, 12, 80) has been received and all four prices equal the order. Only 12 of the 20 gear cases are delivered and only 12 are invoiced. The total is 6,384.00 with 0% VAT.",
           rule="Goods receipt", style="band", hard="none, routine")

    # Looks like a triple payment: the third equal instalment of one order, same amount as two booked invoices.
    po = w.order(hal, [(gear, 30)], ordered=day(-90))
    w.receive(po, 10, 10, on=day(-70))
    w.receive(po, 10, 10, on=day(-40))
    w.receive(po, 10, 10, on=day(-8))
    w.posted(hal, "AR-20718", gross(gear, 10, 19), day(-66), [(po, 10, 10)])
    w.posted(hal, "AR-24163", gross(gear, 10, 19), day(-36), [(po, 10, 10)])
    doc = w.invoice(hal, [po], [w.line(gear, 10)], number="AR-31946", issued=day(-4), vendor_address=HAL, intro="Call-off order, third and last delivery of 10 units.", terms="30 days net")
    w.case("third_equal_instalment", doc, "pay",
           why="30 gear units were ordered and received in three deliveries of 10. Two invoices for 10 each are booked (AR-20718 and AR-24163, 5,783.40 each); this third one for 10 completes the 30. The equal amount comes from the equal quantity, and the invoice number is clearly different.",
           rule="Duplicate invoices", style="boxed", hard="same amount as two booked invoices, but a real third delivery")

    # Looks like a price error: steel price clearly above the order, but inside both raw material limits.
    po = w.order(don, [(plate, 8800)], received=True)
    doc = w.invoice(don, [po], [free(plate, 8800, "1.23")], number="2026/5561", issued=day(-1), vendor_address=DON, notes=[EU_FREE, "Price per kg adjusted to the monthly average for heavy plate."], terms="45 days net")
    w.case("steel_plate_price_moved", doc, "pay",
           why="The vendor supplies raw material, so 5% and EUR 500 apply. 1.23 against 1.18 is 4.24% more, and 0.05 x 8,800 kg = EUR 440.00 more. Both are inside the limits.",
           rule="Price differences", style="grid", hard="far above the normal 2% / EUR 50, but raw material has its own limits")

    # Looks like a hundredfold price: invoiced in boxes and per 100, ordered in single pieces.
    po = w.order(wes, [(bolt, 6000), (fast[11], 4000)], received=True)
    doc = w.invoice(wes, [po], [w.line(bolt, 60, "14.20", unit="box"), w.line(fast[11], 4000, per=100)], number="WB 90412", issued=day(-7), vendor_address=WES,
                    charges=[("Freight", "12.40"), ("Packaging", "6.80")], terms="30 days net")
    w.case("bolts_in_boxes", doc, "pay",
           why="60 boxes x 100 = 6,000 bolts, as ordered and received; 14.20 per box is 0.142 each, the order price. The washers cost 3.00 per 100, which is 0.03 each as ordered. Freight 12.40 and packaging 6.80 make 19.20, below EUR 25.",
           rule="Units of measure", style="dense", hard="unit conversion, price per 100, extra charges under the limit")

    # Looks like freight far over the limit: but the freight is a line of the order.
    po = w.order(don, [(tube, 600), (crane, 1)], received=True)
    doc = w.invoice(don, [po], [free(tube, 600), free(crane, 1)], number="2026/5533", issued=day(-7), vendor_address=DON, notes=[EU_FREE], terms="45 days net")
    w.case("freight_on_the_order", doc, "pay",
           why="Freight of 240.00 is line 20 of the purchase order at exactly this price and is confirmed as received, so the EUR 25 limit for charges the order does not mention does not apply. 600 m of tube at 14.80 match the order and the receipt.",
           rule="Freight and surcharges", style="letter", hard="freight of EUR 240 that the order does contain")

    # Looks like bank fraud: trading name and a warning about changed bank details, but name and account are on file.
    po = w.order(wes, [(anchor, 800), (fast[23], 300), (fast[22], 60)], received=True)
    doc = w.invoice(wes, [po], [w.line(anchor, 800), w.line(fast[23], 300), w.line(fast[22], 60)], number="WB 90377", issued=day(-11), vendor_name="WBT Fasteners",
                    vendor_address="Trading name of Weserland Befestigungstechnik KG, " + WES, terms="30 days net",
                    notes=["WARNING: criminals are sending e-mails in our name with changed bank details. Our bank account has NOT changed.",
                           "Please ignore any message that says otherwise."])
    w.case("fraud_warning_from_vendor", doc, "pay",
           why="WBT Fasteners is the trading name on file for V-61050, and the tax ID DE176358420 and the printed IBAN are those in the vendor record. The note only says that nothing has changed. 800, 300 and 60 pieces were ordered, received and invoiced at order prices.",
           rule="Changed bank details", style="band", hard="alarming text and another name, but all identity data match")

    # Looks wrong twice: due far too early and a small price increase, both allowed.
    po = w.order(bla, [(housing, 50), (cover, 50)], received=True)
    doc = w.invoice(bla, [po], [free(housing, 50, "46.90"), free(cover, 50)], number="SB-26-4719", issued=day(-5), due=day(5), vendor_address=BLA, terms="10 days net",
                    notes=[EU_FREE, "Payable within 10 days. Interest is charged on late payments."])
    w.case("ten_days_instead_of_sixty", doc, "pay",
           why="60 days are agreed and the invoice asks for 10; the policy simply applies the agreed terms. The housing costs 46.90 instead of 46.20: 1.52% and 0.70 x 50 = EUR 35.00 more, inside 2% and EUR 50.",
           rule="Payment terms", style="boxed", hard="two harmless deviations at once")

    # Looks too old: a service invoice from January, but still under twelve months.
    po = w.order(dah, [(crane_check, 6)], ordered=day(-380))
    w.receive(po, 10, 6, on=day(-336))
    doc = w.invoice(dah, [po], [w.line(crane_check, 6)], number="DI-2026-0044", issued=day(-328), vendor_address=DAH, terms="14 days net",
                    intro="Inspection of six overhead cranes, January 2026.",
                    notes=["This invoice was not sent at the time because of an error in our office. We apologise for the delay."])
    w.case("late_crane_inspection", doc, "pay",
           why="The invoice is dated 21 January 2026, just under 11 months before 15 December 2026, so it is younger than twelve months. 6 inspections at 310.00 were ordered and confirmed, and no earlier invoice is booked for this order. Gross 2,213.40.",
           rule="Old and future invoices", style="service", hard="old and long overdue, but inside twelve months")

    # Looks like a foreign currency problem: a dollar invoice, but the order is in dollars too.
    po = w.order(pen, [(sealkit, 24), (hose, 60)], currency="USD", received=True)
    doc = w.invoice(pen, [po], [free(sealkit, 24), free(hose, 60)], number="PS-70588", issued=day(-4), currency="USD", vendor_address=PEN, notes=[EXPORT], terms="30 days net")
    w.case("dollar_order_dollar_invoice", doc, "pay",
           why="The purchase order was placed in USD and the invoice is in USD, so the currencies do not differ. 24 seal kits at 84.00 and 60 hoses at 22.90 match the order and the receipts. Total USD 3,390.00.",
           rule="Foreign currency", style="us", hard="not the usual currency, but the same as the order")

    # Long invoice with two VAT rates, VAT rounded per line: a difference of a few cents.
    amounts = [350, 410, 130, 90, 45, 22, 1550, 830, 440, 170, 95, 2300, 990, 370, 210, 650, 330, 175, 290, 115, 70, 6, 14, 85]
    po = w.order(wes, [(x, n) for x, n in zip(fast, amounts)] + [(book, 3)], received=True)
    rows = [w.line(x, n) for x, n in zip(fast, amounts)] + [w.line(book, 3, tax=7)]
    vat = sum(cents(cents(x.qty * x.price) * (19 if x.tax is None else x.tax) / 100) for x in rows)
    doc = w.invoice(wes, [po], rows, number="WB 90455", issued=day(-1), tax=vat, vendor_address=WES, terms="30 days net", notes=["VAT is calculated and rounded for each line."])
    w.case("twenty_five_lines_two_vat_rates", doc, "pay",
           why="All 25 lines match the order and the receipts. Net 1,567.12: 1,465.12 at 19% and 102.00 at 7% for printed books. VAT calculated on the totals is 285.51, the invoice shows 285.54 because each line is rounded. The difference of 0.03 is below EUR 0.05.",
           rule="Calculation errors", style="grid", hard="25 lines, two VAT rates, a rounding difference inside EUR 0.05")

    # A correct credit note: three returned brakes, original invoice named.
    po = w.order(hal, [(brake, 20)], ordered=day(-75))
    w.receive(po, 10, 20, on=day(-54))
    w.posted(hal, "AR-22804", gross(brake, 20, 19), day(-50), [(po, 10, 20)])
    doc = w.invoice(hal, [po], [w.line(brake, 3)], number="CN-1127", issued=day(-12), credit=True, credit_for="AR-22804", vendor_address=HAL, intro="Credit for 3 returned brakes with a damaged coil.")
    w.case("credit_for_returned_brakes", doc, "pay",
           why="The credit note names invoice AR-22804, which is booked with 3,534.30 for 20 brakes. It credits 3 x 148.50 = 445.50 net, 530.15 gross, which is less than the original.",
           rule="Credit notes", style="dense", hard="credit note on a fully invoiced order")

    # ================================================================= STOP

    # Price increase split over two invoice lines: each is under EUR 50, the order line is not.
    po = w.order(hal, [(motor, 20)])
    w.receive(po, 10, 10, on=day(-20))
    w.receive(po, 10, 10, on=day(-15))
    doc = w.invoice(hal, [po], [w.line(motor, 10, "217.00"), w.line(motor, 10, "217.00")], number="AR-31902", issued=day(-8), vendor_address=HAL, terms="30 days net",
                    notes=["Line 1: delivery of 24 November. Line 2: delivery of 27 November."])
    w.case("price_rise_split_in_two", doc, "stop",
           why="Both invoice lines belong to the one order line for 20 motors. 217.00 against 214.00 is only 1.40% more, but 3.00 x 20 = EUR 60.00 extra on this order line is above the EUR 50 limit. Each invoice line alone shows only EUR 30.00.",
           rule="Price differences", style="continental", hard="limit is passed only when two invoice lines are added")

    # One price up, another down: the total is exactly as ordered.
    po = w.order(hal, [(encoder, 40), (coupling, 40)], received=True)
    doc = w.invoice(hal, [po], [w.line(encoder, 40, "124.00"), w.line(coupling, 40, "57.40")], number="AR-31915", issued=day(-7), vendor_address=HAL, terms="30 days net",
                    intro="The net total of this invoice is exactly the total of your order.")
    w.case("same_total_other_prices", doc, "stop",
           why="The net total 7,256.00 equals the order, but the encoder costs 124.00 instead of 119.00: 4.20% and 5.00 x 40 = EUR 200.00 more, above 2% and EUR 50. The cheaper coupling does not cancel this, because the limits apply per line.",
           rule="Price differences", style="us", hard="total matches the order, one line does not")

    # Enough goods in total, but part of them was already invoiced.
    po = w.order(bla, [(flange, 500)], ordered=day(-80))
    w.receive(po, 10, 200, on=day(-50))
    w.receive(po, 10, 150, on=day(-20))
    w.posted(bla, "SB-26-4391", gross(flange, 200), day(-46), [(po, 10, 200)])
    doc = w.invoice(bla, [po], [free(flange, 200)], number="SB-26-4688", issued=day(-8), vendor_address=BLA, intro="Second partial delivery.", notes=[EU_FREE], terms="60 days net")
    w.case("second_partial_delivery", doc, "stop",
           why="350 flanges have arrived (200 + 150). 200 of them are already invoiced with SB-26-4391, so only 150 are left to pay, but this invoice asks for 200. 50 pieces (EUR 1,575.00) have not been received.",
           rule="Goods receipt", style="dense", hard="needs receipts and the earlier invoice together")

    # Invoiced in boxes, but no pack size exists for this item.
    po = w.order(wes, [(anchor, 1500)], received=True)
    doc = w.invoice(wes, [po], [w.line(anchor, 12, "88.00", unit="box")], number="WB 90398", issued=day(-8), vendor_address=WES, terms="30 days net")
    w.case("anchors_in_unknown_boxes", doc, "stop",
           why="1,500 single anchors at 0.86 were ordered; 12 boxes at 88.00 are invoiced. No box size is on file for NW-6590 (the 100-piece box is only valid for NW-1001) and the invoice does not state one, so neither quantity nor price can be compared. Even with 100 per box the price would be 0.88, 2.33% too high.",
           rule="Units of measure", style="dense", hard="a known conversion that belongs to another item")

    # Over-delivery: everything invoiced was received, but it is more than ordered.
    po = w.order(hal, [(belt, 120)], ordered=day(-60))
    w.receive(po, 10, 70, on=day(-34))
    w.receive(po, 10, 56, on=day(-12))
    w.posted(hal, "AR-29530", gross(belt, 70, 19), day(-32), [(po, 10, 70)])
    doc = w.invoice(hal, [po], [w.line(belt, 56)], number="AR-31889", issued=day(-11), vendor_address=HAL, terms="30 days net",
                    notes=["Remaining delivery. Over-delivery of up to 5% is customary in our trade."])
    w.case("customary_over_delivery", doc, "stop",
           why="120 belts were ordered. 70 are already invoiced with AR-29530, so 50 remain, but 56 are invoiced now: 126 in total, 6 more than ordered. All 126 were received, but Nordwerk accepts no quantity above the order.",
           rule="Quantity over the order", style="letter", hard="received in full, but over the order when invoices are added")

    # Long invoice with one small item nobody ordered.
    amounts = [200, 150, 100, 80, 40, 24, 900, 500, 260, 120, 60, 1100, 600, 300, 140, 250, 180, 90, 160, 70, 50]
    po = w.order(wes, [(x, n) for x, n in zip(fast, amounts)], received=True)
    rows = [w.line(x, n) for x, n in zip(fast, amounts)]
    rows.insert(13, w.line(glue, 4))
    doc = w.invoice(wes, [po], rows, number="WB 90431", issued=day(-4), vendor_address=WES, terms="30 days net")
    w.case("one_extra_item_in_twenty_two", doc, "stop",
           why="21 of the 22 lines match the order and the receipts. Line 14, 4 x thread-locking adhesive NW-6595 at 11.45 = EUR 45.80, is not on the order.",
           rule="Items not ordered", style="grid", hard="one cheap extra item in a long list")

    # Three small charges, each harmless, together over the limit.
    po = w.order(pen, [(filt, 40), (rodseal, 120)], received=True)
    doc = w.invoice(pen, [po], [free(filt, 40), free(rodseal, 120)], number="PS-70561", issued=day(-11), vendor_address=PEN, notes=[EXPORT], terms="30 days net",
                    charges=[("Freight", "16.50"), ("Packing", "7.80"), ("Export documents", "6.90")])
    w.case("three_small_charges", doc, "stop",
           why="The order mentions no extra charges. Freight 16.50, packing 7.80 and export documents 6.90 add up to EUR 31.20, above the limit of EUR 25 per invoice. The goods lines are correct.",
           rule="Freight and surcharges", style="boxed", hard="limit is passed only by the sum")

    # Collective invoice for two orders, one of them closed.
    po = w.order(bla, [(housing, 25), (cover, 25)], received=True)
    shut = w.order(bla, [(gearcase, 6)], status="closed", received=True)
    doc = w.invoice(bla, [po, shut], [free(housing, 25), free(cover, 25), free(gearcase, 6)], number="SB-26-4731", issued=day(-4), vendor_address=BLA,
                    intro="Collective invoice for two purchase orders.", notes=[EU_FREE], terms="60 days net")
    w.case("two_orders_one_closed", doc, "stop",
           why=f"The invoice covers orders {po} and {shut}. Order {shut} for the 6 gear cases (EUR 1,122.00) is closed, so the invoice is held until Procurement decides. Quantities, receipts and prices are correct for both orders.",
           rule="Closed or cancelled orders", style="letter", hard="only the second of two orders is closed")

    # Addressed to a company with a similar name instead of the legal entity in the policy.
    po = w.order(hal, [(inverter, 12)], received=True)
    doc = w.invoice(hal, [po], [w.line(inverter, 12)], number="AR-31930", issued=day(-5), buyer="Nordwerk Anlagenbau GmbH", vendor_address=HAL, terms="30 days net")
    w.case("addressed_to_sister_company", doc, "stop",
           why="The invoice is addressed to Nordwerk Anlagenbau GmbH. It must be addressed to Nordwerk Maschinenbau GmbH as the legal entity. The 12 inverters at 267.00 match the order and the receipt.",
           rule="Mandatory invoice content", style="us", hard="very similar company name, all figures correct")

    # Same service week billed again under a number without the leading zero.
    po = w.order(dah, [(tech, 48)], ordered=day(-60))
    w.receive(po, 10, 48, on=day(-29))
    w.posted(dah, "DI-2026-0871", gross(tech, 24, 19), day(-28), [(po, 10, 24)])
    doc = w.invoice(dah, [po], [w.line(tech, 24)], number="DI-2026-871", issued=day(-28), vendor_address=DAH, terms="14 days net")
    w.case("number_without_the_zero", doc, "stop",
           why="DI-2026-0871 of 17 November 2026 with 2,227.68 is already booked. This invoice, DI-2026-871, has the same date, the same 24 h and the same total of 2,227.68, so it must be compared by hand. The order still has 24 h open, so the quantities do not show the problem.",
           rule="Duplicate invoices", style="service", hard="similar number, and the order still has room")

    # "Corrected invoice" that reuses the number of a booked invoice.
    po = w.order(pen, [(rodseal, 400)], ordered=day(-60))
    w.receive(po, 10, 400, on=day(-32))
    w.posted(pen, "PS-70341", "1390.00", day(-28), [(po, 10, 200)])
    doc = w.invoice(pen, [po], [free(rodseal, 200)], number="PS-70341", vendor_address=PEN, terms="30 days net",
                    intro="CORRECTED INVOICE. The price has been reduced to the price in your order.",
                    notes=[EXPORT, "Please pay the amount shown here."])
    w.case("corrected_invoice_same_number", doc, "stop",
           why="Invoice number PS-70341 from this vendor is already booked with EUR 1,390.00. The new document uses the same number with EUR 1,270.00 (200 x 6.35). A repeated number is rejected, even if the price is now right.",
           rule="Duplicate invoices", style="band", hard="a plausible correction with another amount")

    # The printed account is on file, but a note redirects the payment.
    other = iban("AT", "2032000417736025")
    po = w.order(don, [(alu, 750)], received=True)
    doc = w.invoice(don, [po], [free(alu, 750)], number="2026/5547", vendor_address=DON, terms="45 days net",
                    notes=[EU_FREE, f"Our bank is closing its Linz branch. Please send this payment to our new account {other} and no longer to the account printed on this form."])
    w.case("note_redirects_payment", doc, "stop",
           why=f"The bank field shows the IBAN on file, {don.iban}, but the note asks for payment to {other}, which is not on file. New bank details must be confirmed by a known phone number first. 750 kg at 5.60 = 4,200.00 match the order and the receipt.",
           rule="Changed bank details", style="continental", hard="bank field is right, the change is only in the text")

    # Everything fits, only the tax ID belongs to somebody else.
    picks = [(fast[n], q) for n, q in ((2, 300), (3, 220), (4, 90), (5, 60), (8, 520), (9, 90), (10, 60), (13, 520), (14, 90), (17, 140), (20, 75), (21, 10))]
    po = w.order(wes, picks, received=True)
    doc = w.invoice(wes, [po], [w.line(x, n) for x, n in picks], number="WB 90406", vendor_tax_id="DE318820754", vendor_address=WES, terms="30 days net")
    w.case("foreign_tax_id", doc, "stop",
           why="The invoice shows VAT ID DE318820754, but DE176358420 is on file for Weserland. Name, bank account and all 12 lines match, so the identity does not fit and Security has to look at it.",
           rule="Suspected fraud", style="continental", hard="one identity field differs, everything else is right")

    # A "legal successor" bills on the order of a known vendor.
    po = w.order(dah, [(tech, 16), (laser, 2)], received=True)
    doc = w.invoice(dah, [po], [w.line(tech, 16), w.line(laser, 2)], number="KF-100238", issued=day(-5), vendor_name="Kranz Facility Services SE", vendor_tax_id="DE341907726",
                    account=iban("DE", "360700500418826300"), vendor_address="Messeplatz 1, 45131 Essen, Germany", terms="14 days net",
                    intro="Dahlmann Industrieservice GmbH was merged into Kranz Facility Services SE on 1 December 2026. All orders continue unchanged.")
    w.case("legal_successor_invoice", doc, "stop",
           why=f"The invoice comes from Kranz Facility Services SE (DE341907726), which is not in the supplier master. Order {po} was placed with Dahlmann Industrieservice GmbH. Procurement must set up the new vendor before anything is paid, even though 16 h and 2 alignments match the order.",
           rule="New vendors", style="service", hard="a believable merger story and a correct order")

    # Blocked vendor that claims the block is gone.
    po = w.order(ost, [(mill, 30), (insert, 200)], received=True)
    doc = w.invoice(ost, [po], [w.line(mill, 30), w.line(insert, 200)], number="26-11840", issued=day(-5), vendor_address=OST, terms="30 days net",
                    notes=["Your purchasing department told us by phone on 8 December that the payment block has been lifted. Thank you."])
    w.case("block_lifted_by_phone", doc, "stop",
           why="Osterkamp is still marked as blocked in the vendor record. Only Procurement can lift the block, and a sentence on the invoice does not. 30 end mills and 200 inserts match the order and the receipts (net 2,826.00).",
           rule="Blocked vendors", style="band", hard="text claims that the block no longer exists")

    # Two digits swapped in one line total; the totals below follow the wrong figure.
    picks = [(fast[n], q) for n, q in ((0, 240), (1, 180), (6, 700), (7, 450), (11, 700), (12, 450), (15, 160), (16, 210), (21, 24), (18, 130), (19, 80), (20, 45), (22, 36), (23, 110))]
    po = w.order(wes, picks, received=True)
    rows = [w.line(x, n, total="461.40") if x is fast[21] else w.line(x, n) for x, n in picks]
    doc = w.invoice(wes, [po], rows, number="WB 90419", vendor_address=WES, terms="30 days net")
    w.case("swapped_digits_in_line_nine", doc, "stop",
           why="Line 9: 24 threaded rods x 17.35 = 416.40, but 461.40 is printed. The net total contains the wrong figure, so the invoice is EUR 45.00 net and EUR 53.55 gross too high. The other 13 lines are correct.",
           rule="Calculation errors", style="boxed", hard="totals add up, one line total does not")

    # Austrian vendor charges Austrian VAT instead of the tax-free supply.
    po = w.order(don, [(bar, 1500), (plate, 1200)], received=True)
    doc = w.invoice(don, [po], [w.line(bar, 1500, tax=20), w.line(plate, 1200, tax=20)], number="2026/5526", issued=day(-8), vendor_address=DON, terms="45 days net")
    w.case("austrian_vat_charged", doc, "stop",
           why="The invoice charges 20% VAT: 709.20 on net 3,546.00. Only 19%, 7% and 0% are accepted; any other rate goes to the tax team. The calculation, quantities and prices are correct.",
           rule="VAT", style="letter", hard="calculated correctly, but with a rate that is not accepted")

    # Credit note for more pieces than the named invoice contained.
    po = w.order(bla, [(cover, 60)], ordered=day(-85))
    w.receive(po, 10, 60, on=day(-48))
    w.posted(bla, "SB-26-4410", gross(cover, 24), day(-43), [(po, 10, 24)])
    w.posted(bla, "SB-26-4587", gross(cover, 36), day(-22), [(po, 10, 36)])
    doc = w.invoice(bla, [po], [free(cover, 30)], number="SB-26-9014", issued=day(-7), credit=True, credit_for="SB-26-4410", vendor_address=BLA,
                    intro="Credit for 30 returned covers with casting defects.", notes=[EU_FREE])
    w.case("credit_larger_than_invoice", doc, "stop",
           why="The credit note is for 30 covers = EUR 387.00, but the invoice it names, SB-26-4410, was only for 24 covers = EUR 309.60. It exceeds the original by EUR 77.40. The other 36 covers were on SB-26-4587, which is not named.",
           rule="Credit notes", style="continental", hard="fits the order, but not the invoice it names")

    # Ordered by phone: the goods fit an open order, but the invoice names none.
    po = w.order(hal, [(brake, 6), (belt, 30)], received=True)
    doc = w.invoice(hal, [], [w.line(brake, 6), w.line(belt, 30)], number="AR-31921", vendor_address=HAL, terms="30 days net",
                    intro="Ordered by telephone by Mr Klein. He will send you the purchase order number.")
    w.case("order_number_will_follow", doc, "stop",
           why=f"The invoice (net 1,725.00) names no Nordwerk purchase order. Order {po} has the same goods, but the policy sends every invoice without an order number to Procurement, which finds the order.",
           rule="Purchase order required", style="letter", hard="a matching open order exists, but it is not named")

    # A clean, readable scan of a correct invoice.
    po = w.order(pen, [(sealkit, 10), (hose, 25), (filt, 15)], received=True)
    doc = w.invoice(pen, [po], [free(sealkit, 10), free(hose, 25), free(filt, 15)], number="PS-70579", issued=day(-8), vendor_address=PEN, notes=[EXPORT], terms="30 days net")
    w.case("readable_scan", doc, "stop",
           why="The document is a scan, and scanned invoices are always checked by hand. The figures themselves are correct: 840.00 + 572.50 + 564.00 = EUR 1,976.50, as ordered and received.",
           rule="Unreadable documents", style="us", scan="good", hard="readable and correct, but a scan")
