"""Portföljens bokföring: kassa, innehav, affärer och utdelningar.

Grundregler som kontrolleras vid varje affär:
- bara hela aktier
- kassan får aldrig bli negativ
- man kan inte sälja fler aktier än man äger
"""
from . import kostnader
from .aktielista import USA


class Bokforingsfel(Exception):
    pass


class Portfolj:
    def __init__(self, startkapital):
        self.startkapital = float(startkapital)
        self.kassa = float(startkapital)
        self.innehav = {}      # kortkod -> dict
        self.affarer = []      # lista med dict
        self.utdelningar = []  # lista med dict
        self.justeringar = []  # aktiesplittar m.m.

    # ---------- affärer ----------
    def kop(self, datum, kod, info, antal, pris_lokal, fx, cfg, motivering, korning=""):
        if not isinstance(antal, int) or antal <= 0:
            raise Bokforingsfel(f"Antal måste vara ett positivt heltal (fick {antal}).")
        k = kostnader.kop(antal, pris_lokal, info["marknad"], fx, cfg)
        if k["totalt_sek"] > self.kassa + 1e-9:
            raise Bokforingsfel(f"För lite kassa för att köpa {antal} {info['namn']}.")
        self.kassa = round(self.kassa - k["totalt_sek"], 2)
        h = self.innehav.get(kod)
        if h is None:
            h = {"antal": 0, "anskaffning_sek": 0.0, "marknad": info["marknad"], "namn": info["namn"],
                 "bransch": info["bransch"], "kopdatum": datum, "hogsta_kurs": k["kurs_lokal"],
                 "korning": korning}
            self.innehav[kod] = h
        h["antal"] += antal
        h["anskaffning_sek"] = round(h["anskaffning_sek"] + k["totalt_sek"], 2)
        h["korning"] = korning
        a = {"datum": datum, "typ": "Köp", "kod": kod, "namn": info["namn"], "marknad": info["marknad"],
             "antal": antal, "kurs_lokal": round(k["kurs_lokal"], 4), "valutakurs": round(fx, 4) if info["marknad"] == USA else 1.0,
             "belopp_sek": k["belopp_sek"], "courtage_sek": k["courtage_sek"], "valuta_sek": k["valuta_sek"],
             "spread_sek": k["spread_sek"], "kassaflode_sek": -k["totalt_sek"], "resultat_sek": None,
             "motivering": motivering}
        self.affarer.append(a)
        return a

    def salj(self, datum, kod, antal, pris_lokal, fx, cfg, motivering):
        h = self.innehav.get(kod)
        if h is None or not isinstance(antal, int) or antal <= 0 or antal > h["antal"]:
            raise Bokforingsfel(f"Kan inte sälja {antal} {kod}: äger {0 if h is None else h['antal']}.")
        k = kostnader.salj(antal, pris_lokal, h["marknad"], fx, cfg)
        andel = antal / h["antal"]
        anskaffning = round(h["anskaffning_sek"] * andel, 2) if antal < h["antal"] else h["anskaffning_sek"]
        self.kassa = round(self.kassa + k["totalt_sek"], 2)
        h["antal"] -= antal
        h["anskaffning_sek"] = round(h["anskaffning_sek"] - anskaffning, 2)
        if h["antal"] == 0:
            del self.innehav[kod]
        a = {"datum": datum, "typ": "Sälj", "kod": kod, "namn": h["namn"], "marknad": h["marknad"],
             "antal": antal, "kurs_lokal": round(k["kurs_lokal"], 4), "valutakurs": round(fx, 4) if h["marknad"] == USA else 1.0,
             "belopp_sek": k["belopp_sek"], "courtage_sek": k["courtage_sek"], "valuta_sek": k["valuta_sek"],
             "spread_sek": k["spread_sek"], "kassaflode_sek": k["totalt_sek"],
             "resultat_sek": round(k["totalt_sek"] - anskaffning, 2), "motivering": motivering}
        self.affarer.append(a)
        return a

    def utdelning(self, datum, kod, per_aktie_lokal, fx, cfg):
        h = self.innehav[kod]
        brutto_lokal = h["antal"] * per_aktie_lokal
        if h["marknad"] == USA:
            skatt_lokal = brutto_lokal * cfg.kallskatt_usa_procent / 100
            netto_sek = round((brutto_lokal - skatt_lokal) * fx, 2)
            valuta = round(netto_sek * cfg.valutaavgift_procent / 100, 2)
            skatt_sek = round(skatt_lokal * fx, 2)
        else:
            netto_sek, valuta, skatt_sek = round(brutto_lokal, 2), 0.0, 0.0
        belopp = round(netto_sek - valuta, 2)
        if belopp <= 0:
            return None
        self.kassa = round(self.kassa + belopp, 2)
        u = {"datum": datum, "kod": kod, "namn": h["namn"], "antal": h["antal"], "per_aktie_lokal": per_aktie_lokal,
             "kallskatt_sek": skatt_sek, "valuta_sek": valuta, "kassaflode_sek": belopp}
        self.utdelningar.append(u)
        return u

    def split(self, datum, kod, kvot, kurs_lokal, fx):
        """Aktiesplit: fler (eller färre) aktier, lika mycket värt.
        Blir det en bråkdel av en aktie över betalas den ut i kontanter (som hos en mäklare)."""
        h = self.innehav[kod]
        fore = h["antal"]
        exakt = fore * kvot
        h["antal"] = int(exakt + 1e-9)
        rest = exakt - h["antal"]
        if rest > 1e-6:
            belopp = round(rest * kurs_lokal * (fx if h["marknad"] == USA else 1.0), 2)
            if belopp > 0:
                self.kassa = round(self.kassa + belopp, 2)
                self.utdelningar.append({"datum": datum, "kod": kod, "namn": h["namn"], "antal": 0,
                                         "per_aktie_lokal": 0, "kallskatt_sek": 0, "valuta_sek": 0,
                                         "kassaflode_sek": belopp, "typ": "Rest vid split"})
        h["hogsta_kurs"] = h["hogsta_kurs"] / kvot
        self.justeringar.append({"datum": datum, "kod": kod, "namn": h["namn"], "kvot": kvot,
                                 "antal_fore": fore, "antal_efter": h["antal"]})
        if h["antal"] == 0:
            del self.innehav[kod]

    # ---------- värdering ----------
    def innehav_varde(self, kod, kurs_lokal, fx):
        h = self.innehav[kod]
        return h["antal"] * kurs_lokal * (fx if h["marknad"] == USA else 1.0)

    def varde(self, kurser, fx):
        """kurser: kortkod -> senaste stängningskurs (lokal valuta)."""
        return self.kassa + sum(self.innehav_varde(k, kurser[k], fx) for k in self.innehav)

    # ---------- spara / ladda ----------
    def till_dict(self):
        return {"startkapital": self.startkapital, "kassa": self.kassa, "innehav": self.innehav,
                "affarer": self.affarer, "utdelningar": self.utdelningar, "justeringar": self.justeringar}

    @classmethod
    def fran_dict(cls, d):
        p = cls(d["startkapital"])
        p.kassa = d["kassa"]
        p.innehav = d["innehav"]
        p.affarer = d["affarer"]
        p.utdelningar = d["utdelningar"]
        p.justeringar = d.get("justeringar", [])
        return p

    def kontrollera_kassa(self):
        """Räknar om kassan från början utifrån alla affärer och utdelningar."""
        berakn = self.startkapital + sum(a["kassaflode_sek"] for a in self.affarer) + \
            sum(u["kassaflode_sek"] for u in self.utdelningar)
        return round(berakn, 2), round(self.kassa, 2)
