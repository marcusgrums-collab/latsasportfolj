"""Motorn: kör portföljen dag för dag. Samma motor används för både
den dagliga körningen och det historiska testet.

Ordningen varje börsdag t (som i verkligheten):
  1. Utdelningar för aktier man ägde vid gårdagens stängning.
  2. Order som beslutades igår görs till dagens ÖPPNINGSKURS (sälj först, sedan köp).
  3. Portföljen värderas till dagens stängningskurs.
  4. Nya beslut fattas med kurser till och med idag -> görs först nästa börsdag.
På så vis kan programmet aldrig handla på ett pris det inte kunnat känna till.
"""
import pandas as pd

from . import kostnader
from .aktielista import USA, SVERIGE, JAMFORELSE_KANDIDATER
from .bokforing import Portfolj
from .strategi import Signaler, ombalansera, dagliga_kontroller


def nytt_tillstand(cfg):
    return {"version": 1, "portfolj": Portfolj(cfg.startkapital).till_dict(), "vantande_order": [],
            "senast_datum": None, "start_datum": None, "jamforelse": None, "karens": {},
            "senaste_ombalansering": None, "dagsvarden": [], "beslut": [], "korningar": []}


class Motor:
    def __init__(self, cfg, data, tillstand=None, lage="live", korning="historiskt"):
        self.cfg = cfg
        self.data = data
        self.st = tillstand or nytt_tillstand(cfg)
        self.p = Portfolj.fran_dict(self.st["portfolj"])
        self.lage = lage
        self.korning = korning
        self.sig = Signaler(data, cfg)
        kal = self.sig.kalender
        self.fx_c = data.fx_close.reindex(kal.union(data.fx_close.index)).ffill().reindex(kal)
        self.fx_o = data.fx_open.reindex(kal.union(data.fx_open.index)).ffill().reindex(kal).fillna(self.fx_c)
        self.open = data.open.reindex(kal)
        self.close_raw = data.close.reindex(kal)
        self.utd = data.utdelning.reindex(kal).fillna(0.0)
        self.spl = data.split.reindex(kal).fillna(0.0)

    # ---------------------------------------------------------------
    def logga(self, t, text, typ="info"):
        self.st["beslut"].append({"datum": str(t.date()), "typ": typ, "text": text})

    def _kurser(self, t):
        rad = self.sig.close_alla.loc[t]
        ut = {}
        for k, h in self.p.innehav.items():
            v = rad.get(k)
            if v is None or pd.isna(v):   # saknas i dagens data: använd senast kända kurs
                v = h.get("senaste_kurs", h["hogsta_kurs"])
            ut[k] = float(v)
        return ut

    def _fx(self, t, oppning=False):
        v = (self.fx_o if oppning else self.fx_c).get(t)
        if v is None or pd.isna(v):
            v = self.fx_c.loc[:t].dropna().iloc[-1]
        return float(v)

    def _vardering(self, t):
        fx = self._fx(t)
        kurser = self._kurser(t)
        per = {k: self.p.innehav_varde(k, kurser[k], fx) for k in self.p.innehav}
        return self.p.kassa + sum(per.values()), per, fx

    # ---------------------------------------------------------------
    def kor(self, dagar):
        for t in dagar:
            self._dag(pd.Timestamp(t))
        self.st["portfolj"] = self.p.till_dict()
        return self.st

    def _dag(self, t):
        cfg, p, ds = self.cfg, self.p, str(t.date())
        if self.st["start_datum"] is None:
            self.st["start_datum"] = ds
            self.logga(t, f"Portföljen startar med {p.startkapital:,.0f} kr i fiktiva pengar.".replace(",", " "), "start")

        # 1. Utdelningar och (vid daglig körning) aktiesplittar
        for kod in list(p.innehav):
            h = p.innehav[kod]
            if kod in self.spl.columns and self.lage == "live" and h.get("korning") != self.korning:
                kvot = float(self.spl.at[t, kod])
                if kvot > 0 and abs(kvot - 1) > 1e-9:
                    c = self.sig.close_alla.at[t, kod]
                    p.split(ds, kod, kvot, float(c), self._fx(t))
                    self.logga(t, f"{h['namn']}: aktiesplit {kvot:g}:1. Antalet aktier justerades, värdet är detsamma.", "split")
            if kod in p.innehav and kod in self.utd.columns:
                d = float(self.utd.at[t, kod])
                if d > 0:
                    u = p.utdelning(ds, kod, d, self._fx(t), cfg)
                    if u:
                        self.logga(t, f"Fick utdelning från {u['namn']}: {u['kassaflode_sek']:.2f} kr "
                                      f"efter eventuell skatt och växling.".replace(".", ","), "utdelning")

        # 2. Utför väntande order till öppningskurs
        self._utfor_order(t)

        # 3. Värdering och toppkurs
        varde, per, fx = self._vardering(t)
        kurser = self._kurser(t)
        for kod, h in p.innehav.items():
            h["senaste_kurs"] = kurser[kod]
            h["hogsta_kurs"] = max(h["hogsta_kurs"], kurser[kod])
        self._spara_dagsvarde(t, varde, fx)

        # 4. Nya beslut (görs nästa börsdag)
        vantar = {o["kod"] for o in self.st["vantande_order"] if o["typ"] == "salj"}
        salj, logg = dagliga_kontroller(t, cfg, self.sig, p.innehav, varde, per, fx)
        for o in salj:
            if o["kod"] not in vantar:
                self._lagg_order(t, o)
                vantar.add(o["kod"])
                if o.get("stop"):
                    self.st["karens"][o["kod"]] = str((t + pd.Timedelta(days=cfg.karens_dagar)).date())
        manad = ds[:7]
        if self.st["senaste_ombalansering"] != manad:
            self.st["senaste_ombalansering"] = manad
            self.st["vantande_order"] = [o for o in self.st["vantande_order"] if o["typ"] == "salj"]
            innehav_kvar = {k: h for k, h in p.innehav.items() if k not in vantar}
            s2, k2, logg2 = ombalansera(t, cfg, self.sig, self.data.info, innehav_kvar, varde,
                                        self.st["karens"], per, fx)
            self.logga(t, "Månadens genomgång av portföljen:", "manad")
            for rad in logg2:
                self.logga(t, rad, "manad")
            for o in s2 + k2:
                self._lagg_order(t, o)
            if not s2 and not k2:
                self.logga(t, "Inga ändringar behövs denna månad.", "manad")
        self.st["karens"] = {k: v for k, v in self.st["karens"].items() if v > ds}
        self.st["senast_datum"] = ds

    def _lagg_order(self, t, o):
        o = dict(o)
        o["beslutsdatum"] = str(t.date())
        o["vantat"] = 0
        self.st["vantande_order"].append(o)

    def _utfor_order(self, t):
        p, cfg, ds = self.p, self.cfg, str(t.date())
        kvar = []
        order = sorted(self.st["vantande_order"], key=lambda o: (o["typ"] != "salj", o.get("plats", 0)))
        # Värde vid gårdagens stängning används för kassagränsen
        dv = self.st["dagsvarden"]
        varde_igar = dv[-1]["varde"] if dv else p.kassa
        for o in order:
            kod = o["kod"]
            info = self.data.info.get(kod) or p.innehav.get(kod)
            pris = self.open.at[t, kod] if kod in self.open.columns else float("nan")
            if pd.isna(pris) and kod in self.close_raw.columns:
                pris = self.close_raw.at[t, kod]
            if o["typ"] == "salj":
                if kod not in p.innehav:
                    continue
                if pd.isna(pris):
                    o["vantat"] += 1
                    if o["vantat"] > 10:   # ingen handel på länge: sälj till senast kända kurs
                        pris = self.sig.close_alla.loc[:t, kod].dropna().iloc[-1]
                    else:
                        kvar.append(o)
                        continue
                h = p.innehav[kod]
                antal = h["antal"] if o["antal"] is None else min(int(o["antal"]), h["antal"])
                fx = self._fx(t, oppning=True)
                a = p.salj(ds, kod, antal, float(pris), fx, cfg, o["motivering"])
                a["beslutsdatum"] = o["beslutsdatum"]
            else:
                if kod in p.innehav:
                    continue
                if pd.isna(pris):
                    o["vantat"] += 1
                    if o["vantat"] < cfg.order_giltig_dagar:
                        kvar.append(o)
                    else:
                        self.logga(t, f"Köpet av {info['namn']} ströks: ingen handel i aktien på flera dagar.", "info")
                    continue
                fx = self._fx(t, oppning=True)
                reserv = cfg.minsta_kassa_procent / 100 * varde_igar
                budget = min(o["mal_sek"], p.kassa - reserv)
                antal = kostnader.max_antal(budget, float(pris), info["marknad"], fx, cfg)
                if antal < 1:
                    self.logga(t, f"Köpet av {info['namn']} gjordes inte: pengarna räckte inte utan att gå under "
                                  f"minsta kassa ({cfg.minsta_kassa_procent:g} %).", "info")
                    continue
                a = p.kop(ds, kod, info, antal, float(pris), fx, cfg, o["motivering"], self.korning)
                a["beslutsdatum"] = o["beslutsdatum"]
        self.st["vantande_order"] = kvar

    def _jamforelse_kallor(self):
        if self.st.get("jamforelse") is None:
            val = {}
            for m, lista in JAMFORELSE_KANDIDATER.items():
                for kod, _, namn in lista:
                    if kod in self.data.jamforelse:
                        val[m] = {"kod": kod, "namn": namn, "bas": None}
                        break
            self.st["jamforelse"] = val
        return self.st["jamforelse"]

    def _spara_dagsvarde(self, t, varde, fx):
        j = self._jamforelse_kallor()
        start = self.p.startkapital
        varden = {}
        for m, d in j.items():
            s = self.data.jamforelse.get(d["kod"])
            if s is None:
                continue
            s = s.loc[:t].dropna()
            if s.empty:
                continue
            niva = float(s.iloc[-1]) * (fx if m == USA else 1.0)
            if d["bas"] is None:
                d["bas"] = niva
            varden[m] = round(start * niva / d["bas"], 2)
        w = self.cfg.jämförelse_andel_sverige
        blandad = None
        if SVERIGE in varden and USA in varden:
            blandad = round(w * varden[SVERIGE] + (1 - w) * varden[USA], 2)
        rad = {"datum": str(t.date()), "varde": round(varde, 2), "kassa": round(self.p.kassa, 2),
               "antal_innehav": len(self.p.innehav), "valutakurs": round(fx, 4),
               "index_blandat": blandad, "index_sverige": varden.get(SVERIGE), "index_usa": varden.get(USA)}
        dv = self.st["dagsvarden"]
        if dv and dv[-1]["datum"] == rad["datum"]:
            dv[-1] = rad
        else:
            dv.append(rad)
