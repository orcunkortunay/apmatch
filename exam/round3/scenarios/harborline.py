"""Round 3 exam cases for Harborline Foods B.V. (food wholesale, EUR, three-way match)."""

from __future__ import annotations

from decimal import Decimal

from exam.world import World, cents, iban


def scenarios(w: World) -> None:
    D, day = Decimal, w.day

    # ------------------------------------------------------------------ vendors
    fish = w.vendor("V-61010", "Zilverkust Versvis B.V.", "NL813402716B01", country="NL", category="fresh", terms=14)
    veg = w.vendor("V-61020", "Polderhof Groente en Fruit B.V.", "NL820577341B01", country="NL", category="fresh", terms=21)
    bird = w.vendor("V-61030", "Ardenne Volaille S.A.", "BE0468213975", country="BE", category="fresh", terms=14)
    spain = w.vendor("V-61040", "Molino Santa Brigida S.L.", "ESB41973062", country="ES", category="ambient", terms=45)
    dry = w.vendor("V-61050", "Hofstede Kruideniersgroothandel B.V.", "NL806931458B01", country="NL", category="ambient", terms=30,
                   aliases="Hofstede Horeca Direct")  # fmt: skip
    uk = w.vendor("V-61060", "Brackenfield Preserves Ltd", "GB318604927", country="GB", category="ambient", terms=30)
    ice = w.vendor("V-61070", "Nordlys Frost A/S", "DK31847205", country="DK", category="frozen", terms=30)
    pack = w.vendor("V-61080", "Karton & Folie Twente B.V.", "NL857310624B01", country="NL", category="packaging", terms=30)

    home = {
        fish.id: "Trawlerkade 212, 1976 CB IJmuiden, Netherlands",
        veg.id: "Middenweg 48, 1703 RD Heerhugowaard, Netherlands",
        bird.id: "Rue des Fermes 17, 6600 Bastogne, Belgium",
        spain.id: "Camino del Molino 5, 41500 Alcala de Guadaira, Spain",
        dry.id: "Industrieweg 90, 3044 AT Rotterdam, Netherlands",
        uk.id: "Unit 6, Orchard Park, Hereford HR2 6JT, United Kingdom",
        ice.id: "Havnegade 31, 9900 Frederikshavn, Denmark",
        pack.id: "Textielstraat 14, 7575 CA Oldenzaal, Netherlands",
    }
    vat = {bird.id: 0, spain.id: 0, uk.id: 0, ice.id: 0, pack.id: 21, fish.id: 9, veg.id: 9, dry.id: 9}
    eu_note = "VAT-exempt intra-Community supply, Art. 138 Directive 2006/112/EC. VAT to be accounted for by the customer."
    uk_note = "Export of goods from Great Britain, zero-rated for UK VAT."

    # ------------------------------------------------------------------ small helpers
    def ean(n: int) -> str:
        body = f"872{n:09d}"
        return body + str(-sum(int(ch) * (3 if i % 2 else 1) for i, ch in enumerate(body)) % 10)

    def shelf(prefix: str, base: int, table: list[tuple]) -> list:
        """(name, unit, price) -> items with our 13-digit number and the vendor's own number."""
        return [w.item(ean(base + 7 * i), f"{prefix}{1001 + 13 * i}", name, unit, price) for i, (name, unit, price) in enumerate(table)]

    def ln(v, item, qty, price=None, **k):
        k.setdefault("tax", vat[v.id])
        return w.line(item, qty, price, **k)

    def bill(v, orders, lines, number, **k):
        k.setdefault("vendor_address", home[v.id])
        k.setdefault("terms", f"{v.terms} days net")
        return w.invoice(v, orders, lines, number, **k)

    def book(v, number, on, rows, currency=None):
        """Book an earlier invoice at order prices. rows: (order, order line, item, quantity)."""
        net = sum((cents(D(str(q)) * item.price) for _, _, item, q in rows), D(0))
        w.posted(v, number, net + cents(net * vat[v.id] / 100), on, [(po, line, q) for po, line, _, q in rows], currency=currency)

    # ------------------------------------------------------------------ items
    cod, plaice, mussel, haddock, salmon, shrimp = shelf("ZV-", 401000, [
        ("Cod loin, skinless", "kg", "17.85"), ("Plaice, whole, gutted", "kg", "6.90"), ("Mussels, jumbo", "kg", "3.15"),
        ("Haddock fillet, skin on", "kg", "12.60"), ("Salmon side, trim D", "kg", "13.40"), ("Brown shrimps, peeled", "kg", "24.80"),
    ])  # fmt: skip

    greens = shelf("P", 402000, [
        ("Vine tomatoes", "kg", "1.92"), ("Cherry tomatoes", "kg", "3.45"), ("Beef tomatoes", "kg", "2.10"), ("Red bell peppers", "kg", "2.35"),
        ("Yellow bell peppers", "kg", "2.48"), ("Aubergines", "kg", "1.86"), ("Courgettes", "kg", "1.42"), ("Cucumbers", "ea", "0.48"),
        ("Iceberg lettuce", "ea", "0.79"), ("Lollo rosso lettuce", "ea", "0.92"), ("Baby spinach", "kg", "5.80"), ("Rocket", "kg", "8.40"),
        ("Lamb's lettuce", "kg", "9.10"), ("Red onions", "kg", "0.88"), ("Yellow onions", "kg", "0.64"), ("Shallots", "kg", "2.75"),
        ("Garlic, peeled", "kg", "6.20"), ("Leeks", "kg", "1.24"), ("Carrots, washed", "kg", "0.72"), ("Parsnips", "kg", "1.65"),
        ("Celeriac", "ea", "1.15"), ("Celery stalks", "ea", "0.98"), ("White cabbage", "kg", "0.58"), ("Red cabbage", "kg", "0.66"),
        ("Pointed cabbage", "kg", "1.05"), ("Broccoli", "kg", "2.30"), ("Cauliflower", "ea", "1.72"), ("Brussels sprouts", "kg", "1.95"),
        ("Green beans", "kg", "3.60"), ("Mangetout", "kg", "5.15"), ("Chestnut mushrooms", "kg", "3.85"), ("White mushrooms", "kg", "3.10"),
        ("Oyster mushrooms", "kg", "6.45"), ("Table potatoes", "kg", "0.52"), ("Baby potatoes", "kg", "1.18"), ("Sweet potatoes", "kg", "1.34"),
        ("Conference pears", "kg", "1.48"), ("Elstar apples", "kg", "1.26"), ("Eggs, barn, size M", "ea", "0.158"),
    ])  # fmt: skip
    tomato, pepper, cucumber, lettuce, leek, eggs = greens[0], greens[3], greens[7], greens[8], greens[17], greens[38]

    poultry = shelf("AV", 403000, [
        ("Chicken breast fillet", "kg", "6.42"), ("Chicken thigh fillet", "kg", "5.35"), ("Chicken drumsticks", "kg", "2.48"), ("Chicken wings", "kg", "2.65"),
        ("Whole chicken 1.3 kg", "kg", "3.28"), ("Chicken legs, back on", "kg", "2.72"), ("Chicken supreme, skin on", "kg", "7.10"),
        ("Chicken inner fillets", "kg", "6.95"), ("Chicken carcasses for stock", "kg", "0.65"), ("Chicken livers", "kg", "1.95"),
        ("Chicken mince", "kg", "4.15"), ("Corn-fed chicken, whole", "kg", "4.90"), ("Corn-fed chicken supreme", "kg", "9.85"),
        ("Poussin 450 g", "kg", "6.60"), ("Turkey breast, whole", "kg", "7.25"), ("Turkey escalope", "kg", "8.90"), ("Turkey thigh, boneless", "kg", "5.10"),
        ("Turkey drumsticks", "kg", "2.20"), ("Turkey mince", "kg", "4.85"), ("Turkey, diced", "kg", "6.35"), ("Duck breast, female", "kg", "13.60"),
        ("Duck legs", "kg", "6.80"), ("Whole duck", "kg", "6.15"), ("Duck livers", "kg", "8.75"), ("Guinea fowl, whole", "kg", "7.90"),
        ("Guinea fowl supreme", "kg", "12.40"), ("Quail, whole", "kg", "11.20"), ("Rabbit legs", "kg", "10.75"), ("Rabbit saddle", "kg", "14.30"),
        ("Goose legs", "kg", "9.40"),
    ])  # fmt: skip

    pantry = shelf("MSB/", 404000, [
        ("Extra virgin olive oil, tin 5 l", "ea", "31.50"), ("Extra virgin olive oil, bottle 1 l", "ea", "7.15"), ("Refined olive oil, tin 5 l", "ea", "26.80"),
        ("Olive pomace oil, tin 5 l", "ea", "19.90"), ("Arbequina olive oil 500 ml", "ea", "5.60"), ("Sherry vinegar 750 ml", "ea", "3.35"),
        ("Balsamic cream 500 ml", "ea", "2.90"), ("Manzanilla olives, pitted, tin 2.5 kg", "ea", "8.70"), ("Gordal olives, tub 2 kg", "ea", "11.35"),
        ("Black olives, sliced, tin 3 kg", "ea", "7.95"), ("Capers in brine, jar 1 kg", "ea", "6.25"), ("Caperberries, jar 1 kg", "ea", "7.40"),
        ("Artichoke hearts, tin 2.5 kg", "ea", "9.40"), ("Piquillo peppers, tin 2.5 kg", "ea", "12.10"), ("Roasted red peppers, tin 3 kg", "ea", "8.85"),
        ("White asparagus, tin 800 g", "ea", "4.95"), ("Cooked chickpeas, tin 3 kg", "ea", "3.80"), ("Cooked white beans, tin 3 kg", "ea", "4.05"),
        ("Cooked lentils, tin 3 kg", "ea", "3.95"), ("Tomate frito, tin 2.6 kg", "ea", "4.45"), ("Crushed tomatoes, tin 5 kg", "ea", "5.70"),
        ("Sun-dried tomatoes, tub 1 kg", "ea", "9.65"), ("Tuna in sunflower oil, tin 1.7 kg", "ea", "11.90"), ("Anchovy fillets, tin 550 g", "ea", "10.20"),
        ("Sardines in olive oil, tin 900 g", "ea", "7.75"), ("Smoked paprika, sweet, tin 750 g", "ea", "8.30"), ("Smoked paprika, hot, tin 750 g", "ea", "8.30"),
        ("Saffron threads, tin 10 g", "ea", "24.50"), ("Bomba rice, bag 5 kg", "ea", "16.90"), ("Round grain rice, bag 5 kg", "ea", "7.60"),
        ("Fideo noodles, bag 5 kg", "ea", "8.15"), ("Marcona almonds, roasted, bag 1 kg", "ea", "15.80"), ("Quince paste, block 1 kg", "ea", "5.25"),
        ("Rosemary honey, jar 1 kg", "ea", "8.95"), ("Garlic paste, jar 1 kg", "ea", "4.60"),
    ])  # fmt: skip

    bulk_table = [
        ("Basmati rice, bag 5 kg", "8.95", 9), ("Jasmine rice, bag 10 kg", "15.40", 9), ("Arborio rice, bag 5 kg", "11.60", 9), ("Penne rigate, bag 3 kg", "4.10", 9),
        ("Spaghetti, bag 3 kg", "4.05", 9), ("Fusilli tricolore, bag 3 kg", "4.55", 9), ("Couscous, bag 5 kg", "7.80", 9), ("Bulgur, coarse, bag 5 kg", "7.35", 9),
        ("Dishwasher detergent, can 10 l", "23.80", 21), ("Red lentils, bag 5 kg", "9.70", 9), ("Chickpeas, tin 2.6 kg", "3.45", 9), ("Kidney beans, tin 2.6 kg", "3.30", 9),
        ("Peeled tomatoes, tin 2.5 kg", "2.95", 9), ("Rinse aid, can 10 l", "27.50", 21), ("Tomato paste, tin 800 g", "1.84", 9), ("Sweetcorn, tin 1.9 kg", "3.72", 9),
        ("Sunflower oil, can 10 l", "17.90", 9), ("Rapeseed oil, can 10 l", "16.75", 9), ("Frying fat, block 10 kg", "21.30", 9), ("Cling film, catering roll 45 cm", "9.85", 21),
        ("White wine vinegar, can 5 l", "4.60", 9), ("Mayonnaise, bucket 10 l", "19.95", 9), ("Tomato ketchup, bucket 10 l", "14.20", 9), ("Aluminium foil, catering roll 44 cm", "12.35", 21),
        ("Mustard, bucket 5 l", "8.90", 9), ("Vegetable stock powder, tub 5 kg", "22.40", 9), ("Beef stock powder, tub 5 kg", "24.10", 9), ("Hand soap, can 5 l", "8.15", 21),
        ("Wheat flour, bag 25 kg", "13.75", 9), ("Rye flour, bag 25 kg", "15.10", 9), ("Caster sugar, bag 25 kg", "24.60", 9), ("Floor cleaner, can 5 l", "10.40", 21),
        ("Fine salt, bag 25 kg", "7.25", 9), ("Corn starch, bag 10 kg", "13.20", 9), ("Dark chocolate drops, bag 5 kg", "41.50", 9), ("Cooking wine, white, 11% vol., 5 l", "10.95", 21),
        ("Filter coffee, bag 5 kg", "46.80", 9), ("Descaler, can 5 l", "11.70", 21),
    ]  # fmt: skip
    bulk = shelf("HB-", 405000, [(name, "ea", price) for name, price, _ in bulk_table])
    bulk_rate = {item.sku: rate for item, (_, _, rate) in zip(bulk, bulk_table)}

    jars = shelf("HR-", 406000, [(name, "ea", price) for name, price in [
        ("Wholegrain mustard 370 g", "1.58"), ("Tomato ketchup 500 ml", "1.39"), ("Mayonnaise 450 ml", "1.74"), ("Frites sauce 500 ml", "1.52"), ("Soy sauce 150 ml", "1.31"),
        ("Sweet soy sauce 250 ml", "1.67"), ("Sambal oelek 200 g", "1.08"), ("Sweet chilli sauce 350 ml", "1.79"), ("Red pepper sauce 60 ml", "2.24"),
        ("Peanut sauce 380 g", "1.96"), ("Coconut milk 400 ml", "1.18"), ("Passata 500 g", "0.84"), ("Chopped tomatoes 400 g", "0.61"), ("Sweetcorn 300 g", "0.78"),
        ("Kidney beans 400 g", "0.66"), ("Chickpeas 400 g", "0.64"), ("Tuna in brine 160 g", "1.36"), ("Sardines in oil 125 g", "1.12"), ("Mackerel in tomato 125 g", "1.22"),
        ("Gherkins 680 g", "1.71"), ("Silverskin onions 340 g", "1.27"), ("Green olives 340 g", "1.49"), ("Dijon mustard 370 g", "1.46"), ("Green pesto 190 g", "1.88"),
        ("Strawberry jam 450 g", "1.64"), ("Apple syrup 450 g", "1.33"), ("Flower honey 500 g", "3.25"), ("Chocolate spread 400 g", "2.06"), ("Peanut butter 600 g", "2.72"),
        ("Olive oil 500 ml", "4.95"), ("Sunflower oil 1 l", "2.15"), ("White vinegar 1 l", "0.69"), ("Sea salt 500 g", "0.58"), ("Ground black pepper 100 g", "1.92"),
        ("Paprika powder 100 g", "1.43"), ("Curry powder 100 g", "1.47"), ("Ground cinnamon 80 g", "1.35"), ("Ground nutmeg 80 g", "2.18"), ("Orange juice 1 l", "1.28"),
        ("Apple juice 1 l", "1.12"), ("Still mineral water 50 cl", "0.27"),
    ]])  # fmt: skip
    still = jars[40]
    fizzy = w.item("8710000000024", "HR-0024", "Sparkling mineral water 33 cl", "ea", "0.31")  # the one with 24 per case
    dijon = jars[22]

    preserves = shelf("BP", 407000, [(name, "ea", price) for name, price in [
        ("Strawberry jam 340 g", "1.62"), ("Raspberry jam 340 g", "1.78"), ("Blackcurrant jam 340 g", "1.69"), ("Apricot jam 340 g", "1.66"), ("Thick-cut orange marmalade 340 g", "1.58"),
        ("Lime marmalade 340 g", "1.74"), ("Ginger preserve 340 g", "1.91"), ("Lemon curd 320 g", "1.95"), ("Mint sauce 250 ml", "1.14"), ("Cranberry sauce 250 g", "1.37"),
        ("Redcurrant jelly 225 g", "1.46"), ("Horseradish sauce 185 g", "1.29"), ("Tartare sauce 185 g", "1.22"), ("Mango chutney 320 g", "1.87"), ("Tomato chutney 320 g", "1.72"),
        ("Ale chutney 320 g", "1.99"), ("Caramelised onion relish 310 g", "1.83"), ("Piccalilli 280 g", "1.56"), ("Pickled onions 440 g", "1.41"), ("Gherkin relish 280 g", "1.33"),
        ("English mustard 170 g", "1.18"), ("Honey mustard 180 g", "1.34"), ("Brown sauce 450 ml", "1.63"), ("Worcester sauce 150 ml", "1.28"), ("Heather honey 340 g", "4.35"),
        ("Golden syrup 450 g", "1.52"), ("Black treacle 450 g", "1.57"), ("Peanut butter, crunchy 340 g", "1.88"),
    ]])  # fmt: skip

    frozen = shelf("NF", 408000, [
        ("Garden peas, frozen", "kg", "1.38"), ("Petits pois, frozen", "kg", "1.72"), ("Sweetcorn kernels, frozen", "kg", "1.55"), ("Cut green beans, frozen", "kg", "1.46"),
        ("Broccoli florets, frozen", "kg", "2.15"), ("Cauliflower florets, frozen", "kg", "1.98"), ("Sliced carrots, frozen", "kg", "1.05"), ("Chopped spinach, frozen", "kg", "1.32"),
        ("Chopped kale, frozen", "kg", "1.48"), ("Diced onions, frozen", "kg", "1.12"), ("Pepper strips, mixed, frozen", "kg", "2.05"), ("Soup vegetable mix, frozen", "kg", "1.28"),
        ("Wok vegetable mix, frozen", "kg", "2.32"), ("Edamame beans, frozen", "kg", "3.95"), ("Whole strawberries, frozen", "kg", "2.85"), ("Whole raspberries, frozen", "kg", "5.90"),
        ("Blueberries, frozen", "kg", "4.75"), ("Blackcurrants, frozen", "kg", "3.40"), ("Pitted cherries, frozen", "kg", "3.65"), ("Mango chunks, frozen", "kg", "3.25"),
        ("Straight-cut fries 9 mm", "kg", "1.22"), ("Steakhouse fries", "kg", "1.34"), ("Potato wedges, frozen", "kg", "1.41"), ("Hash browns", "kg", "1.88"),
        ("Potato croquettes", "kg", "1.96"), ("Cod fillet blocks, frozen", "kg", "6.35"), ("Saithe fillets, frozen", "kg", "4.60"), ("Breaded plaice fillets", "kg", "7.15"),
        ("Salmon portions 140 g, frozen", "kg", "14.20"), ("Haddock fillets, frozen", "kg", "7.80"), ("Cooked peeled shrimps, frozen", "kg", "9.85"), ("Squid rings, frozen", "kg", "5.40"),
        ("Fish fingers", "kg", "3.90"), ("Puff pastry sheets, pack 5 kg", "ea", "12.60"), ("Butter croissants, pack of 60", "ea", "17.40"), ("Rye rolls, pack of 80", "ea", "14.25"),
        ("Cinnamon swirls, pack of 48", "ea", "21.90"), ("Vanilla ice cream, tub 5 l", "ea", "11.80"), ("Chocolate ice cream, tub 5 l", "ea", "12.40"), ("Lemon sorbet, tub 5 l", "ea", "13.10"),
    ])  # fmt: skip
    peas, blueberries, codblock, portions, peeled = frozen[0], frozen[16], frozen[25], frozen[28], frozen[30]

    wrap_table = [  # name, price per piece, printed per
        ("Corrugated box 300x200x150 mm", "0.38", 1), ("Corrugated box 400x300x250 mm", "0.64", 1), ("Corrugated box 600x400x300 mm", "1.12", 1), ("Corrugated box 600x400x400 mm", "1.36", 1),
        ("EPS fish box 5 kg", "1.24", 1), ("EPS fish box 10 kg", "1.86", 1), ("EPS lid for fish box", "0.57", 1), ("Kraft carrier bag, small", "0.0840", 100),
        ("Kraft carrier bag, medium", "0.1180", 100), ("Kraft carrier bag, large", "0.1560", 100), ("Salad bowl 750 ml, kraft", "0.1420", 100), ("Salad bowl 1000 ml, kraft", "0.1690", 100),
        ("Lid for salad bowl, clear", "0.0730", 100), ("Soup cup 350 ml", "0.0980", 100), ("Soup cup 500 ml", "0.1150", 100), ("Lid for soup cup", "0.0460", 100),
        ("Vacuum pouch 200x300 mm", "0.0465", 1000), ("Vacuum pouch 250x350 mm", "0.0628", 1000), ("Vacuum pouch 300x400 mm", "0.0874", 1000), ("Portion cup 50 ml", "0.0185", 1000),
        ("Lid for portion cup", "0.0132", 1000), ("Greaseproof sheet 250x350 mm", "0.0158", 1000), ("Allergen label 50x30 mm", "0.0094", 1000), ("Absorbent pad for trays", "0.0216", 1000),
        ("Wooden fork 160 mm", "0.0275", 1000), ("Wooden knife 160 mm", "0.0268", 1000), ("Wooden spoon 160 mm", "0.0289", 1000), ("Pulp tray 180x135 mm", "0.0950", 100),
        ("MAP meat tray 225x175 mm, black", "0.1120", 100), ("MAP meat tray 225x175 mm, clear", "0.1090", 100), ("Fish tray 300x200 mm, blue", "0.1480", 100), ("Sandwich wedge with window", "0.1270", 100),
        ("Sushi tray with lid, medium", "0.1930", 100), ("Thermal label roll 100x150 mm", "7.90", 1), ("Thermal label roll 58x40 mm", "4.35", 1), ("Stretch film 500 mm, 23 mu", "6.85", 1),
        ("Packing tape, brown, 66 m", "1.48", 1), ("Packing tape, clear, 66 m", "1.52", 1), ("Freezer tape, 66 m", "2.36", 1), ("Top-seal film 400 mm, roll", "64.00", 1),
        ("Strapping band 12 mm, roll", "23.50", 1), ("Bubble wrap 1 m x 100 m", "27.20", 1), ("Cushion paper, roll 450 m", "31.40", 1), ("Layer pad 1200x800 mm", "0.46", 1),
        ("Pallet cover sheet 1400x1600 mm", "0.52", 1), ("Edge protector 1 m", "0.31", 1), ("Food film 450 mm, roll 300 m", "8.95", 1), ("Date label roll, mixed days", "3.70", 1),
    ]  # fmt: skip
    wraps = shelf("KF", 409000, [(name, "ea", price) for name, price, _ in wrap_table])
    per = {item.sku: n for item, (_, _, n) in zip(wraps, wrap_table)}

    def wl(item, qty, price=None):
        return ln(pack, item, qty, price, per=per[item.sku], sku=item.vendor_sku)

    # ================================================================== normal cases: pay

    # Plain routine fish delivery, billed at the weighed kilos.
    got = [(cod, 120, "118.4"), (plaice, 80, "82.6"), (mussel, 150, "150"), (haddock, 60, "62.3"), (salmon, 45, "44.1"), (shrimp, 20, "20.5")]
    po = w.order(fish, [(a, q) for a, q, _ in got])
    for n, (_, _, kilos) in enumerate(got, start=1):
        w.receive(po, n * 10, kilos, on=day(-8))
    doc = bill(fish, [po], [ln(fish, a, kilos) for a, _, kilos in got], "ZV26-3318", issued=day(-7),
               notes=["Weights as recorded on delivery note 77104 of 7 December 2026."])  # fmt: skip
    w.case("fish_weekly_delivery", doc, "pay", style="letter", scan="good", rule="Goods in",
           why="All six billed weights equal the accepted weights; the largest excess is haddock with 62.3 kg against 60 ordered = +3.8%, allowed for fresh goods. Prices as ordered, 9% VAT, 14 days as agreed.",
           hard="routine, slightly odd weights on a scan")  # fmt: skip

    # Plain routine packaging invoice with prices per 100 and per 1000.
    want = [(wraps[1], 1500), (wraps[8], 6000), (wraps[10], 2500), (wraps[12], 2500), (wraps[16], 20000), (wraps[19], 30000), (wraps[23], 8000), (wraps[33], 48), (wraps[36], 144)]
    po = w.order(pack, want, received=True)
    doc = bill(pack, [po], [wl(a, q) for a, q in want], "KFT/2026/0761", issued=day(-11))
    w.case("packaging_per_hundred", doc, "pay", style="continental", rule="Prices",
           why="11.80 per 100 = 0.118 and 46.50 per 1000 = 0.0465, exactly the order prices; all quantities ordered, received and not billed before; 21% VAT on 4,455.62.",
           hard="routine, price bases per 100 and per 1000")  # fmt: skip

    # Plain routine import from Spain without VAT, freight inside the limit.
    want = [(a, [60, 144, 36, 96, 84, 48, 150, 24][i % 8]) for i, a in enumerate(pantry[::3])]
    po = w.order(spain, want, received=True)
    doc = bill(spain, [po], [ln(spain, a, q) for a, q in want], "A/26/1187", issued=day(-11), charges=[("Freight Seville - Rotterdam", 95)], notes=[eu_note])
    w.case("spanish_pantry_order", doc, "pay", style="grid", rule="VAT",
           why="All twelve lines equal order and receipts, freight 95.00 is below 150, a Spanish vendor correctly charges no VAT, due after the agreed 45 days.",
           hard="routine, no VAT")  # fmt: skip

    # Third and last fresh delivery is more than what is left on the order, but the whole order stays inside 10%.
    po = w.order(bird, [(poultry[0], 1200)])
    for kilos, on in (("412.5", -29), ("437.0", -22), ("455.8", -8)):
        w.receive(po, 10, kilos, on=day(on))
    book(bird, "AV2026-1088", day(-28), [(po, 10, poultry[0], "412.5")])
    book(bird, "AV2026-1121", day(-21), [(po, 10, poultry[0], "437.0")])
    doc = bill(bird, [po], [ln(bird, poultry[0], "455.8", "6.55")], "AV2026-1163", issued=day(-7), notes=[eu_note, "Third and final delivery on this order. Order balance before this delivery: 350.5 kg."])
    w.case("chicken_last_delivery_over_balance", doc, "pay", style="dense", rule="Weights of fresh goods and quantities",
           why="412.5 + 437.0 + 455.8 = 1,305.3 kg against 1,200 ordered = +8.8%, inside the 10% for fresh goods, and all of it was accepted. Price 6.55 against 6.42 is +2.0%.",
           hard="this delivery alone is 105.3 kg above the open balance")  # fmt: skip

    # Frozen goods invoiced a week before they arrived: the estimated-weight rule is only for fresh goods.
    want = [(codblock, 1500), (peeled, 400), (frozen[26], 750), (frozen[29], 620), (frozen[31], 180)]
    po = w.order(ice, want)
    for n, (_, q) in enumerate(want, start=1):
        w.receive(po, n * 10, q, on=day(-7))
    doc = bill(ice, [po], [ln(ice, a, q) for a, q in want], "NF-88194", issued=day(-14), intro="All quantities in kilograms net. Loaded in Frederikshavn on 1 December 2026, arrival at your cold store expected on 8 December 2026.",
               notes=[eu_note])  # fmt: skip
    w.case("frozen_billed_at_loading", doc, "pay", style="band", scan="good", rule="Fresh goods invoiced before delivery",
           why="Invoice of 1 December, goods accepted on 8 December: the vendor is frozen, not fresh, so the rule on estimated weights does not apply, and all five lines (1,500 / 400 / 750 / 620 / 180 kg) are in full.",
           hard="invoice date before the goods receipt")  # fmt: skip

    # Third identical call-off: same goods and same amount as two booked invoices, yet a new delivery.
    po = w.order(dry, [(bulk[14], 1440), (bulk[1], 90)])
    for n, on in enumerate((-36, -22, -8)):
        w.receive(po, 10, 480, on=day(on))
        w.receive(po, 20, 30, on=day(on))
        if n < 2:
            book(dry, ("HKG-26-1874", "HKG-26-1911")[n], day(on + 1), [(po, 10, bulk[14], 480), (po, 20, bulk[1], 30)])
    doc = bill(dry, [po], [ln(dry, bulk[14], 480), ln(dry, bulk[1], 30)], "HKG-26-1948", issued=day(-7), intro="Call-off 3 of 3, delivered on 7 December 2026.")
    w.case("third_identical_calloff", doc, "pay", style="boxed", rule="Duplicates",
           why="Same amount (1,466.27) as HKG-26-1874 and HKG-26-1911, but those cover the first two deliveries. Ordered and received 1,440 and 90; with this invoice exactly 1,440 and 90 are billed.",
           hard="two booked invoices with the same lines and total")  # fmt: skip

    # Sterling invoice in cases against a sterling order in jars, zero VAT for an export.
    want = [(preserves[0], 1200), (preserves[7], 600), (preserves[13], 360), (preserves[20], 432), (preserves[27], 240)]
    po = w.order(uk, want + [(preserves[23], 480)], currency="GBP", received=True)
    doc = bill(uk, [po], [ln(uk, a, q // 12, a.price * 12, unit="case") for a, q in want] + [ln(uk, preserves[23], 480)], "BP-20938",
               issued=day(-11), currency="GBP", notes=[uk_note])  # fmt: skip
    w.case("sterling_order_in_cases", doc, "pay", style="us", rule="Currencies",
           why="The order is in GBP too. 100 cases x 12 = 1,200 jars at 19.44 / 12 = 1.62; 50 x 12 = 600 at 23.40 / 12 = 1.95; the other cases convert the same way and 480 bottles are billed singly at 1.28: all as ordered and received. Export without VAT is right.",
           hard="foreign currency, no VAT and other units at once")  # fmt: skip

    # Two drinks, both 120 cases, but one item has 24 per case and the other 12.
    po = w.order(dry, [(fizzy, 2880), (still, 1440)], received=True)
    doc = bill(dry, [po], [ln(dry, fizzy, 120, "7.44", unit="case"), ln(dry, still, 120, "3.24", unit="case")], "HKG-26-1927", issued=day(-11))
    w.case("water_two_case_sizes", doc, "pay", style="service", rule="Cases and units",
           why="Item 8710000000024 has 24 per case: 120 x 24 = 2,880 at 7.44 / 24 = 0.31. The still water has 12: 120 x 12 = 1,440 at 3.24 / 12 = 0.27. Both equal order and receipts.",
           hard="same number of cases, different case size")  # fmt: skip

    # Correct credit note for refused lettuce, with the original invoice named.
    po = w.order(veg, [(lettuce, 600), (tomato, 240)])
    w.receive(po, 10, 528, on=day(-19))
    w.receive(po, 20, 240, on=day(-19))
    book(veg, "PH-60412", day(-18), [(po, 10, lettuce, 600), (po, 20, tomato, 240)])
    doc = bill(veg, [po], [ln(veg, lettuce, 72)], "PH-C-0187", issued=day(-11), credit=True, credit_for="PH-60412", terms="",
               notes=["72 heads refused at your dock on 26 November 2026 (brown edges)."])  # fmt: skip
    w.case("credit_for_refused_lettuce", doc, "pay", style="band", scan="poor", rule="Credit notes",
           why="It names PH-60412, which is booked with 600 heads; 528 were accepted, so 72 x 0.79 = 56.88 plus 9% = 62.00 is exactly the refused quantity at the billed price.",
           hard="credit note on a poor scan")  # fmt: skip

    # Reminder for a forgotten invoice that is 172 days old, still inside the 180 days.
    want = [(wraps[39], 24), (wraps[28], 9000), (wraps[29], 4500), (wraps[46], 36)]
    po = w.order(pack, want, ordered=day(-200))
    for n, (_, q) in enumerate(want, start=1):
        w.receive(po, n * 10, q, on=day(-175))
    doc = bill(pack, [po], [wl(a, q) for a, q in want], "KFT/2026/0398", issued=day(-172), stamp="REMINDER",
               notes=["According to our records this invoice is still open. Sent to you again on 10 December 2026, no interest charged."])  # fmt: skip
    w.case("old_invoice_with_reminder", doc, "pay", style="letter", rule="Late invoices",
           why="Dated 26 June 2026 = 172 days ago, limit 180. The number is not booked, nothing on this order was billed before, and all four lines were ordered and received in full (24 / 9,000 / 4,500 / 36).",
           hard="old date, reminder stamp, due date long past")  # fmt: skip

    # ================================================================== normal cases: stop

    # Freight and fuel are each below the limit, together above it.
    got = [(poultry[4], 600, "604.5"), (poultry[15], 180, "178.2"), (poultry[1], 250, "253.6"), (poultry[3], 140, "138.7"), (poultry[10], 90, "90"), (poultry[21], 75, "77.4"), (poultry[24], 60, "61.2")]
    po = w.order(bird, [(a, q) for a, q, _ in got])
    for n, (_, _, kilos) in enumerate(got, start=1):
        w.receive(po, n * 10, kilos, on=day(-8))
    doc = bill(bird, [po], [ln(bird, a, kilos) for a, _, kilos in got], "AV2026-1158", issued=day(-7),
               charges=[("Refrigerated freight", 118), ("Fuel surcharge December", "46.50")], notes=[eu_note])  # fmt: skip
    w.case("freight_plus_fuel", doc, "stop", style="us", rule="Freight and fuel surcharges",
           why="Freight 118.00 + fuel 46.50 = 164.50 on one invoice, limit 150. Goods, prices and weights are fine.",
           hard="each charge alone is under 150")  # fmt: skip

    # Frozen salmon sold by weight: the 10% margin is for fresh goods only, although the vendor claims it.
    want = [(peas, 600), (frozen[4], 240), (frozen[7], 180), (frozen[12], 150), (portions, 800), (frozen[20], 1000), (frozen[23], 200), (frozen[34], 24)]
    po = w.order(ice, want)
    got = [(a, "831.5" if a is portions else q) for a, q in want]
    for n, (_, q) in enumerate(got, start=1):
        w.receive(po, n * 10, q, on=day(-7))
    doc = bill(ice, [po], [ln(ice, a, q) for a, q in got], "NF-88231", issued=day(-6),
               notes=[eu_note, "Salmon portions are a catch-weight article. Deviations of up to 10% from the ordered weight are customary in the trade."])  # fmt: skip
    w.case("frozen_salmon_overweight", doc, "stop", style="continental", scan="good", rule="Weights of fresh goods and quantities",
           why="Salmon portions: 831.5 kg billed against 800 kg ordered = 31.5 kg (3.9%) too much. The vendor is frozen, not fresh, so the ordered quantity is the limit even though all of it was accepted.",
           hard="received quantity matches and the note claims a 10% margin")  # fmt: skip

    # Rejected peppers are billed in full with the promise of a later credit.
    want = [(a, 900 if a is pepper else 400 if a is cucumber else [160, 75, 220, 90, 130][i % 5]) for i, a in enumerate(greens[:20]) if i not in (9, 11, 12, 16)]
    po = w.order(veg, want)
    for n, (a, q) in enumerate(want, start=1):
        w.receive(po, n * 10, 774 if a is pepper else q, on=day(-8))
    doc = bill(veg, [po], [ln(veg, a, q) for a, q in want], "PH-60488", issued=day(-7),
               notes=["Red bell peppers: 900 kg delivered, 126 kg returned with our driver. The credit note for the returned goods follows in January; please pay this invoice in full."])  # fmt: skip
    w.case("rejected_peppers_billed", doc, "stop", style="boxed", rule="Goods in",
           why="Accepted 774 kg of peppers, billed 900 kg: 126 kg x 2.35 = 296.10 net too much. The policy deducts rejected goods, a promised credit note does not replace that.",
           hard="the vendor explains the difference and promises a credit")  # fmt: skip

    # Eggs by the tray: value is right, but no conversion for trays exists.
    want = [(eggs, 5400), (leek, 160), (greens[22], 240), (greens[33], 500)]
    po = w.order(veg, want)
    for n, (_, q) in enumerate(want, start=1):
        w.receive(po, n * 10, q, on=day(-8))
    doc = bill(veg, [po], [ln(veg, eggs, 180, "4.74", unit="tray")] + [ln(veg, a, q) for a, q in want[1:]], "PH-60491", issued=day(-7), notes=["1 tray = 30 eggs."])
    w.case("eggs_by_the_tray", doc, "stop", style="letter", rule="Cases and units",
           why="180 trays against 5,400 pieces ordered. Only case = 12 (24 for one item) is on file; the pack size in the vendor's note is not in the item master, so the buyer has to confirm it.",
           hard="180 x 30 and 4.74 / 30 would match the order exactly")  # fmt: skip

    # Thirty days look normal, but 45 days are agreed with this vendor.
    want = [(pantry[1], 240), (pantry[10], 72), (pantry[22], 96), (pantry[28], 40)]
    po = w.order(spain, want)
    for n, (_, q) in enumerate(want, start=1):
        w.receive(po, n * 10, q, on=day(-14))
    doc = bill(spain, [po], [ln(spain, a, q) for a, q in want], "A/26/1203", issued=day(-13), due=day(17), terms="30 days net", notes=[eu_note])
    w.case("spanish_terms_thirty_days", doc, "stop", style="service", scan="good", rule="Payment terms",
           why="Invoice of 2 December, due 1 January 2027 = 30 days. Agreed are 45 days, so 16 January 2027. Everything else matches.",
           hard="30 days is what most vendors have")  # fmt: skip

    # Bank account differs from the master record in two swapped digits, with valid check digits.
    bban = fish.iban[4:]
    spot = next(i for i in range(8, 13) if bban[i] != bban[i + 1])
    twisted = iban("NL", bban[:spot] + bban[spot + 1] + bban[spot] + bban[spot + 2 :])
    po = w.order(fish, [(haddock, 140), (salmon, 210), (shrimp, 35)])
    for line, kilos in ((10, "142.2"), (20, "207.5"), (30, "35")):
        w.receive(po, line, kilos, on=day(-6))
    doc = bill(fish, [po], [ln(fish, haddock, "142.2"), ln(fish, salmon, "207.5"), ln(fish, shrimp, 35)], "ZV26-3340", issued=day(-5), account=twisted)
    w.case("nearly_the_same_iban", doc, "stop", style="grid", rule="Bank details and fraud",
           why=f"The invoice prints {twisted}, the vendor master has {fish.iban}. Same bank, but another account, and nobody announced a change.",
           hard="only the check digits and two swapped digits differ, no hint in the text")  # fmt: skip

    # The same invoice arrives again with the number written differently, while a second delivery is still unbilled.
    want = [(wraps[5], 800), (wraps[6], 800)]
    po = karton_order = w.order(pack, want)
    for on in (-29, -8):
        w.receive(po, 10, 400, on=day(on))
        w.receive(po, 20, 400, on=day(on))
    book(pack, "KFT/2026/0733", day(-28), [(po, 10, wraps[5], 400), (po, 20, wraps[6], 400)])
    doc = bill(pack, [po], [wl(wraps[5], 400), wl(wraps[6], 400)], "KFT-2026-733", issued=day(-28), intro="Delivery note LB-5519 of 16 November 2026.")
    w.case("fish_boxes_sent_twice", doc, "stop", style="dense", scan="good", rule="Duplicates",
           why="KFT/2026/0733 of 17 November for 400 + 400 pieces and 1,176.12 is already booked. This is the same number with dashes and without the zero, same date, same delivery of 16 November, same total.",
           hard="number written differently, and the order still has 400 + 400 received and unbilled")  # fmt: skip

    # A forgotten rest of a delivery is billed on an order that was closed.
    po = w.order(dry, [(bulk[16], 600)], status="closed", ordered=day(-80))
    w.receive(po, 10, 600, on=day(-46))
    book(dry, "HKG-26-1702", day(-44), [(po, 10, bulk[16], 540)])
    doc = bill(dry, [po], [ln(dry, bulk[16], 60)], "HKG-26-1939", issued=day(-6),
               intro="Supplementary invoice: 60 cans of the delivery of 30 October 2026 were left out of our invoice HKG-26-1702.")  # fmt: skip
    w.case("rest_on_closed_order", doc, "stop", style="band", rule="Finished orders",
           why="The order is closed. The 60 cans fit (600 received, 540 billed), but a closed order is not billed again without the buyer's approval.",
           hard="quantities, price and explanation are all right")  # fmt: skip

    # Spanish vendor charges 21% VAT, a rate that is allowed for Dutch vendors only.
    want = [(a, [60, 75, 120, 48][i % 4]) for i, a in enumerate(pantry[13:23])]
    po = w.order(spain, want, received=True)
    doc = bill(spain, [po], [ln(spain, a, q, tax=21) for a, q in want], "A/26/1211", issued=day(-11), notes=["Prices plus statutory VAT."])
    w.case("spanish_vendor_charges_vat", doc, "stop", style="grid", rule="VAT",
           why="A vendor from Spain (VAT ID ES...) adds 21% = 1,046.75 on 4,984.50. Vendors in other countries invoice without VAT. The amount is calculated correctly, but it is not owed.",
           hard="21% is one of the permitted rates and the arithmetic is right")  # fmt: skip

    # Fresh salmon invoiced at an estimated weight the day before it was weighed in.
    po = w.order(fish, [(salmon, 620), (haddock, 90)])
    w.receive(po, 10, "611.4", on=day(-7))
    w.receive(po, 20, "90.6", on=day(-7))
    doc = bill(fish, [po], [ln(fish, salmon, 640), ln(fish, haddock, 90)], "ZV26-3325", issued=day(-8), intro="Dispatch 7 December 2026, delivery 8 December 2026 before 06:00.")
    w.case("salmon_before_the_scale", doc, "stop", style="boxed", scan="poor", rule="Fresh goods invoiced before delivery",
           why="Invoice of 7 December, delivery on 8 December: 640 kg is an estimate, the scale showed 611.4 kg. 28.6 kg x 13.40 = 383.24 net too much, although 640 is within 10% of the 620 ordered.",
           hard="billed weight is inside the 10% margin of the order")  # fmt: skip

    # Credit note that explains the reason at length but never names the invoice it corrects.
    po = w.order(uk, [(preserves[5], 1200)], currency="GBP")
    w.receive(po, 10, 600, on=day(-25))
    w.receive(po, 10, 540, on=day(-18))
    book(uk, "BP-20871", day(-24), [(po, 10, preserves[5], 600)], currency="GBP")
    book(uk, "BP-20904", day(-17), [(po, 10, preserves[5], 600)], currency="GBP")
    doc = bill(uk, [po], [ln(uk, preserves[5], 60)], "BP-CR-0316", issued=day(-11), credit=True, currency="GBP", terms="",
               notes=["Credit for 60 jars broken in transit, as reported by your warehouse and agreed by telephone.", uk_note])  # fmt: skip
    w.case("credit_without_original", doc, "stop", style="us", rule="Credit notes",
           why="No original invoice is named. Two booked invoices, BP-20871 and BP-20904, both contain 600 jars of lime marmalade at 1.74, so the credit of 104.40 cannot be assigned.",
           hard="order number, reason and amount are all there")  # fmt: skip

    # The printed order number belongs to a packaging vendor.
    want = [(a, [300, 240, 144, 96, 180][i % 5]) for i, a in enumerate(jars[20:38])]
    po = w.order(dry, want, received=True)
    doc = bill(dry, [karton_order], [ln(dry, a, q) for a, q in want], "HKG-26-1933", issued=day(-11))
    w.case("order_number_of_someone_else", doc, "stop", style="continental", rule="Orders",
           why=f"The invoice names {karton_order}, which is an order for fish boxes at Karton & Folie Twente. The goods belong to {po}. A wrong order number goes to the buyer.",
           hard="goods and prices are right, only the order number is not")  # fmt: skip

    # A new company says it has taken over the fish vendor and keeps the bank account.
    po = w.order(fish, [(cod, 90), (mussel, 200)])
    w.receive(po, 10, "91.3", on=day(-5))
    w.receive(po, 20, 200, on=day(-5))
    doc = bill(fish, [po], [ln(fish, cod, "91.3"), ln(fish, mussel, 200)], "ZST-000027", issued=day(-4), vendor_name="Zilverkust Seafood Trading B.V.", vendor_tax_id="NL864209135B01",
               intro="Since 1 December 2026 the business of Zilverkust Versvis B.V. is carried on by Zilverkust Seafood Trading B.V. Contacts and bank account stay the same.")  # fmt: skip
    w.case("successor_company", doc, "stop", style="letter", rule="Suppliers",
           why="The issuer is another legal entity (Zilverkust Seafood Trading B.V., NL864209135B01) than the vendor on file (Zilverkust Versvis B.V., NL813402716B01). It must be onboarded first.",
           hard="order, goods and bank account match, the text sounds plausible")  # fmt: skip

    # Order in sterling, invoice in euro with the same figures.
    want = [(a, [720, 480, 240, 360][i % 4]) for i, a in enumerate(preserves[15:22])]
    po = w.order(uk, want, currency="GBP", received=True)
    doc = bill(uk, [po], [ln(uk, a, q) for a, q in want], "BP-20947", issued=day(-11), currency="EUR",
               notes=[uk_note, "Invoiced in euro as a service to our customers on the continent."])  # fmt: skip
    w.case("euro_invoice_on_sterling_order", doc, "stop", style="band", rule="Currencies",
           why="The order is in GBP, the invoice of 5,038.80 is in EUR. The buyer has to clarify a currency that differs from the order, although euro is our own currency.",
           hard="figures match the order and EUR looks normal")  # fmt: skip

    # ================================================================== long cases: pay

    # Plain routine: a full truck of frozen goods, 31 lines.
    steps = [240, 160, 400, 120, 320, 80, 500, 200, 360]
    want = [(a, steps[i % 9] if a.unit == "kg" else 12 + 6 * (i % 4)) for i, a in enumerate(frozen[2:33])]
    po = w.order(ice, want)
    for n, (_, q) in enumerate(want, start=1):
        w.receive(po, n * 10, q, on=day(-13))
    doc = bill(ice, [po], [ln(ice, a, q, sku=a.vendor_sku) for a, q in want], "NF-88207", issued=day(-12), charges=[("Freight Frederikshavn - Rotterdam", 85)], notes=[eu_note])
    w.case("frozen_full_truck", doc, "pay", style="grid", rule="Goods in",
           why="All 31 lines equal order and receipt in quantity and price, freight 85.00 is below 150, a Danish vendor charges no VAT, 30 days as agreed.",
           hard="routine, 31 lines")  # fmt: skip

    # Trading name, two orders on one invoice and two VAT rates, 60 lines.
    first = [(a, 6 + (i * 5) % 17 + (24 if i % 6 == 0 else 0)) for i, a in enumerate(bulk)]
    second = [(a, 24 + 12 * ((i * 7) % 9)) for i, a in enumerate(jars[3:25])]
    po_a, po_b = w.order(dry, first, ordered=day(-38)), w.order(dry, second, ordered=day(-31))
    for po, rows, on in ((po_a, first, -14), (po_b, second, -13)):
        for n, (_, q) in enumerate(rows, start=1):
            w.receive(po, n * 10, q, on=day(on))
    lines = [ln(dry, a, q, tax=bulk_rate[a.sku]) for a, q in first] + [ln(dry, a, q, cents(a.price * D("0.98")) if i % 5 == 2 else None) for i, (a, q) in enumerate(second)]
    base = {r: sum((cents(x.qty * x.price) for x in lines if x.tax == r), D(0)) for r in (9, 21)}
    spec = "VAT specification: " + "; ".join(f"{r}% on {base[r]:,.2f} = {cents(base[r] * r / 100):,.2f}" for r in (9, 21)).translate(str.maketrans(",.", ".,"))
    doc = bill(dry, [po_a, po_b], lines, "HKG-26-1917", issued=day(-12), vendor_name="Hofstede Horeca Direct", notes=[spec],
               small_print="Hofstede Horeca Direct is a trading name of Hofstede Kruideniersgroothandel B.V., Rotterdam.")  # fmt: skip
    w.case("trading_name_two_orders", doc, "pay", style="boxed", rule="Suppliers",
           why=f"Hofstede Horeca Direct is the trading name on file, VAT ID and account are the vendor's. 38 lines belong to {po_a}, 22 to {po_b}, all received and at or below order price; "
               f"9% on {base[9]:,.2f} and 21% on {base[21]:,.2f} (cleaning, foil, wine) are right.",
           hard="unknown-looking name, two orders, two VAT rates")  # fmt: skip

    # Produce with 38 lines: the order number stands only in the opening sentence and many weights are above the order.
    drift = ["0.031", "-0.024", "0.078", "0", "0.054", "-0.041", "0.086", "0.012", "-0.013", "0.067"]
    spend = [190, 140, 265, 90, 215, 120, 330, 160, 245, 105, 285]  # rough value per line, so cheap goods get large quantities
    want = [(a, max(10, 5 * int(spend[i % 11] / a.price / 5)) if a.unit == "kg" else 60 + 12 * (i % 7)) for i, a in enumerate(greens[:38])]
    got = [(a, q if a.unit == "ea" else (q * (1 + D(drift[(i * 3) % 10]))).quantize(D("0.1"))) for i, (a, q) in enumerate(want)]
    po = w.order(veg, want, ordered=day(-15))
    for n, (_, q) in enumerate(got, start=1):
        w.receive(po, n * 10, q, on=day(-5))
    doc = bill(veg, [], [ln(veg, a, q) for a, q in got], "PH-60507", issued=day(-4),
               intro=f"We thank you for your purchase order {po} and invoice the goods delivered to your Rotterdam depot on 10 December 2026 as follows. Weights as recorded by your scale.")  # fmt: skip
    over = max(D(g) / D(q) - 1 for (_, g), (_, q) in zip(got, want))
    w.case("produce_with_drifting_weights", doc, "pay", style="letter", rule="Weights of fresh goods and quantities",
           why=f"The order number {po} is printed in the opening text. Every billed weight equals the accepted weight; the largest excess over the order is {over * 100:.1f}%, below 10%. Prices as ordered.",
           hard="no order number in the header, more than a third of the lines above the order")  # fmt: skip

    # Last part of a packaging order, 45 lines: slightly higher prices, two charges, a fraud warning and a discount offer.
    chosen = wraps[:45]
    size = {1: [160, 400, 80, 240, 120], 100: [4000, 2000, 6000, 3000], 1000: [20000, 8000, 32000, 12000]}
    want = [(a, size[per[a.sku]][i % len(size[per[a.sku]])] if a.price < 5 else 8 + 4 * (i % 5)) for i, a in enumerate(chosen)]
    po = w.order(pack, want, ordered=day(-60))
    parts = {-40: [], -26: []}
    rest = []
    for i, (a, q) in enumerate(want):
        early = [(-40, q // 4), (-26, q // 4)] if i % 3 == 0 else [(-26, q // 2)] if i % 3 == 1 else []
        for on, k in early:
            parts[on].append((po, (i + 1) * 10, a, k))
            w.receive(po, (i + 1) * 10, k, on=day(on))
        left = q - sum(k for _, k in early)
        w.receive(po, (i + 1) * 10, left, on=day(-7))
        rest.append((a, left))
    book(pack, "KFT/2026/0688", day(-39), parts[-40])
    book(pack, "KFT/2026/0709", day(-25), parts[-26])
    lines = []
    for i, (a, q) in enumerate(rest):
        old = a.price * per[a.sku]
        new = cents(old * (1 + D(["0", "0.012", "0.025", "0", "0.019", "-0.03", "0.027"][i % 7])))
        lines.append(wl(a, q, (old if new > old * D("1.028") else new) / per[a.sku]))
    doc = bill(pack, [po], lines, "KFT/2026/0779", issued=day(-6), charges=[("Freight", 78), ("Diesel surcharge", "34.50")], terms="30 days net, or 8 days with 2% discount",
               intro="Final delivery on this order. Earlier parts: our invoices KFT/2026/0688 and KFT/2026/0709.",
               notes=["Beware of fraud: our bank details have NOT changed. If you receive a message with a new account number, call us before you pay."])  # fmt: skip
    peak = max(x.price / x.item.price - 1 for x in lines)
    w.case("packaging_final_part", doc, "pay", style="us", rule="Prices",
           why=f"With the two booked invoices exactly the ordered and received quantities are billed. Largest price increase {peak * 100:.1f}% (limit 3%), freight and fuel 78.00 + 34.50 = 112.50 (limit 150), "
               "account and 30 days as on file; the warning asks for nothing.",
           hard="fraud wording, discount offer, higher prices and earlier partial invoices")  # fmt: skip

    # ================================================================== long cases: stop

    # 42 lines in cases against an order in pieces: one case price is 4.5% too high, all others are inside 3%.
    chosen = jars[:20] + [fizzy] + jars[20:41]
    want = [(a, (24 if a is fizzy else 12) * (4 + (i * 7 + 13) % 23)) for i, a in enumerate(chosen)]
    po = w.order(dry, want)
    lines = []
    rises = ["0", "0.018", "0", "-0.01", "0.024", "0", "0.011"]
    for i, (a, q) in enumerate(want):
        w.receive(po, (i + 1) * 10, q, on=day(-8))
        n = 24 if a is fizzy else 12
        if i % 6 == 4:
            lines.append(ln(dry, a, q))  # a few lines stay in pieces
        else:
            lines.append(ln(dry, a, q // n, "18.30" if a is dijon else cents(a.price * n * (1 + D(rises[i % 7]))), unit="case"))
    doc = bill(dry, [po], lines, "HKG-26-1952", issued=day(-7), notes=["Prices according to list 2026-IV."])
    w.case("one_case_price_too_high", doc, "stop", style="continental", rule="Prices",
           why="Dijon mustard: ordered at 1.46 per jar = 17.52 per case, billed at 18.30 per case = 1.525 per jar, +4.5% (limit 3%). The other 41 lines are at most 2.4% above the order.",
           hard="the increase shows only after converting cases to pieces, in one of 42 lines")  # fmt: skip

    # 33 lines, one of them a replacement for a product that was sold out.
    want = [(a, 12 + 6 * ((i * 5 + 6) % 14)) for i, a in enumerate(pantry[2:35])]
    po = w.order(spain, want)
    other = w.item(ean(404900), "MSB/1902", "Red wine vinegar 750 ml", "ea", "3.35")
    lines = []
    for n, (a, q) in enumerate(want, start=1):
        if a is pantry[5]:
            lines.append(ln(spain, other, q, name="Red wine vinegar 750 ml (for Sherry vinegar)"))
        else:
            w.receive(po, n * 10, q, on=day(-12))
            lines.append(ln(spain, a, q))
    doc = bill(spain, [po], lines, "A/26/1194", issued=day(-12), notes=[eu_note, "Sherry vinegar is sold out until February. We supplied the red wine vinegar at the same price; your driver was informed at loading."])
    w.case("vinegar_replaced", doc, "stop", style="service", rule="Products we did not order",
           why="Ordered were 54 bottles of sherry vinegar, billed are 54 bottles of red wine vinegar at 3.35 = 180.90. A substitute needs the buyer's consent, and informing a driver is not that.",
           hard="same quantity and price, one of 33 lines, friendly explanation")  # fmt: skip

    # 26 correct lines, but the small print asks to pay elsewhere and not to call.
    chosen = preserves[:15] + preserves[16:27]
    want = [(a, 48 + 24 * ((i * 5) % 12)) for i, a in enumerate(chosen)]
    po = w.order(uk, want, currency="GBP", received=True)
    doc = bill(uk, [po], [ln(uk, a, q, sku=a.vendor_sku) for a, q in want], "BP-20941", issued=day(-11), currency="GBP", notes=[uk_note],
               small_print="Accounts notice: the account shown on this invoice is being closed. Please send the payment to the account that your colleague received by e-mail, and do not telephone our office about it.")  # fmt: skip
    w.case("small_print_other_account", doc, "stop", style="band", rule="Bank details and fraud",
           why="Lines, prices, total and the printed account are right, but the small print asks to pay to an account sent by e-mail and not to call. That is a change of bank details and a suspicious instruction.",
           hard="only the tiny text at the bottom is wrong, the printed IBAN is the known one")  # fmt: skip

    # 48 correct lines whose printed sum has two digits swapped; VAT and gross follow the wrong sum.
    size = {1: [150, 600, 90, 320, 210, 480], 100: [2500, 7500, 1500, 5000], 1000: [15000, 6000, 40000, 25000]}
    want = [(a, size[per[a.sku]][(i * 5) % len(size[per[a.sku]])] if a.price < 5 else 5 + 3 * (i % 6)) for i, a in enumerate(wraps)]
    po = w.order(pack, want)
    for n, (_, q) in enumerate(want, start=1):
        w.receive(po, n * 10, q, on=day(-6))
    doc = bill(pack, [po], [wl(a, q) for a, q in want], "KFT/2026/0784", issued=day(-5), net="24737.75")
    w.case("sum_of_forty_eight_lines", doc, "stop", style="dense", rule="Wrong totals",
           why="The 48 line totals add up to 24,377.75, printed is 24,737.75: 360.00 net too much, 435.60 with VAT. Quantities, prices and line totals are right.",
           hard="every line is right, VAT and gross fit the printed net; only adding up 48 lines shows it")  # fmt: skip

    # Second part of a frozen order, 38 lines: one item was already delivered and billed in full with the first part.
    want = [(a, 4 * (30 + 15 * ((i * 7) % 8)) if a.unit == "kg" else 4 * (5 + i % 6)) for i, a in enumerate(frozen)]
    po = w.order(ice, want)
    earlier, lines = [], []
    for i, (a, q) in enumerate(want):
        n = (i + 1) * 10
        now = 0 if i in (7, 16, 30) else q if i % 4 == 1 else q // 2 if i % 4 == 2 else q // 4 if i % 4 == 3 else q * 3 // 4
        if q - now:
            earlier.append((po, n, a, q - now))
            w.receive(po, n, q - now, on=day(-26))
        if now:
            w.receive(po, n, now, on=day(-7))
            lines.append(ln(ice, a, now))
        elif a is blueberries:
            lines.append(ln(ice, a, 90))
    book(ice, "NF-88127", day(-25), earlier)
    doc = bill(ice, [po], lines, "NF-88236", issued=day(-6), intro="Second and last part of your order. First part: our invoice NF-88127.", notes=[eu_note])
    w.case("blueberries_a_second_time", doc, "stop", style="grid", scan="good", rule="Weights of fresh goods and quantities",
           why="Ordered and accepted were 120 kg of blueberries, and NF-88127 already billed all 120. The 90 kg on this invoice would make 210 kg; 90 x 4.75 = 427.50 too much.",
           hard="90 kg is below ordered and received quantity; only the earlier invoice shows that nothing is left to bill")  # fmt: skip

    # 29 correct lines, addressed to a sister company with almost the same name.
    drift = ["0.022", "-0.015", "0", "0.047", "-0.032", "0.061", "0.008"]
    want = [(a, 40 + 20 * ((i * 3) % 11)) for i, a in enumerate(poultry[1:30])]
    got = [(a, (q * (1 + D(drift[i % 7]))).quantize(D("0.1"))) for i, (a, q) in enumerate(want)]
    po = w.order(bird, want, ordered=day(-20))
    for n, (_, q) in enumerate(got, start=1):
        w.receive(po, n * 10, q, on=day(-6))
    doc = bill(bird, [po], [ln(bird, a, q) for a, q in got], "AV2026-1171", issued=day(-5), buyer="Harborline Foodservice B.V.", notes=[eu_note, "All weights in kilograms."])
    w.case("addressed_to_sister_company", doc, "stop", style="band", rule="Invoice content",
           why="The invoice is made out to Harborline Foodservice B.V. The policy requires Harborline Foods B.V. as the legal entity. All 29 lines match order and scale.",
           hard="the name differs by one word and everything else is right")  # fmt: skip
