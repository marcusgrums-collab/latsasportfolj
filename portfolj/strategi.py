"""Strategin: trendföljande momentum med riskregler.

Enkelt förklarat:
1. En gång i månaden rangordnas alla aktier efter hur mycket de har stigit
   de senaste 12 månaderna (den allra senaste månaden räknas inte).
2. Bara aktier som går uppåt (över sitt 200-dagarssnitt, och plus på ett år) får köpas.
3. Om en hel marknad (Sverige eller USA) är i nedtrend köps inget nytt där.
4. Portföljen äger ca 15 av de starkaste, med tak per aktie, bransch och land.
5. Varje dag kontrolleras stop-loss och att ingen aktie har blivit för stor.

Alla signaler för dag t räknas BARA ut från kurser till och med dag t.
"""
import math

import pandas as pd

from .aktielista import SVERIGE, USA

LAND = {SVERIGE: "Sverige", USA: "USA"}


def procent(x, decimaler=0):
    if round(x * 100, decimaler) == 0 and x != 0:
        decimaler = 1   # visa t.ex. "−0,3 %" i stället för "−0 %"
    s = f"{x * 100:+.{decimaler}f}".replace(".", ",").replace("-", "−")
    return s + " %"


class Signaler:
    """Förberäknar signalerna. Varje värde på dag t bygger enbart på data fram till dag t."""

    def __init__(self, data, cfg):
        kal = data.kalender
        self.kalender = kal
        mom, sma = {}, {}
        for kod in data.close.columns:
            a = data.adj[kod].dropna()
            c = data.close[kod].dropna()
            mom[kod] = a.shift(cfg.hoppa_over_dagar) / a.shift(cfg.momentum_dagar) - 1
            sma[kod] = c.rolling(cfg.trend_dagar).mean()
        self.mom = pd.DataFrame(mom).reindex(kal).ffill(limit=5)
        self.sma = pd.DataFrame(sma).reindex(kal).ffill(limit=5)
        self.close = data.close.reindex(kal).ffill(limit=10)   # NaN = aktien har inte handlats på länge
        self.close_alla = data.close.reindex(kal).ffill()        # för värdering
        self.idx = {}
        for m, s in data.trendindex.items():
            s = s.dropna()
            self.idx[m] = (s.reindex(kal).ffill(), s.rolling(cfg.trend_dagar).mean().reindex(kal).ffill())

    def marknad_upptrend(self, m, t):
        if m not in self.idx:
            return True, None
        c, s = self.idx[m][0].get(t), self.idx[m][1].get(t)
        if c is None or s is None or pd.isna(c) or pd.isna(s):
            return True, None
        return bool(c > s), c / s - 1


def ombalansera(t, cfg, sig, info, innehav, varde, karens, vardering_sek, fx=1.0):
    """Månadsbeslut. Returnerar (säljorder, köporder, logg).

    innehav: kortkod -> innehavsdict, varde: portföljvärde i kr,
    vardering_sek: kortkod -> innehavets värde i kr idag.
    """
    logg, salj, kop = [], [], []
    N = cfg.antal_aktier
    upptrend = {}
    for m in (SVERIGE, USA):
        upp, avst = sig.marknad_upptrend(m, t)
        upptrend[m] = upp
        if avst is not None:
            if upp:
                logg.append(f"{LAND[m]}: börsen ligger {procent(avst)} jämfört med sitt 200-dagarssnitt (upptrend).")
            else:
                logg.append(f"{LAND[m]}: börsen ligger under sitt 200-dagarssnitt ({procent(avst)}). "
                            f"Försiktighetsregel: inga nya köp i {LAND[m]} just nu.")

    mom = sig.mom.loc[t]
    sma = sig.sma.loc[t]
    close = sig.close.loc[t]
    # Aktier som klarar grundkraven (oavsett marknadens trend)
    ok = [k for k in info if pd.notna(mom.get(k)) and pd.notna(sma.get(k)) and pd.notna(close.get(k))
          and mom[k] > 0 and close[k] > sma[k]]
    rang = sorted(ok, key=lambda k: -mom[k])
    plats = {k: i + 1 for i, k in enumerate(rang)}
    logg.append(f"{len(rang)} av {len(info)} aktier klarar kraven (stigit senaste året och över 200-dagarssnittet).")

    # 1. Gå igenom nuvarande innehav
    behall = []
    gräns = cfg.behall_om_rank_inom * N
    for kod, h in innehav.items():
        namn = h["namn"]
        if pd.isna(close.get(kod)):
            salj.append(_salj(kod, None, "Kursdata saknas sedan länge (aktien kan ha avnoterats). Säljer."))
        elif pd.isna(sma.get(kod)) or pd.isna(mom.get(kod)):
            behall.append(kod)
        elif close[kod] <= sma[kod]:
            salj.append(_salj(kod, None, f"Kursen har fallit under sitt 200-dagarssnitt "
                                         f"({procent(close[kod] / sma[kod] - 1)}). Uppgången ser ut att vara bruten."))
        elif mom[kod] <= 0:
            salj.append(_salj(kod, None, f"Aktien har gått ner det senaste året ({procent(mom[kod])}). "
                                         f"Strategin äger bara aktier som stigit."))
        elif plats.get(kod, 10**6) > gräns:
            salj.append(_salj(kod, None, f"Har tappat i styrka: ligger nu på plats {plats[kod]} av {len(rang)}. "
                                         f"Strategin behåller bara aktier bland de {gräns} starkaste."))
        else:
            behall.append(kod)
    if behall:
        logg.append("Behåller: " + ", ".join(innehav[k]["namn"] for k in behall) + ".")

    # 2. Fyll på med de starkaste som får plats inom reglerna
    vikt = cfg.mal_vikt
    max_bransch = max(1, int(math.floor(cfg.max_andel_per_bransch_procent / 100 / vikt + 1e-9)))
    max_land = max(1, int(math.floor(cfg.max_andel_per_land_procent / 100 * N + 1e-9)))
    if cfg.marknadsfilter == "hela" and not all(upptrend.values()) and any(upptrend.values()):
        # Ett land är i nedtrend: det andra landet får då fylla hela portföljen,
        # så att pengarna inte ligger oanvända i onödan.
        max_land = N
        logg.append("Eftersom bara ett land är i upptrend får det landet stå för hela portföljen just nu.")
    bransch_n, land_n = {}, {}
    for k in behall:
        bransch_n[info.get(k, innehav[k])["bransch"]] = bransch_n.get(info.get(k, innehav[k])["bransch"], 0) + 1
        land_n[innehav[k]["marknad"]] = land_n.get(innehav[k]["marknad"], 0) + 1
    antal = len(behall)
    hoppade = []
    for k in rang:
        if antal >= N:
            break
        if k in innehav or karens.get(k, "") > str(t.date()):
            continue
        i = info[k]
        if not upptrend[i["marknad"]]:
            continue
        pris_sek = close[k] * (fx if i["marknad"] == USA else 1.0)
        if pris_sek * 1.02 > vikt * varde:
            hoppade.append(f"{i['namn']} (en enda aktie kostar ca {pris_sek:,.0f} kr, mer än taket per aktie)".replace(",", " "))
            continue
        if bransch_n.get(i["bransch"], 0) >= max_bransch:
            hoppade.append(f"{i['namn']} (branschen {i['bransch']} är full)")
            continue
        if land_n.get(i["marknad"], 0) >= max_land:
            hoppade.append(f"{i['namn']} ({LAND[i['marknad']]} har redan max andel)")
            continue
        bransch_n[i["bransch"]] = bransch_n.get(i["bransch"], 0) + 1
        land_n[i["marknad"]] = land_n.get(i["marknad"], 0) + 1
        antal += 1
        avst = close[k] / sma[k] - 1
        kop.append({"typ": "kop", "kod": k, "mal_sek": round(vikt * varde, 2), "plats": plats[k],
                    "motivering": f"Aktien har stigit {procent(mom[k])} på ett år (sista månaden ej medräknad) "
                                  f"och är nr {plats[k]} av {len(rang)} i styrka. Kursen ligger {procent(avst)} "
                                  f"över 200-dagarssnittet, alltså i upptrend. Bransch: {i['bransch']}, "
                                  f"{LAND[i['marknad']]}."})
    if hoppade:
        logg.append("Hoppade över för att hålla spridningen: " + "; ".join(hoppade[:6]) +
                    (" med flera" if len(hoppade) > 6 else "") + ".")
    if antal < N:
        logg.append(f"Hittade bara {antal} aktier som uppfyller alla krav (målet är {N}). "
                    f"Resten får ligga kvar som kassa tills läget förbättras.")
    return salj, kop, logg


def dagliga_kontroller(t, cfg, sig, innehav, varde, vardering_sek, fx):
    """Kontroller varje dag: stop-loss och för stor andel i en aktie."""
    salj, logg = [], []
    close = sig.close_alla.loc[t]
    for kod, h in innehav.items():
        c = close.get(kod)
        if pd.isna(c):
            continue
        fall = c / h["hogsta_kurs"] - 1
        if cfg.stop_loss_procent > 0 and fall <= -cfg.stop_loss_procent / 100:
            salj.append(_salj(kod, None, f"Stop-loss: kursen har fallit {procent(fall)} från sin högsta "
                                         f"stängning sedan köpet. Gränsen är −{cfg.stop_loss_procent:g} %. "
                                         f"Säljer för att begränsa förlusten.", stop=True))
            continue
        andel = vardering_sek[kod] / varde if varde > 0 else 0
        if andel > (cfg.max_andel_per_aktie_procent + cfg.overvikt_marginal_procent) / 100:
            pris_sek = vardering_sek[kod] / h["antal"]
            overskott = vardering_sek[kod] - cfg.max_andel_per_aktie_procent / 100 * varde
            n = min(h["antal"], int(math.ceil(overskott / pris_sek)))
            if n > 0:
                salj.append(_salj(kod, n, f"Aktien har vuxit till {andel * 100:.1f} % av portföljen. "
                                          f"Taket är {cfg.max_andel_per_aktie_procent:g} %, så en del säljs.".replace(".", ",", 1)))
    return salj, logg


def _salj(kod, antal, motivering, stop=False):
    return {"typ": "salj", "kod": kod, "antal": antal, "motivering": motivering, "stop": stop}
