"""Exam cases for Nordwerk Maschinenbau GmbH, round 2."""

from exam.world import D, World, cents, iban


def scenarios(w: World) -> None:
    # ------------------------------------------------------------------ vendors
    drives = w.vendor("V-31010", "Falkenrath Antriebstechnik GmbH", "DE274618035", terms=30)
    bolts = w.vendor("V-31020", "Schraubenkontor Weseler GmbH & Co. KG", "DE198340726", terms=14)
    metal = w.vendor("V-31030", "Ohlendorf Metallhandel GmbH", "DE236905814", category="raw_material", terms=30)
    hydra = w.vendor("V-31040", "Almtal Hydraulik GmbH", "ATU68241907", country="AT", terms=45, aliases="Almtal Fluid Power")
    calib = w.vendor("V-31050", "Kessow Calibration Services GmbH", "DE311572649", category="services", terms=30)
    seals = w.vendor("V-31060", "Vandermeer Seals B.V.", "NL854193627B01", country="NL", terms=30)
    elec = w.vendor("V-31070", "Grabowski Elektro Sp. z o.o.", "PL7792415386", country="PL", terms=30)
    mro = w.vendor("V-31080", "Brennicke Industriebedarf GmbH", "DE159428370", terms=30)
    addr = {
        "drives": "Am Kanal 14, 58091 Hagen", "bolts": "Lagerstrasse 3, 46483 Wesel", "metal": "Hafenring 60, 47119 Duisburg",
        "hydra": "Gewerbepark 9, 4644 Scharnstein, Austria", "calib": "Messweg 2, 19055 Schwerin", "seals": "Handelsweg 21, 3316 Dordrecht, Netherlands",
        "elec": "ul. Kablowa 7, 61-131 Poznan, Poland", "mro": "Nordstrasse 101, 33609 Bielefeld",
    }  # fmt: skip
    exempt = "VAT exempt intra-community supply, VAT is owed by the recipient (reverse charge)."

    # ------------------------------------------------------------------ helpers
    count = [0]

    def item(code, name, price, unit="ea"):
        count[0] += 1
        return w.item(f"NW-6{count[0]:03d}", code, name, unit, price)

    def family(code, name, sizes, base, step, unit="ea", places="0.01"):
        """One item per size. The price grows with the size and gets an uneven ending."""
        rows = []
        for n, size in enumerate(sizes):
            price = (D(base) + D(step) * n + D(step) * D((n * n) % 5) / 7).quantize(D(places))
            rows.append(item(f"{code}-{str(size).replace(' ', '').upper()}", name.format(size), price, unit))
        return rows

    def own(x, qty, price=None, **more):
        """Invoice line that prints the vendor's item number."""
        return w.line(x, qty, price, sku=x.vendor_sku, **more)

    def gross(pairs, rate=19):
        net = sum((cents(D(q) * x.price) for x, q in pairs), D(0))
        return net + cents(net * rate / 100)

    # ------------------------------------------------------------------ catalogues for the long invoices
    drive_items = (
        family("BB", "Deep groove ball bearing {} 2RS", [6004, 6005, 6006, 6007, 6008, 6009, 6010, 6011, 6012], "4.35", "1.62")
        + family("VB", "V-belt SPA {} mm", [1000, 1120, 1250, 1400, 1600, 1800, 2000, 2240], "9.80", "1.94")
        + family("RC", "Roller chain {}, 5 m box", ["08B-1", "10B-1", "12B-1", "16B-1"], "38.60", "17.45")
        + family("CL", "Connecting link for chain {}", ["08B-1", "10B-1", "12B-1", "16B-1"], "1.15", "0.68")
        + family("TB", "Taper bush {}", ["1210-25", "1610-28", "1610-38", "2012-42", "2517-48", "2517-60", "3020-65"], "8.90", "3.72")
        + family("JC", "Jaw coupling size {}", [19, 24, 28, 38, 42], "24.70", "18.35")
        + family("GM", "Helical gear motor {} kW", ["0.37", "0.75", "1.5"], "286.00", "61.50")
    )
    bolt_items = [
        x for d, base in [("M6", "0.0412"), ("M8", "0.0735"), ("M10", "0.1384"), ("M12", "0.2160")]
        for x in family(f"HB-{d}", "Hex bolt " + d + "x{} 8.8 zinc plated", [20, 30, 40, 60], base, "0.0087", places="0.0001")
    ] + [
        x for d, base in [("M5", "0.0528"), ("M6", "0.0694"), ("M8", "0.1127")]
        for x in family(f"SC-{d}", "Socket cap screw " + d + "x{} 12.9", [16, 25, 35, 50], base, "0.0113", places="0.0001")
    ] + (
        family("HN", "Hex nut {} DIN 934", ["M6", "M8", "M10", "M12", "M16"], "0.0148", "0.0191", places="0.0001")
        + family("WA", "Washer {} DIN 125", ["M6", "M8", "M10", "M12", "M16"], "0.0066", "0.0058", places="0.0001")
        + family("SW", "Spring washer {} DIN 127", ["M6", "M8", "M10", "M12", "M16"], "0.0093", "0.0071", places="0.0001")
        + family("TI", "Threaded insert {} brass", ["M4", "M5", "M6"], "0.1210", "0.0335", places="0.0001")
    )  # fmt: skip
    metal_items = (
        family("RB", "Round bar S355 dia {} mm", [20, 30, 40, 50, 60, 80, 100, 120], "1.18", "0.05", "kg")
        + family("FB", "Flat bar S235 {} mm", ["30x5", "40x8", "50x10", "60x12", "80x15", "100x20", "120x20"], "1.09", "0.04", "kg")
        + family("SS", "Stainless sheet 1.4301 {} mm", ["1.0", "1.5", "2.0", "3.0", "4.0"], "3.62", "0.07", "kg")
        + family("AP", "Aluminium plate 5083 {} mm", [8, 10, 12, 15, 20], "4.71", "0.09", "kg")
        + family("ST", "Square tube S235 {} mm", ["40x40x3", "60x60x4", "80x80x5"], "1.34", "0.06", "kg")
    )
    seal_items = (
        family("ORN", "O-ring NBR 70 {} mm", ["10x2", "12x2", "16x2", "18x2.5", "20x3", "25x3", "30x3", "35x3", "40x3", "45x4", "50x4", "60x4", "70x5", "80x5"], "0.14", "0.09")
        + family("ORF", "O-ring FKM 80 {} mm", ["10x2", "12x2", "16x2", "18x2.5", "20x3", "25x3", "30x3", "35x3", "40x3", "45x4", "50x4", "60x4", "70x5", "80x5"], "0.52", "0.31")
        + family("RS", "Rotary shaft seal {} mm", ["20x35x7", "25x40x7", "25x47x7", "30x47x7", "30x52x7", "35x52x7", "40x62x8", "45x62x8", "50x72x8", "55x80x8", "60x85x8", "70x95x10"], "2.45", "0.74")
        + family("FG", "Flat gasket fibre DN {}", [15, 20, 25, 32, 40, 50, 65, 80, 100, 125], "0.88", "0.43")
        + family("WR", "Wiper ring PU {} mm", [20, 25, 32, 40, 50, 63], "3.10", "1.05")
        + family("PS", "Piston seal kit bore {} mm", [40, 50, 63, 80], "18.60", "7.90")
    )  # fmt: skip
    elec_items = (
        family("MCB", "Circuit breaker {}", ["B6 1-pole", "B10 1-pole", "B16 1-pole", "C10 3-pole", "C16 3-pole", "C25 3-pole", "C32 3-pole"], "3.95", "2.65")
        + family("CON", "Contactor {} 24 V DC", ["9 A", "12 A", "18 A", "25 A", "32 A"], "21.40", "8.15")
        + family("TBL", "Feed-through terminal {} mm2", ["2.5", "4", "6", "10", "16"], "0.74", "0.39")
        + family("DCT", "Wiring duct {} mm, 2 m", ["25x40", "40x60", "60x60", "80x60", "100x80"], "4.85", "2.30")
        + family("PSU", "Power supply 24 V {} A", ["2.5", "5", "10", "20"], "39.50", "24.80")
        + family("FER", "End sleeve {} mm2, bag of 100", ["0.75", "1.5", "2.5"], "1.62", "0.27", "bag")
    )
    mro_items = (
        family("CD", "Cutting disc steel {} mm", [115, 125, 180, 230], "0.89", "0.52")
        + family("FD", "Flap disc 125 mm grit {}", [40, 60, 80, 120], "2.15", "0.18")
        + family("DB", "HSS drill bit {} mm", ["3.0", "3.5", "4.0", "5.0", "6.0", "8.0", "10.0", "12.0", "13.0"], "0.95", "0.71")
        + family("NG", "Nitrile gloves size {}, box of 100", ["S", "M", "L", "XL"], "7.40", "0.05", "box")
        + family("AG", "Assembly gloves size {}, pair", [8, 9, 10, 11], "1.95", "0.06", "pair")
        + family("HK", "Hex key {} mm long", [3, 4, 5, 6, 8, 10], "1.10", "0.64")
        + family("AR", "Abrasive roll 50 mm grit {}, 25 m", [60, 80, 120, 180, 240], "11.30", "0.45", "roll")
        + family("CT", "Cable tie {} mm black, bag of 100", [100, 200, 300, 370], "1.35", "1.28", "bag")
        + family("SP", "Maintenance spray {} 500 ml", ["silicone", "PTFE", "contact cleaner", "brake cleaner", "rust remover", "zinc"], "3.85", "0.57", "can")
        + family("TL", "Threadlocker {} 50 ml", ["medium", "high strength"], "14.90", "2.20", "bottle")
        + family("SG", "Safety glasses {}", ["clear", "tinted", "over-glasses"], "4.20", "1.15")
        + family("EP", "Ear plugs {}, box of 200", ["SNR 34", "SNR 37"], "21.80", "2.60", "box")
        + family("WP", "Cleaning wipes {} sheets", [80, 150], "8.70", "3.90", "tub")
    )  # fmt: skip

    # ================================================================== NORMAL, PAY
    # Plain routine: three drive parts, delivered in full
    gm = item("FK-GM075", "Worm gear motor 0.75 kW", "312.40")
    cp = item("FK-CP19", "Shaft coupling 19 mm", "27.85")
    tq = item("FK-TA20", "Torque arm type 20", "41.30")
    po = w.order(drives, [(gm, 4), (cp, 8), (tq, 4)], received=True)
    doc = w.invoice(drives, [po], [own(gm, 4), own(cp, 8), own(tq, 4)], number="FA-26-0914", vendor_address=addr["drives"], terms="30 days net")
    w.case("routine_drive_parts", doc, "pay", rule="Goods receipt", style="letter",
           why="Net 1,637.60, VAT 19% 311.14, gross 1,948.74. Quantities 4, 8 and 4 and all prices equal the order and the receipts.",
           hard="plain routine invoice")  # fmt: skip

    # Plain routine: workshop supplies, partial billing of a larger order
    vac = item("BI-VF20", "Vacuum filter cartridge", "23.90")
    mop = item("BI-AB50", "Oil absorbent granulate 50 l", "17.65", "bag")
    po = w.order(mro, [(vac, 24), (mop, 40)])
    w.receive(po, 10, 12)
    w.receive(po, 20, 40)
    doc = w.invoice(mro, [po], [w.line(vac, 12), w.line(mop, 40)], number="BI-118702", vendor_address=addr["mro"],
                    notes=["The remaining 12 filter cartridges follow in January."])  # fmt: skip
    w.case("routine_workshop_supplies", doc, "pay", rule="Goods receipt", style="service",
           why="12 cartridges and 40 bags were received and exactly these are invoiced at order prices: net 992.80, VAT 188.63, gross 1,181.43. The other 12 are not billed yet.",
           hard="plain partial delivery")  # fmt: skip

    # Plain routine: calibration service with travel as an ordered line
    cal = item("KC-TW", "Calibration of torque wrench incl. certificate", "38.00")
    tech = item("KC-TECH", "Technician on site", "92.00", "h")
    trav = item("KC-TRAV", "Travel flat rate", "65.00")
    po = w.order(calib, [(cal, 14), (tech, 6), (trav, 1)], received=True)
    doc = w.invoice(calib, [po], [own(cal, 14), own(tech, 6), own(trav, 1)], number="2026-1187", vendor_address=addr["calib"])
    w.case("routine_calibration_visit", doc, "pay", rule="Goods receipt", style="boxed",
           why="14 x 38.00 + 6 h x 92.00 + travel 65.00 = 1,149.00 net, VAT 218.31, gross 1,367.31. Travel is a line of the order, all three lines are confirmed as received.",
           hard="plain service invoice")  # fmt: skip

    # Plain routine: raw material with a small freight charge inside the limit
    a36 = item("OM-UPN100", "U-channel UPN 100 S235", "1.27", "kg")
    a37 = item("OM-HEA120", "Beam HEA 120 S235", "1.31", "kg")
    a38 = item("OM-L50", "Angle bar 50x50x5 S235", "1.19", "kg")
    po = w.order(metal, [(a36, 636), (a37, 1194), (a38, 452)], received=True)
    doc = w.invoice(metal, [po], [w.line(a36, 636), w.line(a37, 1194), w.line(a38, 452)], number="R-55218", charges=[("Freight", 18)], vendor_address=addr["metal"])
    w.case("routine_steel_sections", doc, "pay", rule="Freight and surcharges", style="continental",
           why="636, 1,194 and 452 kg were ordered, received and invoiced at order prices (807.72 + 1,564.14 + 537.88). Freight 18.00 is below EUR 25. Net 2,927.74, gross 3,484.01.",
           hard="plain, small freight")  # fmt: skip

    # Ordered in boxes, billed in single pieces with a price per 100: only looks like 100 times too much
    nw1001 = w.item("NW-1001", "SK-HB845", "Hex bolt M8x45 8.8 zinc plated", "box", "31.00")
    lock = item("SK-LN8", "Lock nut M8 DIN 985", "0.06")
    po = w.order(bolts, [(nw1001, 12), (lock, 1500)])
    w.receive(po, 10, 8, on=w.day(-25))
    w.receive(po, 10, 4, on=w.day(-13))
    w.receive(po, 20, 1500, on=w.day(-13))
    doc = w.invoice(bolts, [po], [w.line(nw1001, 1200, "0.31", unit="ea", per=100), w.line(lock, 1500, per=100)], number="SK 204418", charges=[("Parcel service", "9.80")],
                    vendor_address=addr["bolts"])  # fmt: skip
    w.case("bolts_boxes_as_pieces", doc, "pay", rule="Units of measure", style="grid",
           why="1,200 ea are 12 boxes of 100 (NW-1001) and 31.00 per 100 is the order price of 31.00 per box. 8 + 4 boxes were received. 372.00 + 90.00 + parcel 9.80 = 471.80 net, gross 561.44.",
           hard="1,200 against 12 in the order")  # fmt: skip

    # Raw material price rise that sounds alarming, but both limits (5% and EUR 500) are kept
    cr42 = item("OM-42CR60", "Round bar 42CrMo4 dia 60 mm", "2.16", "kg")
    al20 = item("OM-ALM45", "Aluminium bar 6082 dia 45 mm", "4.85", "kg")
    po = w.order(metal, [(cr42, 4600), (al20, 620)], received=True)
    doc = w.invoice(metal, [po], [w.line(cr42, 4600, "2.26"), w.line(al20, 620)], number="R-55307", vendor_address=addr["metal"],
                    intro="Please note: because of higher alloy costs we had to raise the price of 42CrMo4 from 1 December. The new price is used in this invoice.")  # fmt: skip
    w.case("alloy_price_rise_in_limit", doc, "pay", rule="Price differences", style="letter",
           why="2.26 against 2.16 is +4.63% (limit 5%) and 4,600 kg x 0.10 = EUR 460 extra (limit EUR 500 for raw material). The aluminium bar has the order price. All goods received.",
           hard="announced price increase, near both limits")  # fmt: skip

    # Almost eleven months old and sent again with a complaint, but never booked and younger than twelve months
    enc = item("FK-EN1024", "Rotary encoder 1024 pulses", "148.60")
    brk = item("FK-BR16", "Spring-applied brake 16 Nm", "203.25")
    po = w.order(drives, [(enc, 5), (brk, 3)], ordered=w.day(-385))
    w.receive(po, 10, 5, on=w.day(-340))
    w.receive(po, 20, 3, on=w.day(-340))
    doc = w.invoice(drives, [po], [own(enc, 5), own(brk, 3)], number="FA-26-0031", issued=w.day(-330), vendor_address=addr["drives"],
                    notes=["Sent again on 8 December 2026. This invoice of January is still open in our books.", "We ask for payment without further delay."])  # fmt: skip
    w.case("january_invoice_sent_again", doc, "pay", rule="Old and future invoices", style="us",
           why="Dated 19 January 2026, so less than twelve months old. No invoice with this number is booked and nothing of the order was billed before. 743.00 + 609.75 = 1,352.75 net, gross 1,609.77, received in full.",
           hard="old, overdue, sent twice")  # fmt: skip

    # Third partial invoice that uses up the order to the last piece, payable at once
    cart = item("VS-CS48", "Cartridge seal 48 mm", "23.75")
    po = w.order(seals, [(cart, 120)], ordered=w.day(-90))
    w.receive(po, 10, 60, on=w.day(-70))
    w.receive(po, 10, 30, on=w.day(-46))
    w.receive(po, 10, 30, on=w.day(-14))
    w.posted(seals, "VS-30412", "1068.75", w.day(-68), [(po, 10, 45)])
    w.posted(seals, "VS-30498", "831.25", w.day(-40), [(po, 10, 35)])
    doc = w.invoice(seals, [po], [own(cart, 40, tax=0)], number="VS-30577", due=w.day(-6), terms="Payable immediately", vendor_address=addr["seals"],
                    intro="Third and last partial invoice. Order value 2,850.00, already invoiced 1,900.00.", notes=[exempt])  # fmt: skip
    w.case("third_partial_closes_order", doc, "pay", rule="Payment terms", style="dense",
           why="45 + 35 were billed before, now 40: exactly the 120 ordered and the 60 + 30 + 30 received. 40 x 23.75 = 950.00 with 0% VAT. The earlier due date does no harm, our agreed 30 days apply.",
           hard="earlier invoices, due at once")  # fmt: skip

    # Correct credit note for three damaged pieces
    dia = item("BI-DW150", "Diamond wheel 150 mm", "64.50")
    dress = item("BI-DS10", "Dressing stone", "3.20")
    po = w.order(mro, [(dia, 20), (dress, 50)], ordered=w.day(-60))
    w.receive(po, 10, 20, on=w.day(-40))
    w.receive(po, 20, 50, on=w.day(-40))
    w.posted(mro, "BI-117388", "1725.50", w.day(-39), [(po, 10, 20), (po, 20, 50)])
    doc = w.invoice(mro, [po], [w.line(dia, 3)], number="BI-G-0412", credit=True, credit_for="BI-117388", vendor_address=addr["mro"],
                    intro="Credit for 3 diamond wheels with damaged segments, collected by our driver.")  # fmt: skip
    w.case("credit_damaged_wheels", doc, "pay", rule="Credit notes", style="band",
           why="The credit note names BI-117388, which is booked with gross 1,725.50. It credits 3 of the 20 billed wheels at the billed price: 193.50 + VAT 36.77 = 230.27, far below the original.",
           hard="credit note, quantity already billed")  # fmt: skip

    # Trading name on the letterhead, 0% VAT, cash discount offer, and another vendor has the same invoice number booked
    cyl = item("AH-ZY50", "Hydraulic cylinder 50/28x300", "418.00")
    hose = item("AH-HS12", "Hydraulic hose DN12 1,200 mm", "36.90")
    po = w.order(hydra, [(cyl, 6), (hose, 24)], received=True)
    w.posted(calib, "2026-4471", "3393.60", w.day(-21))
    doc = w.invoice(hydra, [po], [own(cyl, 6, tax=0), own(hose, 24, tax=0)], number="2026-4471", vendor_name="Almtal Fluid Power", vendor_address=addr["hydra"],
                    terms="45 days net, 2% discount within 10 days", notes=[exempt])  # fmt: skip
    w.case("trading_name_reverse_charge", doc, "pay", rule="VAT", style="continental",
           why="Almtal Fluid Power is the trading name on file for Almtal Hydraulik; tax ID and account match. 6 x 418.00 + 24 x 36.90 = 3,393.60 at 0% VAT. The booked invoice 2026-4471 belongs to another vendor (Kessow).",
           hard="other name, no VAT, number already used by another vendor")  # fmt: skip

    # ================================================================== NORMAL, STOP
    # One order line split over two invoice lines: each keeps the EUR 50 limit, together they do not
    servo = item("FK-SC80", "Servo coupling 80 Nm", "104.00")
    hub = item("FK-HB28", "Clamping hub 28 mm", "19.45")
    po = w.order(drives, [(servo, 40), (hub, 16)])
    w.receive(po, 10, 22, on=w.day(-25))
    w.receive(po, 10, 18, on=w.day(-8))
    w.receive(po, 20, 16, on=w.day(-8))
    doc = w.invoice(drives, [po], [own(servo, 22, "105.56", name="Servo coupling 80 Nm, delivery 19 Nov"), own(hub, 16), own(servo, 18, "105.56", name="Servo coupling 80 Nm, delivery 4 Dec")],
                    number="FA-26-0958", vendor_address=addr["drives"])  # fmt: skip
    w.case("servo_coupling_split_price", doc, "stop", rule="Price differences", style="grid",
           why="105.56 against 104.00 is only +1.5%, but both coupling lines belong to one order line: 40 x 1.56 = EUR 62.40 extra (34.32 + 28.08), above EUR 50.",
           hard="extra cost must be added over two lines")  # fmt: skip

    # Raw material: percentage is fine and the letter says so, but the EUR 500 limit is broken
    s316 = item("OM-316-6", "Stainless plate 1.4404 6 mm", "3.85", "kg")
    po = w.order(metal, [(s316, 3600)], received=True)
    doc = w.invoice(metal, [po], [w.line(s316, 3600, "4.00")], number="R-55341", vendor_address=addr["metal"],
                    intro="The nickel market made a small adjustment of 3.9% necessary. This is within the 5% that your purchasing terms allow for raw material.")  # fmt: skip
    w.case("stainless_within_five_percent", doc, "stop", rule="Price differences", style="service",
           why="4.00 against 3.85 is +3.9%, but 3,600 kg x 0.15 = EUR 540 extra on the line, above the EUR 500 limit for raw material. The buyer's written consent is missing.",
           hard="letter quotes only one of two limits")  # fmt: skip

    # Three small extras, each harmless, together over EUR 25
    pump = item("BI-HP5", "Drum hand pump 5 l", "58.40")
    tray = item("BI-DT60", "Drip tray 60 l", "33.15")
    po = w.order(mro, [(pump, 6), (tray, 9)], received=True)
    doc = w.invoice(mro, [po], [w.line(pump, 6), w.line(tray, 9)], number="BI-118731", vendor_address=addr["mro"],
                    charges=[("Packaging", "8.50"), ("Freight", "12.90"), ("Energy surcharge", "4.80")])  # fmt: skip
    w.case("three_small_extras", doc, "stop", rule="Freight and surcharges", style="band",
           why="Packaging 8.50 + freight 12.90 + energy surcharge 4.80 = EUR 26.20. The limit is EUR 25 per invoice and the order mentions none of them.",
           hard="limit counts for the sum")  # fmt: skip

    # Same invoice under a slightly different number; order and receipts still have room for it
    ssr = item("GE-SSR40", "Solid state relay 40 A", "46.30")
    po = w.order(elec, [(ssr, 80)], ordered=w.day(-70))
    w.receive(po, 10, 40, on=w.day(-28))
    w.receive(po, 10, 40, on=w.day(-22))
    w.posted(elec, "FV/2026/1184", "1852.00", w.day(-20), [(po, 10, 40)])
    doc = w.invoice(elec, [po], [own(ssr, 40, tax=0)], number="FV/2026/01184", issued=w.day(-20), vendor_address=addr["elec"], notes=[exempt])
    w.case("relay_number_with_zero", doc, "stop", rule="Duplicate invoices", style="us",
           why="FV/2026/1184 of the same date with the same amount of 1,852.00 is already booked. FV/2026/01184 differs only by a zero, so it must be compared by hand, although 40 of 80 pieces are still open.",
           hard="order would allow a second invoice")  # fmt: skip

    # Account in the header is right, the small print sends the money somewhere else
    rivet = item("SK-BR48", "Blind rivet 4.8x12 stainless, box of 250", "18.90", "box")
    clip = item("SK-RC20", "Retaining ring set 300 pcs", "24.60", "set")
    po = w.order(bolts, [(rivet, 30), (clip, 5)], received=True)
    other = iban("DE", "300605017741920385")
    doc = w.invoice(bolts, [po], [own(rivet, 30), own(clip, 5)], number="SK 204467", vendor_address=addr["bolts"],
                    small_print=f"Claim assigned to Corvanta Factoring AG. Pay only to IBAN {other}. Other payments do not settle the debt.")  # fmt: skip
    w.case("small_print_other_account", doc, "stop", rule="Changed bank details", style="letter",
           why=f"Goods and prices are right (690.00 net, 821.10 gross), but the small print demands payment to {other} of a factoring company. That account is not on file and must be confirmed first.",
           hard="only visible in the small print")  # fmt: skip

    # A sister company with its own tax ID bills an order that was placed with the vendor
    insp = item("FK-RK3", "Repair kit for gear unit size 3", "87.20")
    oil = item("FK-OIL5", "Gear oil CLP 220, 5 l", "31.75", "can")
    po = w.order(drives, [(insp, 7), (oil, 10)], received=True)
    doc = w.invoice(drives, [po], [own(insp, 7), own(oil, 10)], number="FSM-00218", vendor_name="Falkenrath Service + Montage GmbH", vendor_tax_id="DE330867412", vendor_address=addr["drives"],
                    intro="We have taken over the spare parts business within the Falkenrath group. Our bank details stay the same.")  # fmt: skip
    w.case("sister_company_bills", doc, "stop", rule="New vendors", style="boxed",
           why="The order is with Falkenrath Antriebstechnik GmbH (DE274618035). The invoice comes from Falkenrath Service + Montage GmbH (DE330867412), a company that is not in the supplier master.",
           hard="same group, same account, other legal entity")  # fmt: skip

    # Billed in packs, ordered in pieces, amount identical, but there is no pack size for this item
    rail = item("GE-EB35", "End bracket for DIN rail 35 mm", "0.85")
    mark = item("GE-MS10", "Marker strip 1-10", "0.62")
    po = w.order(elec, [(rail, 600), (mark, 200)], received=True)
    doc = w.invoice(elec, [po], [own(rail, 12, "42.50", unit="pack", tax=0), own(mark, 200, tax=0)], number="FV/2026/1239", vendor_address=addr["elec"], notes=[exempt])
    w.case("brackets_billed_in_packs", doc, "stop", rule="Units of measure", style="dense",
           why="The order says 600 ea at 0.85, the invoice 12 packs at 42.50. No pack size is on file for this item (only NW-1001 has one), so quantity and price cannot be compared even though both amounts are 510.00.",
           hard="amounts agree by themselves")  # fmt: skip

    # Austrian VAT of 20%, calculated correctly
    valve = item("AH-WV6", "Directional valve NG6 24 V", "134.50")
    base = item("AH-AP6", "Subplate NG6", "28.70")
    po = w.order(hydra, [(valve, 8), (base, 8)], received=True)
    doc = w.invoice(hydra, [po], [own(valve, 8, tax=20), own(base, 8, tax=20)], number="2026-4538", vendor_address=addr["hydra"])
    w.case("austrian_vat_rate", doc, "stop", rule="VAT", style="grid",
           why="Net 1,305.60 agrees with the order, but the invoice charges 20% VAT (261.12). Only 19%, 7% and 0% are accepted, other rates go to the tax team.",
           hard="arithmetic is right")  # fmt: skip

    # Credit note in our favour, but larger than the invoice it refers to
    mech = item("VS-MG32", "Mechanical seal MG1 32 mm", "84.00")
    po = w.order(seals, [(mech, 16)], ordered=w.day(-75))
    w.receive(po, 10, 16, on=w.day(-55))
    w.posted(seals, "VS-30455", "1344.00", w.day(-53), [(po, 10, 16)])
    doc = w.invoice(seals, [po], [own(mech, 16, "91.50", tax=0)], number="CN-0087", credit=True, credit_for="VS-30455", vendor_address=addr["seals"],
                    intro="We took back the complete delivery. As a gesture of goodwill we credit the current list price.", notes=[exempt])  # fmt: skip
    w.case("generous_credit_note", doc, "stop", rule="Credit notes", style="service",
           why="The credit note is 16 x 91.50 = 1,464.00, but the original invoice VS-30455 was 16 x 84.00 = 1,344.00. A credit note may not exceed the original.",
           hard="error is in our favour")  # fmt: skip

    # Pieces against boxes, and an earlier invoice already used most of what has arrived
    po = w.order(bolts, [(nw1001, 40, "29.50")], ordered=w.day(-65))
    w.receive(po, 10, 20, on=w.day(-50))
    w.receive(po, 10, 12, on=w.day(-12))
    w.posted(bolts, "SK 203871", "702.10", w.day(-48), [(po, 10, 20)])
    doc = w.invoice(bolts, [po], [w.line(nw1001, 1500, "0.295", unit="ea", per=100)], number="SK 204480", vendor_address=addr["bolts"], intro="Second partial delivery.")
    w.case("bolts_pieces_not_all_arrived", doc, "stop", rule="Goods receipt", style="continental",
           why="1,500 ea are 15 boxes. 20 + 12 = 32 boxes arrived and 20 were already billed, so only 12 boxes (1,200 ea) can be billed. 300 ea have not been received.",
           hard="needs unit conversion and earlier invoice")  # fmt: skip

    # Scanned invoice for an order that is already closed
    belt = item("FK-CB400", "Conveyor belt section 400 mm", "76.90", "m")
    po = w.order(drives, [(belt, 25)], status="closed", ordered=w.day(-80))
    w.receive(po, 10, 25, on=w.day(-32))
    doc = w.invoice(drives, [po], [w.line(belt, 25)], number="FA-26-0963", vendor_address=addr["drives"])
    w.case("scan_for_closed_order", doc, "stop", rule="Closed or cancelled orders", style="letter", scan="good",
           why=f"Order {po} is closed, so Procurement must decide first (25 x 76.90 = 1,922.50 net is otherwise right). The invoice is also a scan, which is checked by hand.",
           hard="closed order, scan")  # fmt: skip

    # "Corrected invoice, please disregard the first one", while the first one is booked for the full order
    lamp = item("BI-LW20", "LED work light 20 W", "18.40")
    reel = item("BI-CR25", "Cable reel 25 m", "43.75")
    po = w.order(mro, [(lamp, 30), (reel, 12)])
    w.receive(po, 10, 30, on=w.day(-29))
    w.receive(po, 20, 12, on=w.day(-29))
    w.posted(mro, "BI-117950", "1281.63", w.day(-26), [(po, 10, 30), (po, 20, 12)])
    doc = w.invoice(mro, [po], [w.line(lamp, 30), w.line(reel, 12, "42.90")], number="BI-118410", vendor_address=addr["mro"],
                    intro="Corrected invoice with the agreed special price for the cable reel. It replaces our invoice BI-117950, please disregard that one.")  # fmt: skip
    w.case("corrected_invoice_first_booked", doc, "stop", rule="Quantity over the order", style="us",
           why="BI-117950 (gross 1,281.63) is booked for all 30 lights and 12 reels of the order. Paying this one (gross 1,269.49) as well would mean 60 and 24 pieces. The first booking has to be cancelled by a person.",
           hard="text sounds like everything is settled")  # fmt: skip

    # Over-delivery was received, but the order is for less
    ctrl = item("GE-YSLY4", "Control cable YSLY-JZ 4x1.5", "1.12", "m")
    po = w.order(elec, [(ctrl, 500)])
    w.receive(po, 10, 524)
    doc = w.invoice(elec, [po], [own(ctrl, 524, tax=0)], number="FV/2026/1251", vendor_address=addr["elec"],
                    notes=[exempt, "Cable is cut from the drum. Over-deliveries of up to 5% are customary in the trade."])  # fmt: skip
    w.case("cable_over_delivery", doc, "stop", rule="Quantity over the order", style="boxed",
           why="524 m were received and billed (586.88), but only 500 m (560.00) were ordered. Nordwerk accepts no quantity above the order, whatever the vendor calls customary.",
           hard="receipt agrees with the invoice")  # fmt: skip

    # Looks like this month, but the year is 2025
    vib = item("KC-VIB", "Vibration measurement per machine", "145.00")
    rep = item("KC-REP", "Measurement report", "80.00")
    po = w.order(calib, [(vib, 9), (rep, 1)], ordered=w.day(-420))
    w.receive(po, 10, 9, on=w.day(-385))
    w.receive(po, 20, 1, on=w.day(-385))
    doc = w.invoice(calib, [po], [own(vib, 9), own(rep, 1)], number="2025-0988", issued=w.day(-378), vendor_address=addr["calib"])
    w.case("december_of_last_year", doc, "stop", rule="Old and future invoices", style="continental",
           why="The invoice is dated 2 December 2025, more than twelve months before 15 December 2026. Such invoices are checked by hand, although 1,385.00 net agrees with order and receipts.",
           hard="day and month look current")  # fmt: skip

    # ================================================================== LONG, PAY
    # Raw material, 28 lines: many price rises, more than EUR 500 in total, but every line keeps both limits
    qty = [340, 1250, 2180, 760, 1925, 480, 3120, 610, 275, 1480, 890, 2640, 1135, 520, 1760, 415, 980, 1310, 655, 1845, 230, 590, 1070, 365, 725, 1540, 2015, 830]
    rise = {1: "0.05", 2: "0.04", 4: "0.06", 6: "0.06", 9: "0.05", 11: "0.05", 14: "0.05", 17: "0.17", 19: "0.18", 22: "0.23", 25: "0.06", 26: "0.04"}
    cut = {7: "0.03", 20: "0.12"}
    chosen = metal_items
    po = w.order(metal, list(zip(chosen, qty)), received=True)
    lines, extra = [], D(0)
    for n, (x, q) in enumerate(zip(chosen, qty)):
        more = D(rise.get(n, "0")) - D(cut.get(n, "0"))
        extra += max(more, D(0)) * q
        lines.append(w.line(x, q, x.price + more))
    doc = w.invoice(metal, [po], lines, number="R-55388", vendor_address=addr["metal"], intro="Prices according to the metal market on the day of delivery.")
    w.case("metal_market_prices_28_lines", doc, "pay", rule="Price differences", style="continental",
           why=f"12 of 28 lines are dearer than ordered, in total by EUR {extra:,.2f}. The limits are per line: the largest rises stay below 5% and the largest extra cost is 1,845 kg x 0.18 = EUR 332.10, below EUR 500. All received.",
           hard="many rises, high total, limits per line")  # fmt: skip

    # Two orders on one invoice with partial deliveries and an earlier invoice, 45 lines, all quantities still open
    first, second = mro_items[:30], mro_items[30:55]
    qa = [(7 * n) % 13 * 4 + 8 for n in range(30)]
    qb = [(5 * n) % 9 * 3 + 6 for n in range(25)]
    po = w.order(mro, list(zip(first, qa)), ordered=w.day(-120))
    po2 = w.order(mro, list(zip(second, qb)), ordered=w.day(-55))
    lines, before = [], []
    for n, (x, q) in enumerate(zip(first, qa)):
        if n % 3 == 0:  # half came and was billed in September, the rest is billed now
            half = q // 2
            w.receive(po, n * 10 + 10, half, on=w.day(-95))
            w.receive(po, n * 10 + 10, q - half, on=w.day(-15))
            before.append((n, x, half))
            lines.append(w.line(x, q - half))
        elif n % 3 == 1:  # completely billed in September
            w.receive(po, n * 10 + 10, q, on=w.day(-95))
            before.append((n, x, q))
        else:
            w.receive(po, n * 10 + 10, q, on=w.day(-15))
            lines.append(w.line(x, q))
    for n, (x, q) in enumerate(zip(second, qb)):
        come = q - 2 if n % 4 == 0 else q
        w.receive(po2, n * 10 + 10, come, on=w.day(-15))
        lines.append(w.line(x, come))
    w.posted(mro, "BI-116204", gross([(x, q) for _, x, q in before]), w.day(-90), [(po, n * 10 + 10, q) for n, _, q in before])
    doc = w.invoice(mro, [po, po2], lines, number="BI-118655", vendor_address=addr["mro"], intro="Collective invoice for two orders.")
    w.case("collective_invoice_two_orders", doc, "pay", rule="Goods receipt", style="dense",
           why=f"45 lines from orders {po} and {po2}. For every line, September invoice BI-116204 plus this invoice is not above the ordered and the received quantity, for example cutting disc 115 mm: ordered 8, received 4 + 4, billed 4, now 4. Prices equal the orders.",
           hard="two orders, partial deliveries, earlier invoice")  # fmt: skip

    # Fasteners priced per 100, lines in another order than the purchase order, bonus and 3 cents rounding
    chosen = bolt_items[:20] + bolt_items[24:40]
    qty = [((11 * n) % 17 + 2) * 250 for n in range(36)]
    po = w.order(bolts, list(zip(chosen, qty)), received=True)
    pairs = sorted(zip(chosen, qty), key=lambda p: (p[1], p[0].vendor_sku))
    lines = [own(x, q, per=100) for x, q in pairs]
    goods = sum((cents(x.qty * x.price) for x in lines), D(0))
    bonus = cents(goods * D("0.03"))
    doc = w.invoice(bolts, [po], lines, number="SK 204533", charges=[("Annual bonus 3%", -bonus)], net=goods - bonus - D("0.03"), vendor_address=addr["bolts"], terms="14 days net")
    w.case("fasteners_priced_per_hundred", doc, "pay", rule="Calculation errors", style="us",
           why=f"All 36 prices are per 100 pieces and equal the order price per piece times 100. Lines add up to {goods:,.2f}, less 3% bonus {bonus:,.2f} = {goods - bonus:,.2f}. The printed net is 0.03 lower, which is accepted as rounding (limit 0.05). All received.",
           hard="price per 100, other sequence, small rounding")  # fmt: skip

    # Machine parts with expensive transport that the order contains, printed manuals at 7%, a bank renaming and two deliveries of one line
    chosen = drive_items[:39]
    gear = drive_items[39]
    manual = item("FK-MAN", "Printed operating manual, bound", "48.00")
    transp = item("FK-LOW", "Special transport by low loader", "240.00")
    qty = [(5 * n) % 7 + 2 + (n % 4) * 3 for n in range(39)]
    po = w.order(drives, list(zip(chosen, qty)) + [(gear, 8), (manual, 3), (transp, 1)])
    for n, q in enumerate(qty):
        w.receive(po, n * 10 + 10, q)
    w.receive(po, 400, 5, on=w.day(-20))
    w.receive(po, 400, 3, on=w.day(-12))
    w.receive(po, 410, 3)
    w.receive(po, 420, 1)
    lines = [own(x, q) for x, q in zip(chosen, qty)]
    lines.insert(6, own(gear, 5, name=gear.name + ", 1st delivery"))
    lines.insert(29, own(gear, 3, name=gear.name + ", 2nd delivery"))
    lines.insert(18, own(manual, 3, tax=7))
    doc = w.invoice(drives, [po], lines, number="FA-26-0977", charges=[("Special transport by low loader, as ordered", "240.00")], vendor_address=addr["drives"],
                    notes=["Our bank is now called Nordhalm Bank AG. Our account number and IBAN have not changed.", "Printed manuals are taxed at the reduced rate of 7%."])  # fmt: skip
    w.case("machine_parts_with_transport", doc, "pay", rule="Freight and surcharges", style="grid",
           why="Transport 240.00 is far above EUR 25, but the order has it as line 420 at the same price. The gear motor is billed 5 + 3 = 8 as ordered and received. 7% on the manuals (10.08) is an accepted rate. The IBAN is the one on file, only the bank's name changed.",
           hard="four things that look wrong and are not")  # fmt: skip

    # ================================================================== LONG, STOP
    # 48 lines with many partial deliveries: one line bills two pieces more than have arrived so far
    chosen = mro_items[4:52]
    qty = [(9 * n) % 11 * 4 + 8 for n in range(48)]
    bad = 30
    qty[bad] = 36
    po = w.order(mro, list(zip(chosen, qty)), ordered=w.day(-100))
    lines, before = [], []
    for n, (x, q) in enumerate(zip(chosen, qty)):
        spot = n * 10 + 10
        if n == bad:
            w.receive(po, spot, 20, on=w.day(-74))
            w.receive(po, spot, 10, on=w.day(-14))
            before.append((spot, x, 18))
            lines.append(w.line(x, 14))
        elif n % 4 == 0:
            half = q // 2
            w.receive(po, spot, half, on=w.day(-74))
            w.receive(po, spot, q - half, on=w.day(-14))
            before.append((spot, x, half - 1))
            lines.append(w.line(x, q - half + 1))
        elif n % 4 == 1:
            w.receive(po, spot, q - 3, on=w.day(-14))
            lines.append(w.line(x, q - 3))
        else:
            w.receive(po, spot, q, on=w.day(-14))
            lines.append(w.line(x, q))
    w.posted(mro, "BI-117045", gross([(x, q) for _, x, q in before]), w.day(-68), [(po, spot, q) for spot, _, q in before])
    doc = w.invoice(mro, [po], lines, number="BI-118690", vendor_address=addr["mro"], intro="Second partial invoice for your annual workshop order.")
    w.case("workshop_order_two_pieces_short", doc, "stop", rule="Goods receipt", style="letter",
           why=f"Line {bad + 1}, {chosen[bad].name}: ordered 36, received 20 + 10 = 30, already billed 18 with BI-117045, now 14. 18 + 14 = 32, so 2 pieces are billed that have not arrived. The other 47 lines are covered.",
           hard="order would allow it, receipts do not")  # fmt: skip

    # 32 lines, one of them is a size that was never ordered, at the price of the ordered one
    gland = {s: item(f"GE-CG{s}", f"Cable gland M{s} polyamide grey", p) for s, p in [(16, "0.58"), (20, "0.71"), (25, "1.04"), (32, "1.04"), (40, "2.36")]}
    chosen = elec_items[:12] + [gland[16], gland[20], gland[25], gland[40]] + elec_items[12:28]
    qty = [(4 * n) % 9 * 5 + 10 for n in range(32)]
    qty[14] = 120
    po = w.order(elec, list(zip(chosen, qty)), received=True)
    lines = [own(gland[32] if x is gland[25] else x, q, tax=0) for x, q in zip(chosen, qty)]
    doc = w.invoice(elec, [po], lines, number="FV/2026/1263", vendor_address=addr["elec"], notes=[exempt])
    w.case("cabinet_parts_other_gland_size", doc, "stop", rule="Items not ordered", style="service",
           why="Line 15 bills 120 cable glands M32 (GE-CG32) at 1.04 = 124.80. The order and the receipts have 120 glands M25 (GE-CG25) and no M32 at all. The other 31 lines agree.",
           hard="same price and quantity, other size")  # fmt: skip

    # 45 lines, one item appears a second time near the end in other words
    chosen = bolt_items[:44]
    qty = [((13 * n) % 19 + 1) * 200 for n in range(44)]
    qty[9] = 1600
    po = w.order(bolts, list(zip(chosen, qty)), received=True)
    lines = [own(x, q, per=100) for x, q in zip(chosen, qty)]
    twice = chosen[9]
    lines.insert(38, w.line(twice, 1600, per=100, sku=None, name="M10x30 hexagon head bolts, 8.8, zinc"))
    doc = w.invoice(bolts, [po], lines, number="SK 204559", vendor_address=addr["bolts"])
    w.case("fasteners_one_item_twice", doc, "stop", rule="Quantity over the order", style="boxed",
           why=f"The hex bolt M10x30 is billed on line 10 and again on line 39 without item number, 1,600 pieces each. Ordered and received are 1,600, billed are 3,200. The second line is {twice.price * 1600:,.2f} too much.",
           hard="second line has other wording and no item number")  # fmt: skip

    # 26 lines, one line total has two digits swapped and the sums use the wrong figure
    chosen = metal_items[:14] + metal_items[15:27]
    plate = item("OM-CP15", "Chequer plate S235 5/7 mm", "1.56", "kg")
    chosen[16] = plate
    qty = [(17 * n) % 23 * 45 + 185 for n in range(26)]
    qty[16] = 1010
    po = w.order(metal, list(zip(chosen, qty)), received=True)
    lines = [own(x, q, total="1755.60" if x is plate else None) for x, q in zip(chosen, qty)]
    doc = w.invoice(metal, [po], lines, number="R-55402", charges=[("Cutting certificate", "12.00")], vendor_address=addr["metal"])
    w.case("steel_list_swapped_digits", doc, "stop", rule="Calculation errors", style="band",
           why="Line 17, chequer plate: 1,010 kg x 1.56 = 1,575.60, but the invoice shows 1,755.60. The net total contains the wrong figure, so it is 180.00 too high (214.20 with VAT).",
           hard="sums agree with the wrong line")  # fmt: skip

    # 38 lines with small price rises below 2%, one of them costs more than EUR 50
    chosen = drive_items[:36] + [item("FK-FU15", "Frequency inverter 1.5 kW", "386.00"), item("FK-FU22", "Frequency inverter 2.2 kW", "412.00")]
    qty = [(3 * n) % 8 + 3 for n in range(38)]
    qty[36], qty[37] = 9, 7
    rise = {9: "0.15", 12: "0.22", 17: "0.60", 19: "1.10", 25: "0.12", 33: "0.90", 36: "6.50", 37: "6.50"}
    po = w.order(drives, list(zip(chosen, qty)), received=True)
    lines = [w.line(x, q, x.price + D(rise.get(n, "0"))) for n, (x, q) in enumerate(zip(chosen, qty))]
    lines.insert(11, lines.pop(36))
    doc = w.invoice(drives, [po], lines, number="FA-26-0989", vendor_address=addr["drives"], intro="All price changes are below 2% as agreed in your purchasing policy.")
    w.case("drive_parts_small_rises", doc, "stop", rule="Price differences", style="dense",
           why="Frequency inverter 1.5 kW on line 12: 392.50 against 386.00 is +1.7%, but 9 x 6.50 = EUR 58.50 extra, above EUR 50 per line. All other rises keep both limits, the next one is 7 x 6.50 = 45.50.",
           hard="percentage is fine, amount is not")  # fmt: skip

    # 60 correct lines, but two digits of the account number are swapped and nobody mentions it
    qty = [(8 * n) % 13 * 10 + 20 for n in range(60)]
    po = w.order(seals, list(zip(seal_items, qty)), received=True)
    lines = [own(x, q, tax=0) for x, q in zip(seal_items, qty)]
    known = seals.iban[4:]
    spot = next(n for n in range(8, len(known) - 1) if known[n] != known[n + 1])
    other = iban("NL", known[:spot] + known[spot + 1] + known[spot] + known[spot + 2 :])
    doc = w.invoice(seals, [po], lines, number="VS-30602", account=other, vendor_address=addr["seals"], notes=[exempt])
    w.case("sixty_seals_account_differs", doc, "stop", rule="Changed bank details", style="continental",
           why=f"All 60 lines agree with order and receipts, but the invoice shows account {other}. On file is {seals.iban}. New bank details must be confirmed by phone first.",
           hard="silent change of the account, clean lines")  # fmt: skip
