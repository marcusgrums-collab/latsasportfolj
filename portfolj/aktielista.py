"""Vilka aktier programmet får välja mellan.

Sverige: de flesta stora bolag på Stockholmsbörsen Large Cap (ett aktieslag per bolag).
USA: ungefär de 100 största bolagen i S&P 500.

Om Yahoo Finance inte känner igen en kortkod hoppar programmet bara över den aktien.
"""

SVERIGE = "SE"
USA = "US"

# (kortkod hos Yahoo, namn, bransch)
_SVERIGE = [
    ("ABB.ST", "ABB", "Industri"),
    ("ALFA.ST", "Alfa Laval", "Industri"),
    ("ASSA-B.ST", "Assa Abloy B", "Industri"),
    ("ATCO-A.ST", "Atlas Copco A", "Industri"),
    ("AZN.ST", "AstraZeneca", "Hälsovård"),
    ("BOL.ST", "Boliden", "Råvaror"),
    ("EPI-A.ST", "Epiroc A", "Industri"),
    ("EQT.ST", "EQT", "Finans"),
    ("ERIC-B.ST", "Ericsson B", "Teknik"),
    ("ESSITY-B.ST", "Essity B", "Dagligvaror"),
    ("EVO.ST", "Evolution", "Sällanköp"),
    ("GETI-B.ST", "Getinge B", "Hälsovård"),
    ("HEXA-B.ST", "Hexagon B", "Teknik"),
    ("HM-B.ST", "H&M B", "Sällanköp"),
    ("INVE-B.ST", "Investor B", "Finans"),
    ("NDA-SE.ST", "Nordea", "Finans"),
    ("NIBE-B.ST", "Nibe B", "Industri"),
    ("SAAB-B.ST", "Saab B", "Industri"),
    ("SAND.ST", "Sandvik", "Industri"),
    ("SCA-B.ST", "SCA B", "Råvaror"),
    ("SEB-A.ST", "SEB A", "Finans"),
    ("SHB-A.ST", "Handelsbanken A", "Finans"),
    ("SINCH.ST", "Sinch", "Teknik"),
    ("SKF-B.ST", "SKF B", "Industri"),
    ("SWED-A.ST", "Swedbank A", "Finans"),
    ("TEL2-B.ST", "Tele2 B", "Telekom & media"),
    ("TELIA.ST", "Telia", "Telekom & media"),
    ("VOLV-B.ST", "Volvo B", "Industri"),
    ("SKA-B.ST", "Skanska B", "Industri"),
    ("ELUX-B.ST", "Electrolux B", "Sällanköp"),
    ("INDU-C.ST", "Industrivärden C", "Finans"),
    ("LUND-B.ST", "Lundbergföretagen B", "Finans"),
    ("KINV-B.ST", "Kinnevik B", "Finans"),
    ("LATO-B.ST", "Latour B", "Finans"),
    ("LIFCO-B.ST", "Lifco B", "Industri"),
    ("ADDT-B.ST", "Addtech B", "Industri"),
    ("INDT.ST", "Indutrade", "Industri"),
    ("BEIJ-B.ST", "Beijer Ref B", "Industri"),
    ("LAGR-B.ST", "Lagercrantz B", "Teknik"),
    ("AAK.ST", "AAK", "Dagligvaror"),
    ("AXFO.ST", "Axfood", "Dagligvaror"),
    ("HOLM-B.ST", "Holmen B", "Råvaror"),
    ("SSAB-B.ST", "SSAB B", "Råvaror"),
    ("SECU-B.ST", "Securitas B", "Industri"),
    ("SOBI.ST", "Sobi", "Hälsovård"),
    ("TREL-B.ST", "Trelleborg B", "Industri"),
    ("HUSQ-B.ST", "Husqvarna B", "Sällanköp"),
    ("SWEC-B.ST", "Sweco B", "Industri"),
    ("PEAB-B.ST", "Peab B", "Industri"),
    ("CAST.ST", "Castellum", "Fastigheter"),
    ("BALD-B.ST", "Balder B", "Fastigheter"),
    ("FABG.ST", "Fabege", "Fastigheter"),
    ("WALL-B.ST", "Wallenstam B", "Fastigheter"),
    ("SAGA-B.ST", "Sagax B", "Fastigheter"),
    ("ATRLJ-B.ST", "Atrium Ljungberg B", "Fastigheter"),
    ("AZA.ST", "Avanza", "Finans"),
    ("SAVE.ST", "Nordnet", "Finans"),
    ("THULE.ST", "Thule", "Sällanköp"),
    ("DOM.ST", "Dometic", "Sällanköp"),
    ("HPOL-B.ST", "Hexpol B", "Råvaror"),
    ("VOLCAR-B.ST", "Volvo Cars B", "Sällanköp"),
    ("SECT-B.ST", "Sectra B", "Hälsovård"),
    ("CAMX.ST", "Camurus", "Hälsovård"),
    ("MYCR.ST", "Mycronic", "Teknik"),
    ("BILL.ST", "Billerud", "Råvaror"),
    ("STE-R.ST", "Stora Enso R", "Råvaror"),
    ("ALIV-SDB.ST", "Autoliv SDB", "Sällanköp"),
    ("TRUE-B.ST", "Truecaller B", "Teknik"),
]

_USA = [
    ("AAPL", "Apple", "Teknik"), ("MSFT", "Microsoft", "Teknik"), ("NVDA", "Nvidia", "Teknik"),
    ("AVGO", "Broadcom", "Teknik"), ("ORCL", "Oracle", "Teknik"), ("CRM", "Salesforce", "Teknik"),
    ("ADBE", "Adobe", "Teknik"), ("AMD", "AMD", "Teknik"), ("CSCO", "Cisco", "Teknik"),
    ("ACN", "Accenture", "Teknik"), ("TXN", "Texas Instruments", "Teknik"), ("INTU", "Intuit", "Teknik"),
    ("IBM", "IBM", "Teknik"), ("QCOM", "Qualcomm", "Teknik"), ("NOW", "ServiceNow", "Teknik"),
    ("AMAT", "Applied Materials", "Teknik"), ("LRCX", "Lam Research", "Teknik"), ("KLAC", "KLA", "Teknik"),
    ("MU", "Micron", "Teknik"), ("PANW", "Palo Alto Networks", "Teknik"), ("ANET", "Arista Networks", "Teknik"),
    ("APH", "Amphenol", "Teknik"),
    ("GOOGL", "Alphabet A", "Telekom & media"), ("META", "Meta", "Telekom & media"),
    ("NFLX", "Netflix", "Telekom & media"), ("DIS", "Disney", "Telekom & media"),
    ("CMCSA", "Comcast", "Telekom & media"), ("VZ", "Verizon", "Telekom & media"), ("T", "AT&T", "Telekom & media"),
    ("AMZN", "Amazon", "Sällanköp"), ("TSLA", "Tesla", "Sällanköp"), ("HD", "Home Depot", "Sällanköp"),
    ("MCD", "McDonald's", "Sällanköp"), ("LOW", "Lowe's", "Sällanköp"), ("BKNG", "Booking", "Sällanköp"),
    ("TJX", "TJX", "Sällanköp"), ("SBUX", "Starbucks", "Sällanköp"), ("NKE", "Nike", "Sällanköp"),
    ("GM", "General Motors", "Sällanköp"), ("F", "Ford", "Sällanköp"),
    ("WMT", "Walmart", "Dagligvaror"), ("COST", "Costco", "Dagligvaror"), ("PG", "Procter & Gamble", "Dagligvaror"),
    ("KO", "Coca-Cola", "Dagligvaror"), ("PEP", "PepsiCo", "Dagligvaror"), ("PM", "Philip Morris", "Dagligvaror"),
    ("MO", "Altria", "Dagligvaror"), ("CL", "Colgate-Palmolive", "Dagligvaror"), ("TGT", "Target", "Dagligvaror"),
    ("BRK-B", "Berkshire Hathaway B", "Finans"), ("JPM", "JPMorgan", "Finans"), ("V", "Visa", "Finans"),
    ("MA", "Mastercard", "Finans"), ("BAC", "Bank of America", "Finans"), ("WFC", "Wells Fargo", "Finans"),
    ("GS", "Goldman Sachs", "Finans"), ("MS", "Morgan Stanley", "Finans"), ("AXP", "American Express", "Finans"),
    ("SPGI", "S&P Global", "Finans"), ("BLK", "BlackRock", "Finans"), ("SCHW", "Charles Schwab", "Finans"),
    ("CB", "Chubb", "Finans"), ("MMC", "Marsh McLennan", "Finans"), ("C", "Citigroup", "Finans"),
    ("CME", "CME Group", "Finans"), ("ICE", "Intercontinental Exchange", "Finans"), ("MCO", "Moody's", "Finans"),
    ("LLY", "Eli Lilly", "Hälsovård"), ("UNH", "UnitedHealth", "Hälsovård"), ("JNJ", "Johnson & Johnson", "Hälsovård"),
    ("MRK", "Merck", "Hälsovård"), ("ABBV", "AbbVie", "Hälsovård"), ("TMO", "Thermo Fisher", "Hälsovård"),
    ("ABT", "Abbott", "Hälsovård"), ("DHR", "Danaher", "Hälsovård"), ("AMGN", "Amgen", "Hälsovård"),
    ("ISRG", "Intuitive Surgical", "Hälsovård"), ("PFE", "Pfizer", "Hälsovård"), ("ELV", "Elevance Health", "Hälsovård"),
    ("SYK", "Stryker", "Hälsovård"), ("VRTX", "Vertex", "Hälsovård"), ("MDT", "Medtronic", "Hälsovård"),
    ("REGN", "Regeneron", "Hälsovård"), ("BMY", "Bristol-Myers Squibb", "Hälsovård"), ("GILD", "Gilead", "Hälsovård"),
    ("ZTS", "Zoetis", "Hälsovård"), ("CI", "Cigna", "Hälsovård"),
    ("CAT", "Caterpillar", "Industri"), ("GE", "GE Aerospace", "Industri"), ("UNP", "Union Pacific", "Industri"),
    ("HON", "Honeywell", "Industri"), ("RTX", "RTX", "Industri"), ("LMT", "Lockheed Martin", "Industri"),
    ("DE", "Deere", "Industri"), ("ADP", "ADP", "Industri"), ("BA", "Boeing", "Industri"),
    ("UBER", "Uber", "Industri"), ("FDX", "FedEx", "Industri"), ("UPS", "UPS", "Industri"), ("MMM", "3M", "Industri"),
    ("XOM", "Exxon Mobil", "Energi"), ("CVX", "Chevron", "Energi"), ("COP", "ConocoPhillips", "Energi"),
    ("EOG", "EOG Resources", "Energi"), ("SLB", "SLB", "Energi"),
    ("LIN", "Linde", "Råvaror"), ("SHW", "Sherwin-Williams", "Råvaror"),
    ("NEE", "NextEra Energy", "Kraftförsörjning"), ("SO", "Southern Company", "Kraftförsörjning"),
    ("DUK", "Duke Energy", "Kraftförsörjning"),
    ("PLD", "Prologis", "Fastigheter"), ("EQIX", "Equinix", "Fastigheter"),
]


def alla_aktier():
    """Returnerar {kortkod: {"namn", "bransch", "marknad"}}."""
    ut = {}
    for kod, namn, bransch in _SVERIGE:
        ut[kod] = {"namn": namn, "bransch": bransch, "marknad": SVERIGE}
    for kod, namn, bransch in _USA:
        ut[kod] = {"namn": namn, "bransch": bransch, "marknad": USA}
    return ut


# Index som används för marknadens trend (prisindex)
TRENDINDEX = {SVERIGE: "^OMX", USA: "^GSPC"}

# Jämförelseindex. Programmet tar den första som går att hämta.
# Helst versioner där utdelningarna räknas med (rättvisast jämförelse).
JAMFORELSE_KANDIDATER = {
    SVERIGE: [("XACT-OMXS30.ST", True, "OMXS30 (via XACT OMXS30, inkl. utdelningar)"),
              ("^OMX", False, "OMXS30 (prisindex, utan utdelningar)")],
    USA: [("^SP500TR", False, "S&P 500 (inkl. utdelningar)"),
          ("^GSPC", False, "S&P 500 (prisindex, utan utdelningar)")],
}
# Andra fältet: True = använd "justerad" kurs (som räknar in utdelningar).

VALUTA = ["SEK=X", "USDSEK=X"]  # Antal kronor per dollar
