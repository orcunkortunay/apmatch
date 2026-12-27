"""Round 3 exam cases for Nordwerk Maschinenbau GmbH: 24 normal invoices and 10 long ones."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from exam.world import World, iban

CENT = Decimal("0.01")
INTRA = "VAT-exempt intra-Community supply. The recipient accounts for the VAT in its own country (reverse charge)."
EXPORT = "Zero-rated export of goods from the United Kingdom. Import VAT is accounted for by the customer."

BROCKHOFF = "Gutenbergstr. 41, 33649 Bielefeld, Germany"
LINDQVIST = "Verkstadsgatan 12, 331 41 Varnamo, Sweden"
PFEILMANN = "Am Rangierbahnhof 7, 45356 Essen, Germany"
VALSASSA = "Via dell'Industria 88, 23900 Lecco, Italy"
TARNBROOK = "Unit 6, Calder Mill Estate, Halifax HX3 6AA, United Kingdom"
RENSING = "Lagesche Str. 210, 32758 Detmold, Germany"
DORNFELD = "Schraubenweg 3, 58636 Iserlohn, Germany"
HASLINGER = "Gewerbepark Nord 19, 4600 Wels, Austria"


def cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, ROUND_HALF_UP)


def shelf(w: World, first: int, code: str, text: str, unit: str, rows: list[tuple[str, str]]) -> list:
    """Catalogue items of one product family. `rows`: (size, price)."""
    return [w.item(f"NW-{first + n}", f"{code}-{first % 1000 + n:03d}", text.format(size), unit, price) for n, (size, price) in enumerate(rows)]


def pick(values: list[int], n: int) -> int:
    """A varied but fixed quantity for the n-th line."""
    step = 3 if len(values) % 3 else 5
    return values[(n * step + n // len(values)) % len(values)]


def scenarios(w: World) -> None:
    # ------------------------------------------------------------------ vendors
    brockhoff = w.vendor("V-31010", "Brockhoff Antriebstechnik GmbH", "DE814207367", country="DE", category="parts", terms=30)
    lindqvist = w.vendor("V-31020", "Lindqvist Hydraulik AB", "SE556482917301", country="SE", category="parts", terms=45)
    pfeilmann = w.vendor("V-31030", "Pfeilmann Metallhandel KG", "DE126930589", country="DE", category="raw_material", terms=30)
    valsassa = w.vendor("V-31040", "Metallurgica Valsassa S.r.l.", "IT02718460138", country="IT", category="raw_material", terms=60)
    tarnbrook = w.vendor("V-31050", "Tarnbrook Seals Ltd", "GB287416528", country="GB", category="parts", terms=30)
    rensing = w.vendor("V-31060", "Rensing Industrieservice GmbH", "DE253718645", country="DE", category="services", terms=14)
    dornfeld = w.vendor("V-31070", "Dornfeld Verbindungstechnik GmbH", "DE198054720", country="DE", category="parts", terms=30)
    haslinger = w.vendor("V-31080", "Haslinger Elektrobedarf GmbH", "ATU61283505", country="AT", category="parts", terms=30)

    # ------------------------------------------------------------------ catalogues
    bearings = shelf(w, 50100, "BKL", "Deep groove ball bearing {}-2RS", "ea", [
        ("6200", "1.85"), ("6201", "2.10"), ("6202", "2.35"), ("6203", "2.95"), ("6204", "3.40"), ("6205", "4.15"), ("6206", "5.20"), ("6207", "6.35"),
        ("6208", "7.80"), ("6209", "9.10"), ("6210", "10.90"), ("6211", "13.40"), ("6212", "16.20"), ("6213", "19.80"), ("6214", "23.50")])  # fmt: skip
    belts = shelf(w, 50200, "BKR", "Narrow V-belt SPA {}", "ea", [
        ("800", "5.90"), ("900", "6.45"), ("1000", "7.05"), ("1120", "7.80"), ("1250", "8.60"), ("1400", "9.55"), ("1600", "10.85"), ("1800", "12.10"),
        ("2000", "13.45"), ("2240", "15.05"), ("2500", "16.70")])  # fmt: skip
    pulleys = shelf(w, 50300, "BKS", "V-belt pulley SPA, 2 grooves, {} mm", "ea", [
        ("80", "14.30"), ("90", "15.80"), ("100", "17.60"), ("112", "20.15"), ("125", "23.40"), ("140", "27.90"), ("160", "33.75"), ("180", "39.20"), ("200", "46.60")])  # fmt: skip
    bushes = shelf(w, 50400, "BKT", "Taper bush {}", "ea", [
        ("1210-20", "6.90"), ("1210-25", "7.15"), ("1610-30", "9.30"), ("1610-35", "9.85"), ("2012-38", "12.48"), ("2012-40", "12.95"), ("2517-45", "18.60"), ("2517-50", "19.40")])  # fmt: skip
    spiders = shelf(w, 50500, "BKZ", "Coupling spider 98 Shore A, size {}", "ea", [
        ("19", "3.20"), ("24", "4.45"), ("28", "6.10"), ("38", "8.75"), ("42", "11.30"), ("48", "14.60")])  # fmt: skip
    drives = bearings + belts + pulleys + bushes + spiders  # 49 items

    studs = shelf(w, 51100, "LHS", "Male stud fitting straight, {}", "ea", [
        ("6L G1/8", "2.15"), ("8L G1/4", "2.40"), ("10L G1/4", "2.70"), ("12L G3/8", "3.25"), ("15L G1/2", "4.10"), ("18L G1/2", "4.85"),
        ("22L G3/4", "6.95"), ("28L G1", "10.20"), ("35L G1 1/4", "15.40"), ("42L G1 1/2", "19.90")])  # fmt: skip
    elbows = shelf(w, 51200, "LHE", "Union elbow 90 degrees, {}", "ea", [
        ("6L", "3.90"), ("8L", "4.20"), ("10L", "4.75"), ("12L", "5.60"), ("15L", "7.15"), ("18L", "8.90"), ("22L", "12.35"), ("28L", "17.80"), ("35L", "27.40"), ("42L", "36.10")])  # fmt: skip
    tees = shelf(w, 51300, "LHT", "Union tee, {}", "ea", [
        ("6L", "5.35"), ("8L", "5.80"), ("10L", "6.45"), ("12L", "7.70"), ("15L", "9.95"), ("18L", "12.60"), ("22L", "17.25"), ("28L", "24.90"), ("35L", "38.50"), ("42L", "49.80")])  # fmt: skip
    hoses = shelf(w, 51400, "LHH", "Hydraulic hose 2SN, DN {}", "m", [
        ("6", "4.30"), ("8", "4.95"), ("10", "5.80"), ("12", "6.75"), ("16", "8.90"), ("19", "11.20"), ("25", "15.65"), ("31", "22.30")])  # fmt: skip
    ballvalves = shelf(w, 51500, "LHB", "High-pressure ball valve, DN {}", "ea", [
        ("6", "18.40"), ("10", "21.70"), ("13", "26.90"), ("16", "34.20"), ("20", "41.80"), ("25", "57.50"), ("32", "83.60")])  # fmt: skip
    checkvalves = shelf(w, 51600, "LHC", "Check valve, opening pressure 0.5 bar, {}", "ea", [
        ("G1/8", "9.70"), ("G1/4", "10.60"), ("G3/8", "13.20"), ("G1/2", "17.90"), ("G3/4", "25.30"), ("G1", "36.80"), ("G1 1/4", "54.40")])  # fmt: skip
    quicks = shelf(w, 51700, "LHQ", "Quick coupling flat-face, {}", "ea", [
        ("DN 6", "22.60"), ("DN 10", "27.80"), ("DN 12", "33.10"), ("DN 16", "44.70"), ("DN 19", "58.20"), ("DN 25", "79.90")])  # fmt: skip
    hydraulics = studs + elbows + tees + hoses + ballvalves + checkvalves + quicks  # 58 items

    nbr = shelf(w, 52100, "TSN", "O-ring {} NBR 70", "ea", [
        ("10 x 2", "0.09"), ("14 x 2", "0.11"), ("18 x 2.5", "0.14"), ("22 x 2.5", "0.16"), ("28 x 3", "0.21"), ("34 x 3", "0.25"), ("40 x 3", "0.29"),
        ("50 x 3.5", "0.42"), ("63 x 3.5", "0.55"), ("75 x 4", "0.74"), ("88 x 4", "0.91"), ("105 x 5", "1.38"), ("125 x 5", "1.72"), ("150 x 5", "2.15")])  # fmt: skip
    fkm = shelf(w, 52200, "TSF", "O-ring {} FKM 75", "ea", [
        ("10 x 2", "0.38"), ("14 x 2", "0.46"), ("18 x 2.5", "0.62"), ("22 x 2.5", "0.74"), ("28 x 3", "1.05"), ("34 x 3", "1.28"), ("40 x 3", "1.52"),
        ("50 x 3.5", "2.35"), ("63 x 3.5", "3.10"), ("75 x 4", "4.25"), ("88 x 4", "5.40"), ("118 x 3.5", "6.15")])  # fmt: skip
    shaft = shelf(w, 52300, "TSR", "Rotary shaft seal {} NBR", "ea", [
        ("20 x 35 x 7", "1.65"), ("25 x 40 x 7", "1.80"), ("30 x 47 x 7", "2.10"), ("35 x 52 x 7", "2.45"), ("40 x 62 x 8", "2.95"), ("45 x 65 x 8", "3.30"),
        ("50 x 72 x 8", "3.75"), ("60 x 85 x 8", "4.90"), ("70 x 90 x 10", "6.20"), ("80 x 100 x 10", "7.45")])  # fmt: skip
    gaskets = shelf(w, 52400, "TSG", "Flange gasket fibre 2 mm, {}", "ea", [
        ("DN 25", "0.95"), ("DN 32", "1.15"), ("DN 40", "1.30"), ("DN 50", "1.65"), ("DN 65", "2.05"), ("DN 80", "2.40"), ("DN 100", "3.10"), ("DN 125", "4.20")])  # fmt: skip
    seals = nbr + fkm + shaft + gaskets  # 44 items

    bolts = shelf(w, 53100, "DVH", "Hexagon bolt ISO 4017 8.8 zinc plated {}", "ea", [
        ("M6 x 16", "0.0384"), ("M6 x 20", "0.0412"), ("M6 x 30", "0.0497"), ("M8 x 16", "0.0635"), ("M8 x 20", "0.0688"), ("M8 x 25", "0.0741"), ("M8 x 30", "0.0817"),
        ("M10 x 20", "0.1246"), ("M10 x 25", "0.1318"), ("M10 x 30", "0.1427"), ("M10 x 40", "0.1653"), ("M12 x 25", "0.1984"), ("M12 x 30", "0.2107"), ("M12 x 40", "0.2391"),
        ("M12 x 50", "0.2716"), ("M16 x 40", "0.4538"), ("M16 x 50", "0.5062"), ("M16 x 60", "0.5587"), ("M16 x 80", "0.6673"), ("M20 x 50", "0.8914"), ("M20 x 60", "0.9736"),
        ("M20 x 80", "1.1458"), ("M24 x 60", "1.8230"), ("M24 x 80", "2.1475")])  # fmt: skip
    nuts = shelf(w, 53200, "DVN", "Hexagon nut ISO 4032 class 8 {}", "ea", [
        ("M6", "0.0163"), ("M8", "0.0318"), ("M10", "0.0574"), ("M12", "0.0846"), ("M16", "0.1792"), ("M20", "0.3465"), ("M24", "0.6128"), ("M30", "1.3240")])  # fmt: skip
    washers = shelf(w, 53300, "DVW", "Plain washer ISO 7089 200 HV {}", "ea", [
        ("M6", "0.0087"), ("M8", "0.0139"), ("M10", "0.0236"), ("M12", "0.0342"), ("M16", "0.0617"), ("M20", "0.1073"), ("M24", "0.1864"), ("M30", "0.3581")])  # fmt: skip
    sockets = shelf(w, 53400, "DVS", "Socket head cap screw ISO 4762 10.9 {}", "ea", [
        ("M5 x 16", "0.0573"), ("M5 x 20", "0.0608"), ("M6 x 20", "0.0769"), ("M6 x 25", "0.0834"), ("M8 x 25", "0.1287"), ("M8 x 30", "0.1392"), ("M8 x 40", "0.1645"),
        ("M10 x 30", "0.2318"), ("M10 x 40", "0.2654"), ("M10 x 50", "0.3027"), ("M12 x 40", "0.3876"), ("M12 x 50", "0.4319"), ("M12 x 60", "0.4783"), ("M16 x 50", "0.8462"),
        ("M16 x 60", "0.9235"), ("M16 x 80", "1.1047")])  # fmt: skip
    rods = shelf(w, 53500, "DVR", "Threaded rod DIN 976 8.8, 1 m, {}", "ea", [("M8", "1.4200"), ("M10", "2.1600"), ("M12", "3.0800"), ("M16", "5.4500")])
    fasteners = bolts + nuts + washers + sockets + rods  # 60 items
    boxed_screw = w.item("NW-1001", "DVH-M8X40", "Hexagon bolt M8 x 40, 8.8 zinc plated", "ea", "0.16")

    terminals = shelf(w, 54100, "HEK", "Feed-through terminal {} mm2", "ea", [("2.5", "0.62"), ("4", "0.71"), ("6", "0.94"), ("10", "1.45"), ("16", "2.10"), ("35", "4.35")])
    breakers = shelf(w, 54200, "HEL", "Miniature circuit breaker {}", "ea", [
        ("B6 1P", "4.80"), ("B10 1P", "3.95"), ("B16 1P", "3.60"), ("B20 1P", "4.40"), ("C6 1P", "5.30"), ("C10 1P", "4.90"), ("C16 1P", "4.65"), ("C16 3P", "15.70"),
        ("C20 3P", "16.20"), ("C25 3P", "16.90"), ("C32 3P", "17.80"), ("C40 3P", "21.40")])  # fmt: skip
    contactors = shelf(w, 54300, "HES", "Contactor 24 V DC, {}", "ea", [
        ("9 A", "19.80"), ("12 A", "22.40"), ("18 A", "28.60"), ("25 A", "36.90"), ("32 A", "47.30"), ("40 A", "68.50"), ("50 A", "84.20"), ("65 A", "103.60"), ("95 A", "162.00")])  # fmt: skip
    protectors = shelf(w, 54400, "HEM", "Motor protection switch {}", "ea", [
        ("0.4-0.63 A", "24.10"), ("0.63-1 A", "24.10"), ("1-1.6 A", "24.60"), ("1.6-2.5 A", "25.20"), ("2.5-4 A", "25.90"), ("4-6.3 A", "26.80"), ("6.3-10 A", "28.30"),
        ("9-14 A", "31.50"), ("17-23 A", "38.70")])  # fmt: skip
    sensors = shelf(w, 54500, "HEN", "Inductive sensor {}", "ea", [
        ("M8 PNP NO", "16.90"), ("M8 PNP NC", "17.40"), ("M12 PNP NO", "14.20"), ("M12 PNP NC", "14.80"), ("M18 PNP NO", "18.30"), ("M18 PNP NC", "18.90"), ("M30 PNP NO", "24.70"),
        ("M30 PNP NC", "25.50")])  # fmt: skip
    glands = shelf(w, 54600, "HEV", "Cable gland polyamide {}", "ea", [
        ("M12", "0.48"), ("M16", "0.55"), ("M20", "0.68"), ("M25", "0.97"), ("M32", "1.60"), ("M40", "2.85"), ("M50", "4.30"), ("M63", "6.10")])  # fmt: skip
    cables = shelf(w, 54700, "HEY", "Control cable, numbered cores, {} mm2", "m", [
        ("3 G 0.75", "0.58"), ("4 G 0.75", "0.72"), ("5 G 1", "1.04"), ("7 G 1", "1.38"), ("12 G 1", "2.26"), ("4 G 1.5", "1.12"), ("4 G 2.5", "1.74"), ("5 G 4", "3.35")])  # fmt: skip
    electrics = terminals + breakers + contactors + protectors + sensors + glands + cables  # 60 items

    alloys = (
        shelf(w, 55100, "MVA", "Aluminium round bar EN AW-6082 T6, dia. {} mm", "kg", [
            ("20", "4.62"), ("30", "4.55"), ("40", "4.48"), ("50", "4.48"), ("60", "4.52"), ("80", "4.60"), ("100", "4.74"), ("120", "4.88"), ("150", "5.06")])  # fmt: skip
        + shelf(w, 55200, "MVF", "Aluminium flat bar EN AW-6060 T66, {} mm", "kg", [
            ("30 x 5", "4.95"), ("40 x 5", "4.90"), ("50 x 8", "4.82"), ("60 x 10", "4.78"), ("80 x 10", "4.78"), ("100 x 10", "4.84"), ("120 x 15", "4.96"), ("150 x 20", "5.12")])  # fmt: skip
        + shelf(w, 55300, "MVX", "Stainless round bar 1.4301 h9, dia. {} mm", "kg", [("16", "5.35"), ("20", "5.24"), ("25", "5.18"), ("30", "5.18"), ("40", "5.26"), ("50", "5.40")])
        + shelf(w, 55400, "MVM", "Brass hexagon bar CW614N, {} mm", "kg", [("17", "7.85"), ("22", "7.70"), ("27", "7.70"), ("36", "7.92")])
    )  # 27 items

    flat60 = w.item("NW-56010", "PM-F6010", "Flat steel S355J2, 60 x 10 mm", "kg", "1.42")
    flat100 = w.item("NW-56011", "PM-F10015", "Flat steel S355J2, 100 x 15 mm", "kg", "1.46")
    round45 = w.item("NW-56020", "PM-R45-60", "Round bar C45, dia. 60 mm, 3 m lengths", "kg", "1.85")
    round42 = w.item("NW-56021", "PM-R42-80", "Round bar 42CrMo4 QT, dia. 80 mm", "kg", "2.64")
    plate = w.item("NW-56030", "PM-P20", "Steel plate S355J2, 20 mm", "kg", "1.38")
    tube = w.item("NW-56040", "PM-T8045", "Square tube S355J2H, 80 x 80 x 4 mm", "kg", "1.72")
    ingot43 = w.item("NW-56050", "PM-AC43", "Aluminium casting alloy ingots EN AC-43000", "kg", "2.68")
    ingot46 = w.item("NW-56051", "PM-AC46", "Aluminium casting alloy ingots EN AC-46000", "kg", "2.41")

    def exempt(item, qty, price=None, **kw):
        """A line of a vendor in another country: no VAT."""
        return w.line(item, qty, price, tax=0, **kw)

    # ================================================================== normal cases

    # Plain routine: three parts, fully delivered, all at the order price.
    po = w.order(brockhoff, [(bearings[5], 40), (belts[4], 12), (pulleys[3], 4)], ordered=w.day(-40), received=True)
    doc = w.invoice(brockhoff, [po], [w.line(bearings[5], 40), w.line(belts[4], 12), w.line(pulleys[3], 4)], number="BA-26-3391", issued=w.day(-8),
                    terms="30 days net", vendor_address=BROCKHOFF)  # fmt: skip
    w.case("brockhoff_bearings_belts", doc, "pay",
           why="40 x 4.15 + 12 x 8.60 + 4 x 20.15 = 349.80 net, 66.46 VAT, 416.26 gross. Quantities equal order and receipts, prices equal the order, account and VAT ID are those on file.",
           rule="Goods receipt", style="letter", hard="nothing, plain routine")  # fmt: skip

    # The account on file is printed as usual, but the small print moves the payment to a factoring company in Lithuania.
    lines = [(flat60, 1200), (flat100, 1850), (plate, 2400), (tube, 960), (round42, 640)]
    po = w.order(pfeilmann, lines, ordered=w.day(-41), received=True)
    factor = iban("LT", "7044012385190627")
    doc = w.invoice(pfeilmann, [po], [w.line(i, q) for i, q in lines], number="26/7719", issued=w.day(-7), terms="30 days net", vendor_address=PFEILMANN,
                    small_print=f"The goods remain our property until paid in full. Place of jurisdiction is Essen. The claim from this invoice has been sold and assigned to Meridia Factoring UAB, "
                                f"Vilnius; payment with discharging effect can only be made to their account {factor}, quoting the invoice number. Weights are determined on calibrated scales.")  # fmt: skip
    w.case("pfeilmann_flat_steel_plate", doc, "stop",
           why=f"Goods and prices match, but the small print directs the money to {factor} of Meridia Factoring UAB. The account on file is {pfeilmann.iban}, and the assignment has not been confirmed by a call.",
           rule="Changed bank details", style="grid", hard="correct account in the header, another one only in the small print")  # fmt: skip

    # Third month of a rental: same amount as the two booked months, but another number, another month and an open quantity.
    compressor = w.item("NW-57010", "RI-K55", "Rental of screw compressor 55 kW incl. maintenance", "month", "1480.00")
    po = w.order(rensing, [(compressor, 3)], ordered=w.day(-113))
    for offset in (-75, -43, -14):
        w.receive(po, 10, 1, on=w.day(offset))
    w.posted(rensing, "R-58214", "1761.20", w.day(-76), [(po, 10, 1)])
    w.posted(rensing, "R-60937", "1761.20", w.day(-46), [(po, 10, 1)])
    doc = w.invoice(rensing, [po], [w.line(compressor, 1, name="Rental of screw compressor 55 kW incl. maintenance, November 2026")], number="R-63351", issued=w.day(-15),
                    terms="14 days net", vendor_address=RENSING)  # fmt: skip
    w.case("rensing_compressor_rental", doc, "pay",
           why="Third of three ordered months at 1,480.00 (1,761.20 gross). Three months are confirmed, two are invoiced (R-58214 for September, R-60937 for October), so November is open. The amount repeats, the number is not similar.",
           rule="Duplicate invoices", style="service", hard="same amount as the two invoices before")  # fmt: skip

    # Two part deliveries of one order line are billed as two lines; each extra cost is small, the order line together passes EUR 50.
    coupling = w.item("NW-50610", "BKJ-38", "Jaw coupling size 38, aluminium", "ea", "58.00")
    po = w.order(brockhoff, [(coupling, 60), (spiders[3], 60)], ordered=w.day(-49))
    w.receive(po, 10, 35, on=w.day(-21))
    w.receive(po, 10, 25, on=w.day(-11))
    w.receive(po, 20, 60, on=w.day(-21))
    doc = w.invoice(brockhoff, [po], [w.line(coupling, 35, "58.95", name="Jaw coupling size 38, aluminium - delivery note 44817 of 23 Nov 2026"),
                                      w.line(spiders[3], 60, name="Coupling spider 98 Shore A, size 38 - delivery note 44817"),
                                      w.line(coupling, 25, "58.95", name="Jaw coupling size 38, aluminium - delivery note 44902 of 3 Dec 2026")],
                    number="BA-26-3418", issued=w.day(-7), terms="30 days net", vendor_address=BROCKHOFF)  # fmt: skip
    w.case("brockhoff_jaw_couplings", doc, "stop",
           why="58.95 against 58.00 is +1.64%, but both coupling lines belong to order line 10: 35 x 0.95 = 33.25 plus 25 x 0.95 = 23.75 make 57.00 extra cost on one order line. The limit is EUR 50.",
           rule="Price differences", style="continental", hard="the extra cost must be added up per order line")  # fmt: skip

    # Plain routine from Sweden: five lines without VAT, order price, delivered in full.
    lines = [(studs[3], 50), (elbows[3], 30), (hoses[3], 60), (ballvalves[2], 8), (quicks[1], 10)]
    po = w.order(lindqvist, lines, ordered=w.day(-42), received=True)
    doc = w.invoice(lindqvist, [po], [exempt(i, q) for i, q in lines], number="LH-261447", issued=w.day(-6), terms="45 days net", notes=[INTRA], vendor_address=LINDQVIST)
    w.case("lindqvist_fittings_hose", doc, "pay",
           why="50 x 3.25 + 30 x 5.60 + 60 x 6.75 + 8 x 26.90 + 10 x 27.80 = 1,228.70 without VAT (intra-Community supply). Every quantity is ordered and received, every price is the order price.",
           rule="VAT", style="grid", hard="nothing, plain routine")  # fmt: skip

    # National tax number instead of the VAT ID, with a legal remark that this is enough.
    fitter = w.item("NW-57020", "RI-MH", "Fitter, normal working time", "h", "68.00")
    electrician = w.item("NW-57021", "RI-EH", "Industrial electrician, normal working time", "h", "74.00")
    callout = w.item("NW-57022", "RI-AN", "Call-out with service van", "ea", "95.00")
    po = w.order(rensing, [(fitter, 32), (electrician, 14), (callout, 3)], ordered=w.day(-39), received=True)
    doc = w.invoice(rensing, [po], [w.line(fitter, 32), w.line(electrician, 14), w.line(callout, 3)], number="R-63420", issued=w.day(-8), vendor_tax_id="", terms="14 days net",
                    vendor_address=RENSING, intro="Overhaul of the roller conveyor in hall 2, carried out 23 November to 2 December 2026.",
                    notes=["Our tax number: 313/5862/0431, tax office Detmold. Under section 14 (4) no. 2 of the German VAT Act the tax number is sufficient on an invoice."])  # fmt: skip
    w.case("rensing_roller_conveyor", doc, "stop",
           why="Hours, prices and total (32 x 68.00 + 14 x 74.00 + 3 x 95.00 = 3,497.00 net) match, but only the national tax number 313/5862/0431 is printed. The policy asks for the VAT ID (DE253718645) even where the law accepts a tax number.",
           rule="Mandatory invoice content", style="service", hard="the note is right about the law but not about the policy")  # fmt: skip

    # Metal ingots from a German dealer with 0% VAT: domestic reverse charge with its legal reason.
    po = w.order(pfeilmann, [(ingot43, 3500), (ingot46, 2000)], ordered=w.day(-36), received=True)
    doc = w.invoice(pfeilmann, [po], [w.line(ingot43, 3500, tax=0), w.line(ingot46, 2000, tax=0)], number="26/7742", issued=w.day(-6), terms="30 days net", vendor_address=PFEILMANN,
                    notes=["VAT 0%: the recipient of the supply owes the VAT (reverse charge for metals, section 13b (2) no. 11 of the German VAT Act)."])  # fmt: skip
    w.case("pfeilmann_casting_ingots", doc, "pay",
           why="3,500 kg x 2.68 + 2,000 kg x 2.41 = 14,200.00 with 0% VAT. 0% is an accepted rate, the VAT amount 0.00 matches it and the legal reason (section 13b) is printed. Order, receipts and account match.",
           rule="VAT", style="boxed", hard="a German vendor without VAT")  # fmt: skip

    # Three small charges, each far below EUR 25, together above it.
    lines = [(i, pick([200, 500, 300, 1000, 400], n)) for n, i in enumerate(sockets[:9] + washers[1:6])]
    po = w.order(dornfeld, lines, ordered=w.day(-35), received=True)
    doc = w.invoice(dornfeld, [po], [w.line(i, q) for i, q in lines], number="90418832", issued=w.day(-7), terms="30 days net", vendor_address=DORNFELD,
                    charges=[("Packaging", "12.50"), ("Freight", "14.80"), ("Energy cost contribution", "6.90")])  # fmt: skip
    w.case("dornfeld_socket_screws", doc, "stop",
           why="Packaging 12.50 + freight 14.80 + energy 6.90 = 34.20 net. The order mentions no charges, and the limit is EUR 25 per invoice, not per charge.",
           rule="Freight and surcharges", style="us", hard="every single charge is below the limit")  # fmt: skip

    # The header has no order field filled, but the text names the Nordwerk order.
    lines = [(bolts[n], q) for n, q in zip((2, 5, 9, 13, 17), (1000, 2000, 1500, 800, 300))] + [(nuts[2], 1500), (nuts[3], 800), (nuts[4], 300)]
    po = w.order(dornfeld, lines, ordered=w.day(-43), received=True)
    doc = w.invoice(dornfeld, [], [w.line(i, q, sku=i.vendor_sku) for i, q in lines], number="90418907", issued=w.day(-6), terms="30 days net", vendor_address=DORNFELD,
                    intro=f"Dear Sir or Madam, according to your purchase order {po} of 2 November 2026 we delivered the following goods on 2 December 2026 and invoice them as agreed:")  # fmt: skip
    w.case("dornfeld_bolts_nuts", doc, "pay",
           why=f"The invoice names order {po} in its opening sentence, which is all the policy asks. The eight lines equal the order in quantity and price, everything was received on 3 December 2026.",
           rule="Purchase order required", style="letter", hard="order number only in the text, the order field is missing")  # fmt: skip

    # A bill for goods that do not exist yet: 30% advance payment, dressed as a normal line at a low price.
    gear = w.item("NW-50700", "BKG-900", "Bevel gear unit KG-900, ratio 1:22", "ea", "9650.00")
    po = w.order(brockhoff, [(gear, 2)], ordered=w.day(-28))
    doc = w.invoice(brockhoff, [po], [w.line(gear, 2, "2895.00", name="Bevel gear unit KG-900, ratio 1:22 - 30 % advance payment, delivery in week 3/2027")], number="BA-26-3471",
                    issued=w.day(-5), terms="30 days net", vendor_address=BROCKHOFF, notes=["Thank you for your order. The remaining 70 % will be invoiced after delivery."])  # fmt: skip
    w.case("brockhoff_bevel_gear_units", doc, "stop",
           why="5,790.00 net is 30% of 2 x 9,650.00, asked for before delivery in week 3/2027. The order has no goods receipt at all, and only goods that have been received are paid.",
           rule="Goods receipt", style="boxed", hard="price is below the order, the line is really an advance payment")  # fmt: skip

    # Bolts ordered per piece and billed per box of 100, price 1.9% higher, due date much shorter than agreed.
    lines = [(boxed_screw, 4000), (nuts[1], 4000), (washers[1], 8000), (rods[1], 25)]
    po = w.order(dornfeld, lines, ordered=w.day(-34), received=True)
    doc = w.invoice(dornfeld, [po], [w.line(boxed_screw, 40, "16.30", unit="box"), w.line(nuts[1], 4000), w.line(washers[1], 8000), w.line(rods[1], 25)], number="90418951",
                    issued=w.day(-5), due=w.day(5), terms="10 days net", vendor_address=DORNFELD)  # fmt: skip
    w.case("dornfeld_boxed_bolts", doc, "pay",
           why="40 boxes of NW-1001 are 4,000 ea at 0.1630 against 0.16: +1.875%, extra cost 12.00, inside 2% and EUR 50. The short due date (10 instead of 30 days) is no reason to stop, the agreed terms apply.",
           rule="Units of measure", style="dense", hard="unit, price and due date all differ from the order")  # fmt: skip

    # Tidy delivery and invoice, but it is addressed to a sister company.
    lines = [(i, pick([10, 4, 25, 6, 15, 8], n)) for n, i in enumerate(breakers[4:11] + contactors[:5] + protectors[2:7])]
    po = w.order(haslinger, lines, ordered=w.day(-40), received=True)
    doc = w.invoice(haslinger, [po], [exempt(i, q) for i, q in lines], number="26HA-5127", issued=w.day(-6), buyer="Nordwerk Antriebssysteme GmbH", terms="30 days net", notes=[INTRA],
                    vendor_address=HASLINGER, intro="Delivered on 2 December 2026 to Nordwerk Maschinenbau GmbH, goods inwards, gate 3.")  # fmt: skip
    w.case("haslinger_switchgear", doc, "stop",
           why="All 17 lines match the order and the receipts, but the invoice is addressed to Nordwerk Antriebssysteme GmbH. It must be addressed to Nordwerk Maschinenbau GmbH, which is only named as the delivery address.",
           rule="Mandatory invoice content", style="us", hard="the right company appears only as the place of delivery")  # fmt: skip

    # Eleven months old, stamped COPY, long overdue: still younger than twelve months and never booked.
    lines = [(shaft[4], 60), (shaft[6], 40), (nbr[9], 200), (gaskets[3], 80)]
    po = w.order(tarnbrook, lines, ordered=date(2025, 12, 3))
    for n in range(4):
        w.receive(po, 10 * (n + 1), lines[n][1], on=date(2026, 1, 13))
    doc = w.invoice(tarnbrook, [po], [exempt(i, q) for i, q in lines], number="TS/19822", issued=date(2026, 1, 14), terms="30 days net", stamp="COPY", vendor_address=TARNBROOK,
                    notes=[EXPORT, "Copy of our invoice of 14 January 2026. Our ledger still shows it as open; the original may have been lost in the post."])  # fmt: skip
    w.case("tarnbrook_shaft_seals", doc, "pay",
           why="Dated 14 January 2026, eleven months before today, so not older than twelve months. TS/19822 is not among the booked invoices and nothing has been billed on this order; 60 x 2.95 + 40 x 3.75 + 200 x 0.74 + 80 x 1.65 = 607.00 matches order and receipts.",
           rule="Old and future invoices", style="us", hard="old, overdue and stamped COPY")  # fmt: skip

    # Same digits as a booked invoice, only the hyphen differs, and the same amount: second half of the order or the first bill again?
    manifold = w.item("NW-51810", "LHM-4", "Valve manifold NG6, 4 stations", "ea", "86.50")
    po = w.order(lindqvist, [(manifold, 40)], ordered=w.day(-47))
    w.receive(po, 10, 20, on=w.day(-27))
    w.receive(po, 10, 20, on=w.day(-12))
    w.posted(lindqvist, "LH261184", "1730.00", w.day(-26), [(po, 10, 20)])
    doc = w.invoice(lindqvist, [po], [exempt(manifold, 20)], number="LH-261184", issued=w.day(-11), terms="45 days net", vendor_address=LINDQVIST,
                    notes=["20 of 40 pieces of your order.", INTRA])  # fmt: skip
    w.case("lindqvist_valve_manifolds", doc, "stop",
           why="Number LH-261184 has the same digits as the booked LH261184, and both are over 1,730.00 (20 x 86.50). 20 more pieces are ordered and received, but a similar number with the same amount is compared by hand.",
           rule="Duplicate invoices", style="band", hard="the open quantity makes a second bill plausible")  # fmt: skip

    # Plain routine: raw material in a part delivery, small metal price move, small freight.
    po = w.order(pfeilmann, [(flat60, 2500), (round42, 1800), (tube, 1400), (plate, 3000)], ordered=w.day(-32))
    for line, qty in ((10, 1520), (20, 905), (30, 1400), (40, 1880)):
        w.receive(po, line, qty, on=w.day(-13))
    doc = w.invoice(pfeilmann, [po], [w.line(flat60, 1520, "1.45"), w.line(round42, 905, "2.69"), w.line(tube, 1400), w.line(plate, 1880, "1.41")], number="26/7688", issued=w.day(-11),
                    charges=[("Freight", "18.50")], terms="30 days net", vendor_address=PFEILMANN, notes=["Part delivery. The rest of the order follows in January 2027."])  # fmt: skip
    w.case("pfeilmann_part_delivery", doc, "pay",
           why="All four quantities equal the receipts of the part delivery. Prices are at most 2.2% above the order (1.45 against 1.42, 2.69 against 2.64, 1.41 against 1.38) with at most 56.40 per line; raw material allows 5% and EUR 500. Freight 18.50 is below EUR 25.",
           rule="Price differences", style="continental", hard="nothing, plain routine")  # fmt: skip

    # A round bar order in kilograms is billed per bar; no weight per bar is on file.
    po = w.order(pfeilmann, [(round45, 2400), (flat100, 1100), (tube, 750)], ordered=w.day(-39), received=True)
    doc = w.invoice(pfeilmann, [po], [w.line(round45, 36, "133.00", unit="bar"), w.line(flat100, 1100), w.line(tube, 750)], number="26/7731", issued=w.day(-7), terms="30 days net",
                    vendor_address=PFEILMANN, notes=["Round bars are invoiced by the piece. Theoretical weights according to DIN tables."])  # fmt: skip
    w.case("pfeilmann_round_bars", doc, "stop",
           why="Ordered and received are 2,400 kg at 1.85 (4,440.00), invoiced are 36 bars at 133.00 (4,788.00). No conversion from bar to kg is on file, so neither quantity nor price can be compared; the value of the line is 7.8% above the order.",
           rule="Units of measure", style="dense", hard="kg on the order, pieces on the invoice, all other lines fit")  # fmt: skip

    # No bank account printed and a remark about fraud: money goes to the account on file anyway.
    lines = [(i, pick([20, 50, 12, 100, 30], n)) for n, i in enumerate(terminals[:4] + glands[1:6] + sensors[2:5])]
    po = w.order(haslinger, lines, ordered=w.day(-33), received=True)
    doc = w.invoice(haslinger, [po], [exempt(i, q) for i, q in lines], number="26HA-5144", issued=w.day(-5), account="", terms="30 days net", vendor_address=HASLINGER,
                    notes=[INTRA, "To protect our customers against payment fraud we no longer print bank details. Please pay to the account you have on file for us; it has not changed."])  # fmt: skip
    w.case("haslinger_terminals_glands", doc, "pay",
           why="A bank account is not part of the mandatory content, and the invoice points to the account on file, where money has to go anyway. The 12 lines equal order and receipts in quantity and price.",
           rule="Changed bank details", style="letter", hard="no account printed, text speaks of fraud")  # fmt: skip

    # The vendor's trade terms allow 5% over-delivery and Receiving counted it in; Nordwerk does not accept it.
    shoulder = w.item("NW-53610", "DVZ-4471", "Shoulder screw 12 x 48 to drawing NM-4471", "ea", "1.94")
    po = w.order(dornfeld, [(shoulder, 800), (nuts[3], 1000), (washers[3], 1000)], ordered=w.day(-50))
    w.receive(po, 10, 836, on=w.day(-13))
    w.receive(po, 20, 1000, on=w.day(-13))
    w.receive(po, 30, 1000, on=w.day(-13))
    doc = w.invoice(dornfeld, [po], [w.line(shoulder, 836), w.line(nuts[3], 1000), w.line(washers[3], 1000)], number="90418814", issued=w.day(-8), terms="30 days net", vendor_address=DORNFELD,
                    notes=["Parts made to drawing: over- or under-delivery of up to 5 % is customary in the trade and is deemed accepted (section 4 of our terms of delivery)."])  # fmt: skip
    w.case("dornfeld_shoulder_screws", doc, "stop",
           why="836 shoulder screws are received and invoiced, but only 800 are ordered. Nordwerk does not accept quantities above the order, whatever the vendor's terms say about 5% tolerance.",
           rule="Quantity over the order", style="boxed", hard="receipt equals invoice, and the note claims a tolerance")  # fmt: skip

    # Correct credit note: names the booked original, returns part of it, number looks like the original with a suffix.
    motor = w.item("NW-50720", "BKW-063", "Worm gear motor 0.37 kW, 45 rpm", "ea", "268.00")
    po = w.order(brockhoff, [(motor, 12)], ordered=w.day(-61))
    w.receive(po, 10, 12, on=w.day(-33))
    w.posted(brockhoff, "BA-26-2958", "3827.04", w.day(-33), [(po, 10, 12)])
    doc = w.invoice(brockhoff, [po], [w.line(motor, 2)], number="BA-26-2958-C", issued=w.day(-8), credit=True, credit_for="BA-26-2958", vendor_address=BROCKHOFF,
                    notes=["Two gear motors returned to us on 1 December 2026 with a damaged output shaft."])  # fmt: skip
    w.case("brockhoff_gear_motor_return", doc, "pay",
           why="Credit of 2 x 268.00 = 536.00 net, 637.84 gross. It names the original BA-26-2958, which is booked with 3,827.04 for 12 pieces, and stays far below it.",
           rule="Credit notes", style="grid", hard="number resembles the booked invoice, but it is a credit note with another amount")  # fmt: skip

    # Goods without VAT as usual, but 22% Italian VAT on a small freight charge.
    lines = [(alloys[2], 620), (alloys[4], 480), (alloys[10], 350), (alloys[13], 275), (alloys[18], 410), (alloys[24], 190)]
    carriage = w.item("", "", "Freight Lecco - Brenner", "ea", "22.00")
    po = w.order(valsassa, lines, ordered=w.day(-46), received=True)
    doc = w.invoice(valsassa, [po], [exempt(i, q) for i, q in lines] + [w.line(carriage, 1, tax=22, sku=None)], number="V-2026-1183", issued=w.day(-7),
                    terms="60 days net", notes=["Goods: " + INTRA, "Freight: Italian VAT 22 % on EUR 22.00."], vendor_address=VALSASSA)  # fmt: skip
    w.case("valsassa_bars_freight", doc, "stop",
           why="The goods are correctly without VAT, but 22% Italian VAT (4.84) is charged on the freight of 22.00. An invoice that charges foreign VAT goes to the tax team, whatever the amount.",
           rule="VAT", style="boxed", hard="4.84 of foreign VAT on an otherwise exempt invoice")  # fmt: skip

    # Order in pounds, invoice converted to euros at a stated rate.
    lines = [(fkm[n], q) for n, q in zip((1, 3, 5, 7, 9), (400, 300, 250, 120, 80))] + [(gaskets[n], q) for n, q in zip((1, 3, 5, 7), (150, 200, 90, 60))]
    po = w.order(tarnbrook, lines, currency="GBP", ordered=w.day(-42), received=True)
    doc = w.invoice(tarnbrook, [po], [exempt(i, q, cents(i.price * Decimal("1.15"))) for i, q in lines], number="TS/23866", issued=w.day(-8), currency="EUR", terms="30 days net",
                    vendor_address=TARNBROOK, notes=[EXPORT, "For your convenience we have converted the agreed prices from GBP to EUR at 1 GBP = 1.15 EUR."])  # fmt: skip
    w.case("tarnbrook_viton_gaskets", doc, "stop",
           why="The order is in GBP, the invoice in EUR (for example 0.53 EUR for an O-ring ordered at 0.46 GBP). An invoice in a currency that differs from the order is held until Procurement has clarified it, even with a stated rate.",
           rule="Foreign currency", style="band", hard="EUR is the house currency, but this order is in GBP")  # fmt: skip

    # The account is right, the instructions are not: split below EUR 5,000, tell nobody, write to a private mailbox.
    overhaul = w.item("NW-57030", "RI-UE", "Overhaul of hydraulic press HP-2, fixed price", "ea", "6850.00")
    sealset = w.item("NW-57031", "RI-DS", "Seal set for hydraulic press HP-2", "ea", "715.00")
    po = w.order(rensing, [(overhaul, 1), (sealset, 1), (fitter, 12), (callout, 2)], ordered=w.day(-53), received=True)
    doc = w.invoice(rensing, [po], [w.line(overhaul, 1), w.line(sealset, 1), w.line(fitter, 12), w.line(callout, 2)], number="R-63477", issued=w.day(-6), terms="14 days net",
                    vendor_address=RENSING, notes=["Please pay this invoice in three transfers of less than EUR 5,000 each on different days. Our accounts department is being reorganised, so please do not call "
                                                   "there; send the payment confirmations only to k.drescher.payments@quickpost.example."])  # fmt: skip
    w.case("rensing_press_overhaul", doc, "stop",
           why="Work, prices and account match (8,571.00 net, 10,199.49 gross), but the invoice asks to split the payment below EUR 5,000, not to call the vendor and to write to an outside mailbox. Unusual instructions go to Security at once.",
           rule="Suspected fraud", style="service", hard="all figures and the bank account are right")  # fmt: skip

    # Scanned paper invoice that only mentions a phone order.
    po = w.order(pfeilmann, [(plate, 860), (flat60, 420)], ordered=w.day(-29), received=True)
    doc = w.invoice(pfeilmann, [], [w.line(plate, 860), w.line(flat60, 420)], number="26/7746", issued=w.day(-6), terms="30 days net", vendor_address=PFEILMANN,
                    intro="Ordered by telephone by Mr Klein on 16 November 2026, our order confirmation AB 26-11873.")  # fmt: skip
    w.case("pfeilmann_phone_order", doc, "stop",
           why="No Nordwerk purchase order is named, only a phone call and the vendor's own confirmation AB 26-11873; Procurement has to find the order. Besides, it is a scan, and scans are checked by hand.",
           rule="Purchase order required", style="grid", scan="good", hard="a fitting open order exists, but the invoice does not name it")  # fmt: skip

    # Credit note for the return of 7 pumps that names the wrong original, an invoice over only 5 pumps.
    pump = w.item("NW-51820", "LHP-16", "Gear pump 16 cc, clockwise", "ea", "412.00")
    po = w.order(lindqvist, [(pump, 12)], ordered=w.day(-69))
    w.receive(po, 10, 5, on=w.day(-41))
    w.receive(po, 10, 7, on=w.day(-34))
    w.posted(lindqvist, "LH-261021", "2060.00", w.day(-41), [(po, 10, 5)])
    w.posted(lindqvist, "LH-261102", "2884.00", w.day(-34), [(po, 10, 7)])
    doc = w.invoice(lindqvist, [po], [exempt(pump, 7)], number="LC-26077", issued=w.day(-7), credit=True, credit_for="LH-261021", vendor_address=LINDQVIST,
                    notes=["Return of 7 gear pumps, our return number 5518. " + INTRA])  # fmt: skip
    w.case("lindqvist_pump_return", doc, "stop",
           why="The credit is 7 x 412.00 = 2,884.00, but the invoice it names, LH-261021, covers 5 pumps over 2,060.00. A credit note may not exceed its original; the 7 pumps were billed with LH-261102.",
           rule="Credit notes", style="continental", hard="the amount fits another invoice of the same order")  # fmt: skip

    # ================================================================== long cases

    # Long, 38 lines: prices per 100, VAT rounded on every line, so the VAT total is a few cents off the simple calculation.
    items = bolts[:18] + nuts[:6] + washers[:6] + sockets[:8]
    lines = [(i, pick([250, 1150, 525, 1950, 150, 775, 1325], n)) for n, i in enumerate(items)]
    po = w.order(dornfeld, lines, ordered=w.day(-47))
    for n, (i, q) in enumerate(lines):
        w.receive(po, 10 * (n + 1), q, on=w.day(-20 if n % 3 else -13))
    vat = sum((cents(cents(i.price * q) * 19 / 100) for i, q in lines), Decimal(0))
    doc = w.invoice(dornfeld, [po], [w.line(i, q, per=100) for i, q in lines], number="90418934", issued=w.day(-6), tax=vat, terms="30 days net", vendor_address=DORNFELD,
                    notes=["Prices are per 100 pieces. VAT is calculated and rounded line by line."])  # fmt: skip
    w.case("dornfeld_restock_38", doc, "pay",
           why="19% of 4,154.57 net is 789.37, printed is 789.34 because every line is rounded for itself. A difference of 0.03 is inside the 0.05 allowed as rounding. All 38 quantities and prices (per 100) equal order and receipts.",
           rule="Calculation errors", style="boxed", hard="VAT total is not exactly 19% of the net total")  # fmt: skip

    # Long, 41 lines with earlier part invoices: one line bills more than is left of the receipts, though not more than ordered.
    items = studs + elbows[:8] + tees[:7] + hoses[:6] + checkvalves[:5] + quicks[:5]
    ordered = [pick([40, 24, 60, 36, 80, 20], n) for n in range(len(items))]
    ordered[26] = 80
    po = w.order(lindqvist, list(zip(items, ordered)), ordered=w.day(-62))
    before, bill = [], []
    for n, (i, q) in enumerate(zip(items, ordered)):
        early = q // 2 if n % 4 == 2 else 0  # part of the order that came and was billed in November
        if early:
            before.append((n, early))
            w.receive(po, 10 * (n + 1), early, on=w.day(-35))
        late = 35 if n == 26 else q - early
        w.receive(po, 10 * (n + 1), late, on=w.day(-13))
        bill.append(exempt(i, q - early))
    w.posted(lindqvist, "LH-261117", sum(cents(items[n].price * q) for n, q in before), w.day(-34), [(po, 10 * (n + 1), q) for n, q in before])
    doc = w.invoice(lindqvist, [po], bill, number="LH-261462", issued=w.day(-6), terms="45 days net", vendor_address=LINDQVIST,
                    notes=["Second and final delivery of your order.", INTRA])  # fmt: skip
    w.case("lindqvist_final_delivery_41", doc, "stop",
           why="Line 27 (hose DN 8): 80 m ordered, 40 + 35 = 75 m received, 40 m already billed with LH-261117, 40 m billed now. That makes 80 m invoiced against 75 m received, so 5 m (24.75) have not arrived.",
           rule="Goods receipt", style="grid", hard="order, two deliveries and an earlier invoice must be combined for one of 41 lines")  # fmt: skip

    # Long, 27 lines: metal prices went up on most lines, together far above EUR 500, but every line stays inside both limits.
    rise = [Decimal(x) for x in ("1.012", "1", "1.038", "1.025", "1.044", "1.031", "1.018")]
    lines = [(i, pick([650, 900, 480, 1250, 320, 740, 1050, 410], n)) for n, i in enumerate(alloys)]
    po = w.order(valsassa, lines, ordered=w.day(-57))
    for n, (i, q) in enumerate(lines):
        w.receive(po, 10 * (n + 1), q, on=w.day(-14))
    raised = [(i.price * rise[n % 7]).quantize(CENT) for n, (i, _) in enumerate(lines)]
    doc = w.invoice(valsassa, [po], [exempt(i, q, p, per=100) for (i, q), p in zip(lines, raised)], number="V-2026-1196", issued=w.day(-7), terms="60 days net", vendor_address=VALSASSA,
                    notes=["Prices per 100 kg, adjusted to the metal quotation of the day of dispatch.", INTRA])  # fmt: skip
    w.case("valsassa_bar_stock_27", doc, "pay",
           why="23 of 27 prices are above the order, but by at most 4.42% and at most 357.00 on one line (1,050 kg x 0.34, line 26). Raw material allows 5% and EUR 500 per line; the sum of 2,608.70 over all lines is not limited. Quantities equal the receipts.",
           rule="Price differences", style="continental", hard="many raised prices, and their sum is above EUR 500")  # fmt: skip

    # Long, 30 lines: two digits of one price are swapped; most other prices are below the order, so the total is lower than ordered.
    items = bearings[2:13] + belts[1:9] + pulleys[:5] + bushes[1:7]
    lines = [(i, pick([10, 6, 16, 8, 24, 12, 4], n)) for n, i in enumerate(items)]
    lines[27] = (bushes[4], 6)
    po = w.order(brockhoff, lines, ordered=w.day(-41), received=True)
    asked = [cents(i.price * (Decimal("0.97") if n % 3 else 1)) for n, (i, _) in enumerate(lines)]
    asked[27] = Decimal("12.84")
    doc = w.invoice(brockhoff, [po], [w.line(i, q, p) for (i, q), p in zip(lines, asked)], number="BA-26-3452", issued=w.day(-6), terms="30 days net", vendor_address=BROCKHOFF,
                    notes=["Customer price list 4/2026 with 3 % loyalty reduction on many articles."])  # fmt: skip
    w.case("brockhoff_drive_parts_30", doc, "stop",
           why="Line 28, taper bush 2012-38: 12.84 invoiced, 12.48 ordered, +2.9% and so above the 2% limit, although it is only 2.16 on 6 pieces. No written consent is given, and lower prices on other lines do not make up for it.",
           rule="Price differences", style="band", hard="12.84 instead of 12.48 on one of 30 lines, while the total is below the order")  # fmt: skip

    # Long, 54 lines over three orders: earlier part invoices, short deliveries, a surplus that is not billed and one item split over two lines.
    group_a, group_b, group_c = hydraulics[:20], hydraulics[20:38], hydraulics[38:53]
    po_a = w.order(lindqvist, [(i, pick([24, 60, 40, 16, 100], n)) for n, i in enumerate(group_a)], ordered=w.day(-90))
    po_b = w.order(lindqvist, [(i, 50 if n == 6 else pick([30, 12, 50, 20], n)) for n, i in enumerate(group_b)], ordered=w.day(-70))
    po_c = w.order(lindqvist, [(i, pick([8, 16, 12, 4], n)) for n, i in enumerate(group_c)], ordered=w.day(-54))
    bill, before_a, before_c = [], [], []
    for n, i in enumerate(group_a):  # a quarter of every third line came and was billed in October
        q = pick([24, 60, 40, 16, 100], n)
        early = q // 4 if n % 3 == 0 else 0
        if early:
            w.receive(po_a, 10 * (n + 1), early, on=w.day(-61))
            before_a.append((n, early))
        w.receive(po_a, 10 * (n + 1), q - early, on=w.day(-19))
        bill.append(exempt(i, q - early))
    for n, i in enumerate(group_b):
        q = 50 if n == 6 else pick([30, 12, 50, 20], n)
        if n == 6:  # two deliveries, two invoice lines
            w.receive(po_b, 70, 18, on=w.day(-26))
            w.receive(po_b, 70, q - 18, on=w.day(-13))
            bill += [exempt(i, 18, name=f"{i.name} (1st delivery)"), exempt(i, q - 18, name=f"{i.name} (2nd delivery)")]
        else:
            w.receive(po_b, 10 * (n + 1), q + (5 if n == 11 else 0), on=w.day(-19))  # 5 m too much on line 120, not billed
            bill.append(exempt(i, q))
    for n, i in enumerate(group_c):  # every fourth line is still short: a quarter is missing and not billed
        q = pick([8, 16, 12, 4], n)
        early = q // 2 if n % 5 == 0 else 0
        came = q - q // 4 if n % 4 == 1 else q
        if early:
            w.receive(po_c, 10 * (n + 1), early, on=w.day(-39))
            before_c.append((n, early))
        w.receive(po_c, 10 * (n + 1), came - early, on=w.day(-13))
        bill.append(exempt(i, came - early))
    w.posted(lindqvist, "LH-260871", sum(cents(group_a[n].price * q) for n, q in before_a), w.day(-60), [(po_a, 10 * (n + 1), q) for n, q in before_a])
    w.posted(lindqvist, "LH-261043", sum(cents(group_c[n].price * q) for n, q in before_c), w.day(-39), [(po_c, 10 * (n + 1), q) for n, q in before_c])
    doc = w.invoice(lindqvist, [po_a, po_b, po_c], bill, number="LH-261439", issued=w.day(-7), terms="45 days net", vendor_address=LINDQVIST,
                    intro="Collective invoice for all deliveries from 18 November to 1 December 2026 that have not been invoiced yet.", notes=[INTRA])  # fmt: skip
    w.case("lindqvist_collective_54", doc, "pay",
           why="On every order line the earlier invoices (LH-260871, LH-261043) plus this one equal the goods received and never pass the order: the four short lines are billed short, the 5 m of surplus hose DN 8 are not billed, and tee 22L is 18 + 32 = 50 as ordered. All prices equal the orders.",
           rule="Goods receipt", style="dense", hard="three orders, earlier invoices, short and surplus deliveries, one item on two lines")  # fmt: skip

    # Long, 57 lines: one line total is EUR 9 too high (two digits swapped) and the wrong amount runs through to the total.
    lines = [(i, pick([450, 1250, 300, 800, 600, 150], n)) for n, i in enumerate(fasteners[:57])]
    po = w.order(dornfeld, lines, ordered=w.day(-48))
    for n, (i, q) in enumerate(lines):
        w.receive(po, 10 * (n + 1), q, on=w.day(-12 if n < 30 else -11))
    doc = w.invoice(dornfeld, [po], [w.line(i, q, total="276.42" if n == 19 else None) for n, (i, q) in enumerate(lines)], number="90419013", issued=w.day(-5), terms="30 days net", vendor_address=DORNFELD)
    w.case("dornfeld_annual_restock_57", doc, "stop",
           why="Line 20: 300 x 0.8914 = 267.42, printed is 276.42. The net total 12,793.10 contains the wrong amount, the right one is 12,784.10. A difference of 9.00 is far above the 0.05 allowed.",
           rule="Calculation errors", style="dense", hard="one wrong line total among 57, all sums agree with it")  # fmt: skip

    # Long, 33 lines, plain: order and invoice both in pounds, everything delivered and priced as ordered.
    lines = [(i, pick([100, 250, 60, 400, 150, 80, 200], n)) for n, i in enumerate(nbr[2:14] + fkm[:8] + shaft[1:9] + gaskets[:5])]
    po = w.order(tarnbrook, lines, currency="GBP", ordered=w.day(-49), received=True)
    doc = w.invoice(tarnbrook, [po], [exempt(i, q) for i, q in lines], number="TS/23891", issued=w.day(-6), currency="GBP", terms="30 days net", notes=[EXPORT], vendor_address=TARNBROOK)
    w.case("tarnbrook_seal_stock_33", doc, "pay",
           why="Order and invoice are both in GBP, 9,279.70 in total. All 33 quantities equal order and receipts, all prices equal the order, and an export from the United Kingdom is correctly without VAT.",
           rule="Foreign currency", style="us", hard="routine, only the currency is unusual")  # fmt: skip

    # Long, 46 lines: a taper bush is billed twice, the second time under the vendor's number and wording.
    items = drives[:45]
    lines = [(i, pick([12, 20, 8, 30, 16, 6, 10, 24], n)) for n, i in enumerate(items)]
    po = w.order(brockhoff, lines, ordered=w.day(-55))
    for n, (i, q) in enumerate(lines):
        w.receive(po, 10 * (n + 1), q, on=w.day(-22 if n % 2 else -15))
    bill = [w.line(i, q) for i, q in lines]
    again, times = lines[37]
    bill.insert(11, w.line(again, times, name="Bush 1610 with bore 30 mm", sku=again.vendor_sku))
    doc = w.invoice(brockhoff, [po], bill, number="BA-26-3429", issued=w.day(-7), terms="30 days net", vendor_address=BROCKHOFF)
    w.case("brockhoff_workshop_stock_46", doc, "stop",
           why="Taper bush 1610-30 is billed on line 39 (NW-50402) and again on line 12 as BKT-402, described as Bush 1610 with bore 30 mm: 30 + 30 = 60 pieces against 30 ordered and 30 received. 279.00 net is billed twice.",
           rule="Quantity over the order", style="continental", hard="the same item on two distant lines with different wording and number")  # fmt: skip

    # Long, 35 lines: one O-ring is supplied in another material that is not on the order.
    items = nbr[:10] + fkm[2:12] + shaft[:9] + gaskets[2:8]
    lines = [(i, pick([200, 50, 120, 300, 80, 40], n)) for n, i in enumerate(items)]
    po = w.order(tarnbrook, lines, ordered=w.day(-43), received=True)
    other = w.item("NW-52190", "TSN-1183", "O-ring 118 x 3.5 NBR 70 (in place of FKM)", "ea", "1.55")
    bill = [exempt(other, q, sku=other.vendor_sku) if i is fkm[11] else exempt(i, q) for i, q in lines]
    doc = w.invoice(tarnbrook, [po], bill, number="TS/23902", issued=w.day(-5), terms="30 days net", notes=[EXPORT], vendor_address=TARNBROOK)
    w.case("tarnbrook_seal_kit_35", doc, "stop",
           why="Line 20 is an NBR ring (TSN-1183, 120 x 1.55), but the order has the FKM ring 118 x 3.5 (NW-52211, 6.15). The substitute is another item that is not on the order; it is not paid until Procurement has confirmed it, even at a lower price.",
           rule="Items not ordered", style="grid", hard="cheaper substitute with nearly the same name on one of 35 lines")  # fmt: skip

    # Long, 60 lines over three orders: everything was delivered, but one of the three orders is closed.
    counts = [pick([5, 20, 10, 40, 15, 8, 25], n) for n in range(60)]
    parts = [list(zip(electrics[a:b], counts[a:b])) for a, b in ((0, 24), (24, 43), (43, 60))]
    days = (-71, -57, -43)
    orders = [w.order(haslinger, part, status="closed" if n == 1 else "open", ordered=w.day(days[n])) for n, part in enumerate(parts)]
    for n, part in enumerate(parts):
        for k, (_, q) in enumerate(part):
            w.receive(orders[n], 10 * (k + 1), q, on=w.day((-29, -20, -12)[n]))
    doc = w.invoice(haslinger, orders, [exempt(i, q) for part in parts for i, q in part], number="26HA-5160", issued=w.day(-5), terms="30 days net", vendor_address=HASLINGER,
                    intro="Monthly invoice for the control cabinet project, three orders.", notes=[INTRA])  # fmt: skip
    w.case("haslinger_cabinet_project_60", doc, "stop",
           why="Order 4600000037 (lines 25 to 43, 11,396.10) is closed. Invoices against a closed order are held until Procurement decides, even though all goods of the three orders were received.",
           rule="Closed or cancelled orders", style="letter", hard="one closed order among three, all goods received")  # fmt: skip
