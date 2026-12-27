"""Round 2 exam cases for Harborline Foods B.V., written from the policy and FACTS.md only."""

from __future__ import annotations

from decimal import ROUND_DOWN, Decimal

from exam.world import World, iban


def scenarios(w: World) -> None:
    D, day = Decimal, w.day

    # ---------------------------------------------------------------- vendors
    kesteren = w.vendor("V-41010", "Van Kesteren Fresh Produce B.V.", "NL821447063B01", country="NL", category="fresh", terms=30)
    skagen = w.vendor("V-41020", "Skagen Fjord Seafood A/S", "DK31874620", country="DK", category="fresh", terms=14)
    olivaris = w.vendor("V-41030", "Olivaris Mediterranean Foods S.r.l.", "IT04718350962", country="IT", category="ambient", terms=60)
    molenbeek = w.vendor("V-41040", "Molenbeek Dry Goods B.V.", "NL809316254B01", country="NL", category="ambient", terms=30)
    noordpool = w.vendor("V-41050", "Noordpool Frozen Foods B.V.", "NL856120937B01", country="NL", category="frozen", terms=30)
    packline = w.vendor("V-41060", "Packline Zuid B.V.", "NL817753408B01", country="NL", category="packaging", terms=45)
    thornbury = w.vendor("V-41070", "Thornbury Tea & Biscuit Co. Ltd", "GB294716835", country="GB", category="ambient", terms=30)
    hofstede = w.vendor("V-41080", "Hofstede Dairy B.V.", "NL862094715B01", country="NL", category="fresh", terms=21)

    address = {
        kesteren.id: "Veilingweg 118, 2671 DB Naaldwijk, Netherlands",
        skagen.id: "Havnevagtvej 9, 9990 Skagen, Denmark",
        olivaris.id: "Via dei Frantoi 41, 70026 Modugno (BA), Italy",
        molenbeek.id: "Graansilo 7, 3089 JW Rotterdam, Netherlands",
        noordpool.id: "Koelhuisstraat 30, 8321 EM Urk, Netherlands",
        packline.id: "Kartonbaan 52, 5048 AR Tilburg, Netherlands",
        thornbury.id: "14 Mill Lane, Thornbury, Bristol BS35 2AQ, United Kingdom",
        hofstede.id: "Kaasdijk 3, 3441 LG Woerden, Netherlands",
    }
    reverse = "Intra-Community supply. VAT is reverse charged to the customer (0%)."

    def bill(v, orders, lines, number, **more):
        more.setdefault("vendor_address", address[v.id])
        return w.invoice(v, orders, lines, number, **more)

    def raised(price, percent):
        """The price plus at most this many percent, in whole cents."""
        return (price * (100 + D(str(percent))) / 100).quantize(D("0.01"), ROUND_DOWN)

    def catalogue(block, prefix, unit, rows):
        """Items from (name, price) rows, with 13-digit item numbers."""
        return [w.item(f"871{block}{n * 37 + 1000:07d}", f"{prefix}{n * 7 + 1010}", name, unit, price) for n, (name, price) in enumerate(rows, start=1)]

    # ---------------------------------------------------------------- items
    produce = catalogue("410", "VK-", "kg", [
        ("Vine tomatoes class I", "2.15"), ("Cucumber, midi", "1.62"), ("Red bell pepper", "2.88"), ("Yellow bell pepper", "3.04"), ("Courgette green", "1.74"),
        ("Aubergine", "2.26"), ("Broccoli crowns", "2.42"), ("Cauliflower florets", "2.95"), ("Winter carrots washed", "0.84"), ("Bunched beetroot", "1.18"),
        ("Leek trimmed", "1.46"), ("Brown onions 60/80", "0.66"), ("Red onions 60/80", "0.92"), ("White cabbage", "0.58"), ("Red cabbage", "0.71"),
        ("Pointed cabbage", "1.29"), ("Kale, cut and washed", "3.65"), ("Baby spinach", "5.40"), ("Rocket", "7.85"), ("Lamb's lettuce", "8.30"),
        ("Iceberg lettuce, shredded", "3.12"), ("Chicory", "2.38"), ("Celeriac", "0.97"), ("Parsnip", "1.55"), ("Chestnut mushrooms", "3.48"),
        ("Oyster mushrooms", "6.90"), ("Conference pears", "1.52"), ("Elstar apples", "1.36"), ("Jonagold apples", "1.24"), ("Clementines", "1.88"),
        ("White seedless grapes", "3.35"), ("Lemons, unwaxed", "2.05"), ("Ginger root", "3.95"), ("Garlic, peeled", "5.75"),
    ])  # fmt: skip
    groceries = catalogue("440", "MB", "ea", [
        ("Rolled oats 500 g", "0.89"), ("Long grain rice 1 kg", "1.34"), ("Basmati rice 1 kg", "2.18"), ("Chickpeas in brine 400 g", "0.52"), ("Kidney beans 400 g", "0.55"),
        ("Brown lentils 400 g", "0.58"), ("Tomato passata 690 g", "0.78"), ("Peeled tomatoes 400 g", "0.49"), ("Sweetcorn 340 g", "0.71"), ("Peanut butter smooth 350 g", "1.96"),
        ("Strawberry jam 450 g", "1.42"), ("Apricot jam 450 g", "1.48"), ("Acacia honey 350 g", "3.25"), ("Apple juice 1 l", "0.98"), ("Orange juice 1 l", "1.27"),
        ("Tomato ketchup 500 ml", "1.15"), ("Mayonnaise 450 ml", "1.39"), ("Dijon mustard 200 g", "0.94"), ("Wine vinegar 500 ml", "0.86"), ("Rapeseed oil 1 l", "1.88"),
        ("Granulated sugar 1 kg", "1.05"), ("Icing sugar 250 g", "0.68"), ("Sea salt fine 750 g", "0.63"), ("Black pepper ground 45 g", "1.12"), ("Sweet paprika 40 g", "0.97"),
        ("Curry powder 40 g", "1.02"), ("Vegetable stock cubes 80 g", "0.83"), ("Baking powder 5 x 16 g", "0.44"), ("Cocoa powder 250 g", "2.64"), ("Dark chocolate 72% 100 g", "1.33"),
        ("Crispbread 250 g", "1.08"), ("Rice cakes 130 g", "0.79"), ("Salted crackers 200 g", "0.91"), ("Muesli with fruit 750 g", "2.37"), ("Cornflakes 375 g", "1.44"),
        ("Coconut milk 400 ml", "1.17"), ("Soy sauce 250 ml", "1.58"), ("Couscous 500 g", "0.95"), ("Bulgur 500 g", "0.99"), ("Raisins 500 g", "1.86"),
        ("Walnut halves 200 g", "2.72"), ("Kitchen roll 4-pack", "1.76"), ("Paper napkins 100 pcs", "1.21"), ("Tea lights 50 pcs", "2.49"), ("Dishwasher salt 2 kg", "1.31"),
    ])  # fmt: skip
    water = w.item("8710000000024", "MB9024", "Sparkling water 330 ml", "ea", "0.46")
    frozen = catalogue("450", "NFF", "ea", [
        ("Garden peas 2.5 kg", "3.42"), ("Cut green beans 2.5 kg", "3.78"), ("Broad beans 1 kg", "2.36"), ("Leaf spinach portions 2.5 kg", "3.15"), ("Diced onion 2.5 kg", "2.64"),
        ("Soup vegetables 2.5 kg", "2.98"), ("Wok mix 2.5 kg", "4.12"), ("Mixed peppers sliced 2.5 kg", "4.35"), ("Cauliflower florets 2.5 kg", "3.66"), ("Brussels sprouts 2.5 kg", "3.51"),
        ("French fries 10 mm 2.5 kg", "2.87"), ("Sweet potato fries 2.5 kg", "5.94"), ("Potato wedges 2.5 kg", "3.38"), ("Rosti rounds 2 kg", "4.71"), ("Potato gratin portions 1.8 kg", "6.25"),
        ("Raspberries whole 1 kg", "6.48"), ("Blueberries 1 kg", "5.62"), ("Strawberries 1 kg", "3.94"), ("Mango cubes 1 kg", "4.27"), ("Forest fruit mix 1 kg", "4.88"),
        ("Butter croissant 60 x 70 g", "18.90"), ("Ciabatta rolls 50 x 90 g", "13.45"), ("Puff pastry sheets 5 kg", "11.80"), ("Apple strudel 1.4 kg", "5.17"), ("Vanilla ice cream 5 l", "9.85"),
        ("Chocolate ice cream 5 l", "10.40"), ("Lemon sorbet 2.5 l", "8.30"), ("Vegetable spring rolls 60 x 20 g", "7.95"),
    ])  # fmt: skip
    pasta = ["Spaghetti", "Linguine", "Penne rigate", "Fusilli", "Farfalle", "Rigatoni", "Conchiglie", "Tagliatelle", "Orecchiette", "Ditalini", "Bucatini", "Casarecce"]
    italian = catalogue("430", "OL-", "ea",
        [(f"{name} 500 g", D("0.86") + D("0.07") * (n % 5)) for n, name in enumerate(pasta)]
        + [(f"{name} catering pack 3 kg", D("4.35") + D("0.18") * (n % 7)) for n, name in enumerate(pasta)]
        + [("Extra virgin olive oil 500 ml", "4.85"), ("Extra virgin olive oil 5 l tin", "38.60"), ("Balsamic vinegar 250 ml", "2.74"), ("Balsamic glaze 215 ml", "2.31"),
           ("Pesto Genovese 190 g", "1.93"), ("Pesto Rosso 190 g", "1.98"), ("Capers in brine 720 g", "3.95"), ("Green olives pitted 950 g", "4.16"), ("Black olives sliced 950 g", "3.72"),
           ("Sun-dried tomatoes in oil 280 g", "2.58"), ("Artichoke hearts 390 g", "2.44"), ("Grilled aubergine in oil 280 g", "2.67"), ("Arborio rice 1 kg", "2.29"), ("Carnaroli rice 1 kg", "2.83"),
           ("Polenta instant 500 g", "1.14"), ("Semolina 1 kg", "1.22"), ("Pizza flour type 00 1 kg", "1.09"), ("Cherry tomatoes in juice 400 g", "0.88"), ("Tomato paste double 500 g", "1.37"),
           ("Amaretti biscuits 200 g", "1.84"), ("Grissini 125 g", "0.93"), ("Ladyfingers 400 g", "2.06"), ("Cannellini beans 400 g", "0.67"), ("Borlotti beans 400 g", "0.72"),
           ("Anchovy fillets 80 g", "2.19"), ("Tuna in olive oil 160 g", "2.35"), ("Truffle flavoured oil 100 ml", "5.48"), ("Dried porcini 50 g", "4.62")],
    )  # fmt: skip
    sizes = ["200 x 150 x 100", "300 x 200 x 150", "300 x 300 x 200", "400 x 300 x 200", "400 x 300 x 300", "500 x 400 x 300", "600 x 400 x 300", "600 x 400 x 400"]
    packs = catalogue("460", "PZ", "ea",
        [(f"Shipping box single wall {s} mm", D("0.31") + D("0.12") * n) for n, s in enumerate(sizes)]
        + [(f"Shipping box double wall {s} mm", D("0.58") + D("0.19") * n) for n, s in enumerate(sizes)]
        + [(f"Tamper-evident pail {n} l with lid", D("0.42") + D("0.11") * k) for k, n in enumerate((1, 2, 3, 5, 10))]
        + [(f"Stand-up pouch {n} g kraft", D("0.14") + D("0.03") * k) for k, n in enumerate((100, 250, 500, 750, 1000))]
        + [(f"Vacuum bag {n} mm 90 micron", D("0.07") + D("0.02") * k) for k, n in enumerate(("150 x 250", "200 x 300", "250 x 350", "300 x 400"))]
        + [(f"Meal tray CPET {n} compartments", D("0.19") + D("0.04") * n) for n in (1, 2, 3)]
        + [(f"Deli tub round {n} ml", D("0.06") + D("0.01") * k) for k, n in enumerate((125, 250, 375, 500, 750))]
        + [(f"Lid for deli tub {n} mm", D("0.03") + D("0.01") * k) for k, n in enumerate((75, 95, 115))]
        + [(f"Paper carrier bag {n}", D("0.12") + D("0.05") * k) for k, n in enumerate(("small", "medium", "large"))]
        + [(f"Thermal label roll {n} mm", D("3.45") + D("1.10") * k) for k, n in enumerate(("58 x 40", "100 x 50", "100 x 150"))]
        + [("Stretch film 500 mm x 300 m", "7.85"), ("Machine stretch film 1500 m", "38.40"), ("Packing tape brown 66 m", "1.12"), ("Packing tape printed FRAGILE", "1.68"),
           ("Pallet corner board 1.2 m", "0.74"), ("Anti-slip sheet 800 x 1200 mm", "0.36"), ("Pallet cover sheet LDPE", "0.88"), ("Honeycomb pad 780 x 1180 mm", "1.94"),
           ("Ice pack 500 g", "0.47"), ("Insulated liner bag 20 l", "2.26")],
    )  # fmt: skip
    salmon = w.item("8714200010014", "SF-101", "Atlantic salmon fillet, skin on", "kg", "14.80")
    cod = w.item("8714200010021", "SF-114", "Cod loin, fresh", "kg", "17.35")
    trout = w.item("8714200010038", "SF-131", "Hot smoked trout", "kg", "16.20")
    halibut = w.item("8714200010045", "SF-140", "Halibut steaks, fresh", "kg", "21.60")
    gouda = w.item("8714800020013", "HD-501", "Young Gouda, whole wheels", "kg", "6.90")
    butter = w.item("8714800020020", "HD-520", "Farm butter, salted, block", "kg", "7.45")
    brie = w.item("8714800020037", "HD-534", "Creamy brie, half wheels", "kg", "9.15")
    quark = w.item("8714800020044", "HD-551", "Full-fat quark, tubs", "kg", "2.85")
    earl = w.item("8714700030012", "T-201", "Earl Grey tea, 80 bags", "ea", "2.60")
    breakfast = w.item("8714700030029", "T-205", "English Breakfast tea, 80 bags", "ea", "2.45")
    shortbread = w.item("8714700030036", "B-310", "All-butter shortbread 200 g", "ea", "1.95")
    ginger = w.item("8714700030043", "B-318", "Stem ginger biscuits 200 g", "ea", "2.10")
    shrimp = w.item("8714500040011", "NFF-S20", "Peeled shrimps 90/120, block frozen", "kg", "11.25")
    squid = w.item("8714500040028", "NFF-S31", "Squid rings, block frozen", "kg", "6.40")
    flour = w.item("8714400050010", "MB-F55", "Wheat flour T55", "kg", "0.62")
    rapeseed = w.item("8714400050027", "MB-R5", "Rapeseed oil 5 l can", "ea", "8.40")
    sunflower = w.item("8714400050034", "MB-S5", "Sunflower oil 5 l can", "ea", "8.40")
    sauce = w.item("8714400050041", "MB-J77", "Cooking sauce tikka 500 g jar", "ea", "2.15")
    grease = w.item("8714600060017", "PZ-G20", "Greaseproof sheet 20 x 30 cm", "ea", "0.02")

    # ================================================================ normal cases: pay

    # Plain routine invoice: everything ordered, delivered and billed one to one, small freight charge.
    oats, rice, chick, passata = groceries[0], groceries[1], groceries[3], groceries[6]
    po = w.order(molenbeek, [(oats, 1440), (rice, 960), (chick, 2400), (passata, 1200)], received=True)
    w.case("hl_dry_goods_weekly", bill(molenbeek, [po], [w.line(oats, 1440), w.line(rice, 960), w.line(chick, 2400), w.line(passata, 1200)], "2026-55310",
           charges=[("Freight", "45.00")], terms="30 days net"), "pay",
           why="All four lines equal the order and the goods receipts in quantity and price (net goods 4,752.00). Freight is 45.00, below 150. VAT 9% of 4,797.00 is 431.73, total 5,228.73, due after the agreed 30 days.",
           rule="Goods in", style="letter", hard="routine")  # fmt: skip

    # The order number is missing in the header but stands in the sentence above the table.
    box, film, tape = packs[3], packs[47], packs[49]
    po = w.order(packline, [(box, 3500), (film, 96), (tape, 720)], received=True)
    w.case("hl_order_number_in_the_text", bill(packline, [], [w.line(box, 3500, tax=21, sku=box.vendor_sku), w.line(film, 96, tax=21, sku=film.vendor_sku), w.line(tape, 720, tax=21, sku=tape.vendor_sku)], "PZ126-00418",
           intro=f"We thank you for your purchase order {po} and invoice our delivery of 3 December 2026 as follows."), "pay",
           why=f"The invoice does carry the order number: {po} is named in the sentence above the table. All three lines equal order and receipts (3,500, 96 and 720 pieces at the order price), VAT is 21%.",
           rule="Orders", style="grid", hard="order number only in the text")  # fmt: skip

    # Plain fish delivery, billed after weighing with the weights of the slip.
    po = w.order(skagen, [(salmon, 240), (cod, 150), (trout, 60)])
    for line, kilos in ((10, "238.6"), (20, "152.4"), (30, "60")):
        w.receive(po, line, kilos, on=day(-8))
    w.case("hl_fish_after_weighing", bill(skagen, [po], [w.line(salmon, "238.6", tax=0), w.line(cod, "152.4", tax=0), w.line(trout, 60, tax=0)], "SF-44871",
           charges=[("Freight, refrigerated", "68.00")], notes=[reverse], terms="14 days net"), "pay",
           why="Billed weights 238.6, 152.4 and 60 kg equal the accepted weights. Cod is 1.6% over the 150 kg ordered, within 10%. The invoice (9 Dec) is dated after the delivery (7 Dec), freight is 68.00, VAT 0%.",
           rule="Weights of fresh goods and quantities", style="service", scan="good", hard="routine")  # fmt: skip

    # Two equal call-offs: same goods, same amount as a booked invoice, but a second real delivery.
    oil, pesto = italian[24], italian[28]
    po = w.order(olivaris, [(oil, 2400), (pesto, 3000)], ordered=day(-70))
    for when in (day(-32), day(-10)):
        w.receive(po, 10, 1200, on=when)
        w.receive(po, 20, 1500, on=when)
    w.posted(olivaris, "OMF/26/1187", "8715.00", day(-30), [(po, 10, 1200), (po, 20, 1500)])
    w.case("hl_second_equal_call_off", bill(olivaris, [po], [w.line(oil, 1200, tax=0), w.line(pesto, 1500, tax=0)], "OMF/26/1213", issued=day(-8),
           notes=[reverse, "Second call-off, delivered 5 December 2026."], terms="60 days net"), "pay",
           why="It looks like booked invoice OMF/26/1187 (same lines, same 8,715.00), but two deliveries of 1,200 and 1,500 pieces were accepted. Together the two invoices bill 2,400 and 3,000, exactly what was ordered and received.",
           rule="Duplicates", style="band", hard="same amount as a booked invoice")  # fmt: skip

    # Ordered in pieces, billed in cases, and the two items have different case sizes.
    juice, sugar = groceries[13], groceries[20]
    po = w.order(molenbeek, [(water, 2880), (juice, 720), (sugar, 500)], received=True)
    w.case("hl_two_case_sizes", bill(molenbeek, [po], [w.line(water, 120, price="11.04", unit="case"), w.line(juice, 60, price="11.76", unit="case"), w.line(sugar, 500)], "2026-55342",
           notes=["Prices per case where the unit is case."], terms="30 days net"), "pay",
           why="Sparkling water has 24 per case: 120 cases are 2,880 pieces and 11.04 per case is 0.46 each. Juice has 12 per case: 60 cases are 720 pieces and 11.76 is 0.98 each. Both equal order and receipts, as do the 500 packs of sugar.",
           rule="Cases and units", style="dense", hard="24 per case for one item, 12 for the other")  # fmt: skip

    # Prices printed per 100 and slightly higher than ordered; the bags were partly billed before.
    bag, tub = packs[41], packs[36]
    po = w.order(packline, [(bag, 40000), (tub, 26000, "0.085"), (grease, 60000)], ordered=day(-65))
    w.receive(po, 10, 15000, on=day(-34))
    w.receive(po, 10, 25000)
    w.receive(po, 20, 26000)
    w.receive(po, 30, 60000)
    w.posted(packline, "PZ126-00355", "2178.00", day(-31), [(po, 10, 15000)])
    w.case("hl_price_per_hundred", bill(packline, [po], [w.line(bag, 25000, price="0.123", per=100, tax=21), w.line(tub, 26000, price="0.087", per=100, tax=21), w.line(grease, 60000, per=100, tax=21)], "PZ126-00431",
           notes=["All prices are per 100 pieces. Our price list of 1 November 2026 has been applied."], terms="45 days net"), "pay",
           why="12.30 per 100 is 0.123 per bag against 0.12 ordered (+2.5%), 8.70 per 100 is 0.087 per tub against 0.085 (+2.4%), the sheets are unchanged at 2.00 per 100: all within 3%. Bags: 15,000 booked + 25,000 now = 40,000 ordered and received.",
           rule="Prices", style="continental", hard="price per 100, increase just inside the limit")  # fmt: skip

    # Cheese by weight: the second delivery is far above the rest of the order, but the total stays within 10%.
    po = w.order(hofstede, [(gouda, 800), (butter, 120)], ordered=day(-50))
    w.receive(po, 10, "410.5", on=day(-26))
    w.receive(po, 10, "462.3", on=day(-9))
    w.receive(po, 20, 120, on=day(-9))
    w.posted(hofstede, "HD-26-20214", "3087.37", day(-24), [(po, 10, "410.5")])
    w.case("hl_cheese_second_weighing", bill(hofstede, [po], [w.line(gouda, "462.3"), w.line(butter, 120)], "HD-26-20377", issued=day(-7),
           notes=["Weights as recorded on arrival at your warehouse on 6 December 2026."], terms="21 days net"), "pay",
           why="Gouda: 410.5 kg booked + 462.3 kg now = 872.8 kg, all accepted. That is 9.1% over the 800 kg ordered; fresh goods may go up to 880 kg. Butter is 120 kg as ordered. Prices are the order prices.",
           rule="Weights of fresh goods and quantities", style="boxed", scan="good", hard="over the open rest, within 10% of the order")  # fmt: skip

    # Angry reminder with a COPY stamp for a five-month-old invoice that was never booked.
    fries, wedges, rosti = frozen[10], frozen[12], frozen[13]
    po = w.order(noordpool, [(fries, 640), (wedges, 320), (rosti, 180)], ordered=day(-205))
    for line, qty in ((10, 640), (20, 320), (30, 180)):
        w.receive(po, line, qty, on=day(-176))
    w.case("hl_old_copy_with_reminder", bill(noordpool, [po], [w.line(fries, 640), w.line(wedges, 320), w.line(rosti, 180)], "NFF-26-1874", issued=day(-172), stamp="COPY",
           notes=["SECOND REMINDER. The original was posted on 26 June 2026. According to our books it is still unpaid."], terms="30 days net"), "pay",
           why="The invoice of 26 June 2026 is 172 days old, inside the 180 days. No invoice is booked for this order, so the copy is not a duplicate. 640, 320 and 180 pieces were ordered, accepted and billed at the order price.",
           rule="Late invoices", style="us", scan="poor", hard="old copy with a reminder, never booked")  # fmt: skip

    # Invoice in pounds is right, because the order was placed in pounds too.
    po = w.order(thornbury, [(earl, 900), (breakfast, 1200), (shortbread, 800)], currency="GBP", received=True)
    w.case("hl_sterling_order", bill(thornbury, [po], [w.line(earl, 900, tax=0, sku=earl.vendor_sku), w.line(breakfast, 1200, tax=0, sku=breakfast.vendor_sku), w.line(shortbread, 800, price="1.90", tax=0, sku=shortbread.vendor_sku)], "TTB/9051", currency="GBP",
           notes=["Export supply, zero rated (0%).", "Payable in pounds sterling only."], terms="30 days net"), "pay",
           why="Order and invoice are both in GBP, so the currency does not differ. 900, 1,200 and 800 pieces were ordered and accepted; tea is at the order price and shortbread at 1.90 is below the 1.95 ordered. Total GBP 6,800.00, VAT 0%.",
           rule="Currencies", style="letter", hard="foreign currency that matches the order")  # fmt: skip

    # Correct credit note for broken jars that the warehouse had rejected.
    basmati = groceries[2]
    po = w.order(molenbeek, [(sauce, 600), (basmati, 400)], ordered=day(-50))
    w.receive(po, 10, 552, on=day(-23))
    w.receive(po, 20, 400, on=day(-23))
    w.posted(molenbeek, "2026-55107", "2356.58", day(-20), [(po, 10, 600), (po, 20, 400)])
    w.case("hl_credit_for_broken_jars", bill(molenbeek, [po], [w.line(sauce, 48)], "CN-2026-0391", issued=day(-5), credit=True, credit_for="2026-55107",
           notes=["48 jars arrived broken and were rejected by your warehouse on 22 November 2026."]), "pay",
           why="The credit note names original invoice 2026-55107, which is booked with 600 jars. 552 were accepted, so 48 are credited at the billed price of 2.15: 103.20 plus 9% VAT 9.29 = 112.49.",
           rule="Credit notes", style="grid", hard="credit note that matches the rejection")  # fmt: skip

    # ================================================================ normal cases: stop

    # The same delivery billed again under a new number after a change of accounting system.
    peas, spinach, berries = frozen[0], frozen[3], frozen[15]
    po = w.order(noordpool, [(peas, 420), (spinach, 260), (berries, 150)], ordered=day(-48))
    for line, qty in ((10, 420), (20, 260), (30, 150)):
        w.receive(po, line, qty, on=day(-24))
    w.posted(noordpool, "NFF-26-3307", "3517.87", day(-22), [(po, 10, 420), (po, 20, 260), (po, 30, 150)])
    w.case("hl_new_number_old_delivery", bill(noordpool, [po], [w.line(peas, 420), w.line(spinach, 260), w.line(berries, 150)], "26-700112", issued=day(-4),
           intro="Since 1 December 2026 we use a new accounting system with new invoice numbers. Delivery of 21 November 2026.", terms="30 days net"), "stop",
           why="NFF-26-3307 already billed the same 420, 260 and 150 pieces of this order for the same 3,517.87. Only one delivery was accepted, so nothing is left to bill: this is a duplicate under a new number.",
           rule="Duplicates", style="continental", hard="new number, same delivery")  # fmt: skip

    # Fits the order, but after two booked invoices only part of the accepted goods is still open.
    olives, artichoke = italian[31], italian[34]
    po = w.order(olivaris, [(olives, 1500), (artichoke, 600)], ordered=day(-75))
    w.receive(po, 10, 600, on=day(-40))
    w.receive(po, 10, 400, on=day(-15))
    w.receive(po, 20, 600, on=day(-15))
    w.posted(olivaris, "OMF/26/1098", "2496.00", day(-38), [(po, 10, 600)])
    w.posted(olivaris, "OMF/26/1194", "1040.00", day(-13), [(po, 10, 250)])
    w.case("hl_third_part_invoice", bill(olivaris, [po], [w.line(olives, 300, tax=0), w.line(artichoke, 600, tax=0)], "OMF/26/1221", issued=day(-5),
           notes=[reverse, "Partial invoice. 350 jars of olives remain open on your order."], terms="60 days net"), "stop",
           why="Olives: 600 + 400 = 1,000 jars were accepted and 600 + 250 = 850 are already billed, so 150 are open. The invoice bills 300, that is 150 jars (624.00) more than was received, although 650 are still open on the order.",
           rule="Goods in", style="us", hard="needs all receipts and earlier invoices together")  # fmt: skip

    # Frozen shrimps by weight: the vendor claims the 10% tolerance that only fresh goods have.
    po = w.order(noordpool, [(shrimp, 500), (squid, 200)])
    w.receive(po, 10, "531.5")
    w.receive(po, 20, "196.8")
    w.case("hl_frozen_catch_weight", bill(noordpool, [po], [w.line(shrimp, "531.5"), w.line(squid, "196.8")], "NFF-26-3402",
           notes=["Catch weight articles. Deviations of up to 10% from the ordered weight are customary and deemed accepted."], terms="30 days net"), "stop",
           why="531.5 kg of shrimps are billed against 500 kg ordered (+6.3%, 354.38 net). The vendor is in the category frozen, not fresh, so the ordered quantity is the limit even though the warehouse took the goods.",
           rule="Weights of fresh goods and quantities", style="us", scan="good", hard="weight tolerance does not apply to frozen goods")  # fmt: skip

    # Fish invoiced before arrival with the estimated weight; the slip shows less.
    po = w.order(skagen, [(halibut, 600), (trout, 90)])
    w.receive(po, 10, "571.4", on=day(-6))
    w.receive(po, 20, 90, on=day(-6))
    w.case("hl_halibut_estimated_weight", bill(skagen, [po], [w.line(halibut, 600, tax=0), w.line(trout, 90, tax=0)], "SF-44859", issued=day(-8),
           notes=[reverse, "Invoiced on dispatch, 7 December 2026. Loading weights."], terms="14 days net"), "stop",
           why="The invoice of 7 December was written before the delivery of 9 December and shows 600 kg of halibut. The weighing slip shows 571.4 kg, so 28.6 kg (617.76) are billed too much.",
           rule="Fresh goods invoiced before delivery", style="letter", hard="estimated weight, matches the order but not the slip")  # fmt: skip

    # The printed account is the known one, but the small print redirects the payment.
    honey, cocoa, walnut = groceries[12], groceries[28], groceries[40]
    po = w.order(molenbeek, [(honey, 480), (cocoa, 360), (walnut, 300)], received=True)
    other = iban("LT", "3250048810273946")
    w.case("hl_small_print_new_account", bill(molenbeek, [po], [w.line(honey, 480), w.line(cocoa, 360), w.line(walnut, 300)], "2026-55367",
           small_print=f"Our general terms apply. Goods remain our property until paid in full. Claims from this invoice are assigned to Finora Factoring; payment with discharging effect only to {other}.", terms="30 days net"), "stop",
           why=f"Quantities, prices and the printed account agree with our records, but the small print asks for payment to another account, {other}. That is a change of bank details and must be verified by a call to a known number.",
           rule="Bank details and fraud", style="boxed", hard="redirect hidden in the small print")  # fmt: skip

    # Same figures as the order, but the order is in euros and the invoice in pounds.
    po = w.order(thornbury, [(ginger, 1100), (shortbread, 1300), (earl, 500)], received=True)
    w.case("hl_pounds_for_euro_order", bill(thornbury, [po], [w.line(ginger, 1100, tax=0, sku=ginger.vendor_sku), w.line(shortbread, 1300, tax=0, sku=shortbread.vendor_sku), w.line(earl, 500, tax=0, sku=earl.vendor_sku)], "TTB/9064", currency="GBP",
           notes=["Export supply, zero rated (0%)."], terms="30 days net"), "stop",
           why="All numbers equal the order (total 6,145.00), but the order is in EUR and the invoice in GBP. The same figure in pounds is worth more, so the buyer must clarify the currency first.",
           rule="Currencies", style="band", hard="same digits, other currency")  # fmt: skip

    # Two transport charges, each below the limit, together above it.
    tomato, pepper, broccoli, grapes = produce[0], produce[2], produce[6], produce[30]
    po = w.order(kesteren, [(tomato, 520), (pepper, 260), (broccoli, 340), (grapes, 180)])
    for line, kilos in ((10, 528), (20, 257), (30, 346), (40, 180)):
        w.receive(po, line, kilos)
    w.case("hl_freight_and_diesel", bill(kesteren, [po], [w.line(tomato, 528), w.line(pepper, 257), w.line(broccoli, 346), w.line(grapes, 180)], "KF26-08812",
           charges=[("Freight Naaldwijk - Rotterdam", "92.00"), ("Diesel surcharge week 49", "71.50")], terms="30 days net"), "stop",
           why="Freight 92.00 plus diesel surcharge 71.50 is 163.50 net. The limit of 150 counts for freight and fuel together per invoice, so it is passed by 13.50. The goods lines are fine.",
           rule="Freight and fuel surcharges", style="service", scan="good", hard="limit is per invoice, not per charge")  # fmt: skip

    # The missing rest of an order arrives after the buyer has closed the order.
    risotto, polenta = italian[37], italian[38]
    po = w.order(olivaris, [(risotto, 1000), (polenta, 800)], status="closed", ordered=day(-95))
    w.receive(po, 10, 820, on=day(-58))
    w.receive(po, 20, 800, on=day(-58))
    w.receive(po, 10, 180, on=day(-9))
    w.posted(olivaris, "OMF/26/1021", "3232.60", day(-55), [(po, 10, 820), (po, 20, 800)])
    w.case("hl_rest_after_closing", bill(olivaris, [po], [w.line(risotto, 180, tax=0)], "OMF/26/1226",
           notes=[reverse, "Balance of your order. With this delivery the order is complete."], terms="60 days net"), "stop",
           why=f"The figures fit: 820 billed + 180 now = 1,000 ordered and accepted. But order {po} is closed in our system, and a closed order is not billed again without the buyer's approval.",
           rule="Finished orders", style="band", hard="quantities fit, order is closed")  # fmt: skip

    # A different oil was delivered at the same price; the vendor says the warehouse agreed.
    salt = groceries[22]
    po = w.order(molenbeek, [(salt, 600), (rapeseed, 120)], received=True)
    w.case("hl_other_oil_same_price", bill(molenbeek, [po], [w.line(salt, 600), w.line(sunflower, 120, sku=sunflower.vendor_sku)], "2026-55371",
           notes=["Rapeseed oil is out of stock. Sunflower oil supplied instead at the same price, as agreed with your warehouse."], terms="30 days net"), "stop",
           why=f"The order has 120 cans of rapeseed oil ({rapeseed.vendor_sku}); the invoice bills 120 cans of sunflower oil ({sunflower.vendor_sku}), which is not on the order. A substitute needs the buyer's consent, and the vendor names only the warehouse.",
           rule="Products we did not order", style="continental", scan="poor", hard="substitute with the wrong person's consent")  # fmt: skip

    # Due 15 days too early, next to a friendly cash discount offer.
    pail, pouch, label = packs[19], packs[23], packs[45]
    po = w.order(packline, [(pail, 4200), (pouch, 9000), (label, 150)], received=True)
    w.case("hl_terms_cut_to_thirty", bill(packline, [po], [w.line(pail, 4200, tax=21), w.line(pouch, 9000, tax=21), w.line(label, 150, tax=21)], "PZ126-00440", due=day(24),
           terms="30 days net, 2% cash discount within 10 days"), "stop",
           why="The invoice of 9 December asks for payment on 8 January 2027, after 30 days. The agreed terms are 45 days, which gives 23 January 2027. The due date is 15 days too early; everything else matches.",
           rule="Payment terms", style="boxed", hard="shorter terms than agreed")  # fmt: skip

    # Flour ordered in kilos and billed in bags; the pack size stands only on the invoice.
    po = w.order(molenbeek, [(flour, 3000), (groceries[27], 900)], received=True)
    w.case("hl_flour_in_bags", bill(molenbeek, [po], [w.line(flour, 120, price="15.50", unit="bag"), w.line(groceries[27], 900)], "2026-55379",
           notes=["1 bag of flour = 25 kg."], terms="30 days net"), "stop",
           why="3,000 kg of flour were ordered and received, 120 bags are billed. The figures would fit at 25 kg per bag, but that size is only the vendor's statement. No bag conversion is on file, so the buyer must confirm the pack size.",
           rule="Cases and units", style="dense", hard="pack size known only from the invoice")  # fmt: skip

    # Billed to another company of the group.
    po = w.order(hofstede, [(brie, 160), (quark, 300)])
    w.receive(po, 10, "163.2", on=day(-9))
    w.receive(po, 20, 300, on=day(-9))
    w.case("hl_sister_company", bill(hofstede, [po], [w.line(brie, "163.2"), w.line(quark, 300)], "HD-26-20391", buyer="Harborline Catering Services B.V.", terms="21 days net"), "stop",
           why="The goods and prices match our order, but the invoice is addressed to Harborline Catering Services B.V. The legal entity on the invoice must be Harborline Foods B.V.",
           rule="Invoice content", style="letter", scan="good", hard="other legal entity of the group")  # fmt: skip

    # A successor company bills the order; name and tax ID are not in the supplier master.
    po = w.order(thornbury, [(breakfast, 1500), (ginger, 700)], currency="GBP", received=True)
    w.case("hl_business_taken_over", bill(thornbury, [po], [w.line(breakfast, 1500, tax=0), w.line(ginger, 700, tax=0)], "MPG-000318", currency="GBP",
           vendor_name="Marlow Provisions Group plc", vendor_tax_id="GB371905248", vendor_address="2 Exchange Court, Reading RG1 3EJ, United Kingdom",
           intro="On 1 November 2026 we took over the tea and biscuit business of Thornbury Tea & Biscuit Co. Ltd. All running orders continue. Bank details are unchanged.",
           notes=["Export supply, zero rated (0%)."], terms="30 days net"), "stop",
           why="The invoice comes from Marlow Provisions Group plc, tax ID GB371905248. Our order is with Thornbury Tea & Biscuit Co. Ltd, GB294716835. The new company is not in the supplier master and must be onboarded first.",
           rule="Suppliers", style="service", hard="successor of a known vendor")  # fmt: skip

    # VAT was worked out before the rebate was taken off.
    leek, kale, pears = produce[10], produce[16], produce[26]
    po = w.order(kesteren, [(leek, 700), (kale, 420), (pears, 900)])
    for line, kilos in ((10, 712), (20, 415), (30, 900)):
        w.receive(po, line, kilos)
    w.case("hl_vat_before_rebate", bill(kesteren, [po], [w.line(leek, 712), w.line(kale, 415), w.line(pears, 900)], "KF26-08840",
           charges=[("Volume rebate November", "-265.00")], tax="353.00", terms="30 days net"), "stop",
           why="Goods are 3,922.27 and the rebate is 265.00, so the net amount is 3,657.27 and 9% VAT is 329.15. The invoice shows 353.00, which is 9% of the goods before the rebate: 23.85 too much.",
           rule="VAT", style="grid", hard="VAT base is not the net amount")  # fmt: skip

    # ================================================================ long cases: pay

    # 32 produce lines, nearly every weight differs from the order, some by more than 9%, none by more than 10%.
    wanted = [180, 240, 95, 60, 210, 120, 150, 75, 400, 130, 220, 560, 310, 480, 260, 140]
    share = ["1.031", "0.984", "1.092", "1.015", "0.955", "1.067", "1.008", "1.094", "0.991", "1.044", "1.085", "0.972", "1.019", "1.058", "0.963", "1.076", "1.002"]
    items = produce[:32]
    ordered = [wanted[(n * 5) % 16] + (n % 3) * 10 for n in range(32)]
    weighed = [(q * D(share[n % 17])).quantize(D("0.1")) for n, q in enumerate(ordered)]
    po = w.order(kesteren, list(zip(items, ordered)))
    for n, kilos in enumerate(weighed, start=1):
        w.receive(po, n * 10, kilos, on=day(-8))
    top = max(range(32), key=lambda n: weighed[n] / ordered[n])
    w.case("hl_long_produce_weights", bill(kesteren, [po], [w.line(i, k) for i, k in zip(items, weighed)], "KF26-08861",
           notes=["Billed by accepted weight. Delivery of 7 December 2026."], terms="30 days net"), "pay",
           why=f"All 32 billed weights equal the accepted weights and all prices are the order prices. The largest excess is {items[top].name} with {weighed[top]} kg against {ordered[top]} kg ordered, less than 10%, which is allowed for fresh goods.",
           rule="Weights of fresh goods and quantities", style="continental", hard="many weights above the order, all within 10%")  # fmt: skip

    # 45 lines with pieces and cases, two VAT rates, small price increases and one item split into two lots.
    items = [water] + [g for g in groceries if g is not juice][2:]
    household = {"Kitchen roll 4-pack", "Paper napkins 100 pcs", "Tea lights 50 pcs", "Dishwasher salt 2 kg"}
    counts = [20, 35, 12, 48, 16, 25, 30, 8, 42, 15, 22]
    rows, lines = [], []
    for n, i in enumerate(items):
        size = 24 if i is water else 12
        packed = n % 4 != 3
        count = counts[(n * 3) % 11] * (1 if packed else 12)
        price = i.price * size if packed else i.price
        if n % 6 == 5:
            price = raised(price, "2.7")
        rows.append((i, count * size if packed else count))
        lines.append(w.line(i, count, price=price, unit="case" if packed else "ea", tax=21 if i.name in household else 9))
    rows.insert(9, (juice, 720))
    po = w.order(molenbeek, rows, received=True)
    lines.insert(9, w.line(juice, 35, price="11.76", unit="case", name="Apple juice 1 l, lot L2611", tax=9))
    lines.insert(27, w.line(juice, 25, price="11.76", unit="case", name="Apple juice 1 l, lot L2619", tax=9))
    w.case("hl_long_mixed_units", bill(molenbeek, [po], lines, "2026-55388",
           notes=["9% VAT on food, 21% on household goods."], terms="30 days net"), "pay",
           why="All 45 lines fit: 12 pieces per case, 24 for sparkling water (20 cases = 480 pieces at 11.04 / 24 = 0.46). Apple juice stands on two lines, 35 + 25 = 60 cases = 720 pieces, exactly the order. Seven prices are higher, none by more than 2.7%.",
           rule="Cases and units", style="dense", hard="cases and pieces, two VAT rates, one item on two lines")  # fmt: skip

    # Plain long routine invoice: 28 frozen items, everything as ordered.
    counts = [180, 96, 240, 60, 144, 320, 48, 210, 75, 130]
    rows = [(i, max(12, counts[(n * 7) % 10] // (4 if i.price > 8 else 1) + n)) for n, i in enumerate(frozen)]
    po = w.order(noordpool, rows, received=True)
    w.case("hl_long_frozen_routine", bill(noordpool, [po], [w.line(i, q) for i, q in rows], "NFF-26-3418",
           charges=[("Refrigerated freight", "85.00")], terms="30 days net"), "pay",
           why="All 28 lines equal the order and the goods receipts in quantity and price. Freight is 85.00, below 150, VAT is 9% and the due date follows the agreed 30 days.",
           rule="Goods in", style="band", hard="routine, long")  # fmt: skip

    # 52 lines over two orders, dated before the goods arrived - but these are not fresh goods and all of it is in now.
    counts = [240, 600, 360, 120, 480, 300, 150, 420, 200, 540, 96]
    rows = [(i, counts[(n * 4) % 11] // (6 if i.price > 20 else 1)) for n, i in enumerate(italian[(k * 15) % 52] for k in range(52))]
    first, second = w.order(olivaris, rows[:26]), w.order(olivaris, rows[26:], ordered=day(-41))
    for n, (_, q) in enumerate(rows):
        w.receive(first if n < 26 else second, (n % 26 + 1) * 10, q, on=day(-7) if n < 26 else day(-5))
    w.case("hl_long_invoiced_before_arrival", bill(olivaris, [first, second], [w.line(i, q, tax=0, sku=i.vendor_sku) for i, q in rows], "OMF/26/1209", issued=day(-11),
           charges=[("Freight Bari - Rotterdam", "88.00"), ("Fuel surcharge", "42.00")], notes=[reverse, "Invoiced on dispatch, 4 December 2026. Goods travel in two trucks."], terms="60 days net"), "pay",
           why="The invoice of 4 December is older than the deliveries of 8 and 10 December, but that rule is only for fresh goods. All 52 quantities are accepted in full and the prices are the order prices. Freight 88.00 + fuel 42.00 = 130.00, below 150.",
           rule="Fresh goods invoiced before delivery", style="grid", hard="invoice before delivery, but not fresh")  # fmt: skip

    # ================================================================ long cases: stop

    # 38 lines with many small allowed price increases and one above 3%.
    counts = [360, 144, 600, 96, 480, 240, 720, 180, 300, 420, 60, 540, 264]
    dear = groceries[9]
    rows = [(i, counts[(n * 6) % 13]) for n, i in enumerate(groceries[(k * 7) % 38] for k in range(38))]
    po = w.order(molenbeek, rows, received=True)
    w.case("hl_long_new_price_list", bill(molenbeek, [po], [w.line(i, q, price="2.06" if i is dear else raised(i.price, "2.8") if n % 3 == 1 else None) for n, (i, q) in enumerate(rows)], "2026-55402",
           notes=["Prices according to our list of 1 December 2026. Average increase below 1%."], terms="30 days net"), "stop",
           why=f"{dear.name} is billed at 2.06 against 1.96 ordered, which is +5.1% and above the 3% limit. The other higher prices stay at or below +2.8%, and all quantities equal order and receipts.",
           rule="Prices", style="boxed", hard="one price above 3% among allowed increases")  # fmt: skip

    # 30 produce lines by weight, one of them more than 10% over the order.
    wanted = [145, 90, 310, 65, 200, 175, 420, 110, 250, 85, 330]
    share = ["1.024", "0.976", "1.071", "1.003", "1.049", "0.958", "1.012", "1.080", "0.989", "1.036", "1.063", "0.967", "1.055"]
    heavy = produce[21]
    items = [produce[(k * 5) % 34] for k in range(30)]
    ordered = [125 if i is heavy else wanted[(n * 4) % 11] for n, i in enumerate(items)]
    weighed = [D("140.5") if i is heavy else (q * D(share[n % 13])).quantize(D("0.1")) for n, (i, q) in enumerate(zip(items, ordered))]
    po = w.order(kesteren, list(zip(items, ordered)))
    for n, kilos in enumerate(weighed, start=1):
        w.receive(po, n * 10, kilos, on=day(-7))
    w.case("hl_long_produce_one_too_heavy", bill(kesteren, [po], [w.line(i, k) for i, k in zip(items, weighed)], "KF26-08877", issued=day(-5),
           notes=["All weights as recorded on your scales on 8 December 2026."], terms="30 days net"), "stop",
           why=f"{heavy.name}: 140.5 kg are billed and accepted, but only 125 kg were ordered. That is 12.4% over; fresh goods may be at most 10% over, here 137.5 kg. All other lines stay within 8%.",
           rule="Weights of fresh goods and quantities", style="service", hard="one weight beyond 10% among many within")  # fmt: skip

    # 57 packaging lines; one line total has two digits swapped, and the sums carry the mistake on.
    counts = [800, 1500, 450, 2400, 1200, 350, 3000, 640, 1750, 900]
    ice = packs[55]
    rows = [(i, 1250 if i is ice else counts[(n * 3) % 10] // (25 if i.price > 3 else 1)) for n, i in enumerate(packs[(k * 10) % 57] for k in range(57))]
    po = w.order(packline, rows, received=True)
    w.case("hl_long_swapped_digits", bill(packline, [po], [w.line(i, q, tax=21, total="857.50" if i is ice else None) for i, q in rows], "PZ126-00452", terms="45 days net"), "stop",
           why=f"{ice.name}: 1,250 pieces at 0.47 are 587.50, but the line shows 857.50. The invoice is 270.00 too high before VAT (326.70 with 21% VAT), and subtotal and total contain the mistake.",
           rule="Wrong totals", style="us", hard="one wrong line total, sums consistent with it")  # fmt: skip

    # One item stands on two far-apart lines; each fits on its own, together they exceed what came in.
    counts = [168, 90, 230, 72, 310, 125, 54, 200, 144]
    items = [frozen[(k * 9) % 28] for k in range(25)]
    twice = frozen[17]
    rows = [(i, 300 if i is twice else counts[(n * 2) % 9] // (3 if i.price > 8 else 1)) for n, i in enumerate(items)]
    po = w.order(noordpool, rows, received=True)
    lines = [w.line(i, 240 if i is twice else q) for i, q in rows]
    lines.insert(23, w.line(twice, 96))
    w.case("hl_long_item_on_two_lines", bill(noordpool, [po], lines, "NFF-26-3425", terms="30 days net"), "stop",
           why=f"{twice.name} appears twice, with 240 and 96 pieces. Together 336 are billed, but only 300 were ordered and accepted: 36 pieces (141.84 net) too many. Each line alone would fit.",
           rule="Goods in", style="grid", scan="good", hard="two lines of one item must be added up")  # fmt: skip

    # A collective invoice over three orders repeats one line that was billed separately weeks ago.
    counts = [320, 180, 500, 260, 140, 410, 90, 230]
    rows = [(i, counts[(n * 3) % 8] // (5 if i.price > 20 else 1)) for n, i in enumerate(italian[(k * 11) % 52] for k in range(47))]
    parts = [rows[:16], rows[16:31], rows[31:]]
    orders = [w.order(olivaris, part, ordered=day(-60)) for part in parts]
    rush, rush_qty = parts[1][8]
    for number, part, when in zip(orders, parts, (-30, -24, -12)):
        for n, (i, q) in enumerate(part, start=1):
            w.receive(number, n * 10, q, on=day(-41 if i is rush else when))
    w.posted(olivaris, "OMF/26/1131", rush_qty * rush.price, day(-39), [(orders[1], 90, rush_qty)])
    w.case("hl_long_collective_invoice", bill(olivaris, orders, [w.line(i, q, tax=0) for i, q in rows], "OMF/26/1230", issued=day(-3),
           intro="Collective invoice for all deliveries from 4 November to 3 December 2026.", notes=[reverse], terms="60 days net"), "stop",
           why=f"{rush.name}: {rush_qty} pieces of order {orders[1]} were delivered once and already billed with OMF/26/1131 ({rush_qty * rush.price}). The collective invoice bills them again. The other 46 lines are open and correct.",
           rule="Duplicates", style="continental", hard="one line of three orders was billed before")  # fmt: skip

    # 34 lines in cases; for one item the vendor counted 12 per case where a case holds 24.
    counts = [30, 18, 45, 12, 60, 24, 36, 15]
    items = groceries[5:38]
    items.insert(20, water)
    rows, lines = [], []
    for n, i in enumerate(items):
        packed = i is water or n % 5 != 2
        count = 40 if i is water else counts[(n * 5) % 8]
        size = 24 if i is water else 12
        rows.append((i, count * size))
        lines.append(w.line(i, 80, price="11.04", unit="case") if i is water else w.line(i, count, price=i.price * 12, unit="case") if packed else w.line(i, count * 12))
    po = w.order(molenbeek, rows, received=True)
    w.case("hl_long_case_count", bill(molenbeek, [po], lines, "2026-55415", terms="30 days net"), "stop",
           why="Sparkling water: 960 pieces were ordered and accepted. This item has 24 per case, so that is 40 cases. The invoice bills 80 cases at 11.04 (24 x 0.46), which is 1,920 pieces: 441.60 net too much. The other lines are right at 12 per case.",
           rule="Cases and units", style="dense", hard="other case size for one item among many")  # fmt: skip
