"""Historiskt test: kör strategin på de senaste årens riktiga kurser."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from . import motor, rapport, lagring
from .data import hamta_marknadsdata


def kor_historiskt_test(cfg, data=None):
    nu = datetime.now(ZoneInfo("Europe/Stockholm"))
    start_test = pd.Timestamp(nu.date()) - pd.DateOffset(years=cfg.historiskt_test_ar)
    if data is None:
        # ca 1,6 år extra före start behövs för att räkna ut 12-månaders momentum och 200-dagarssnitt
        data = hamta_marknadsdata(str((start_test - pd.DateOffset(days=600)).date()))
    kal = data.kalender
    dagar = [t for t in kal if t >= start_test]
    # Minst ca 273 börsdagar historik krävs innan första dagen
    forsta_mojliga = kal[min(len(kal) - 1, cfg.momentum_dagar + cfg.hoppa_over_dagar)]
    dagar = [t for t in dagar if t >= forsta_mojliga]
    print(f"Historiskt test: {dagar[0].date()} – {dagar[-1].date()} ({len(dagar)} börsdagar)")
    m = motor.Motor(cfg, data, lage="historiskt", korning="historiskt")
    st = m.kor(dagar)
    berakn, faktisk = m.p.kontrollera_kassa()
    assert abs(berakn - faktisk) < 0.01, "Kassakontrollen stämmer inte!"
    saknas = data.saknas
    meta = {"kord": f"{nu.day} {rapport.MANADER[nu.month - 1]} {nu.year}",
            "saknas_text": (f"{len(data.info)} aktier ingick i testet." +
                            (f" Data saknades för {len(saknas)}: {', '.join(saknas)}." if saknas else ""))}
    lagring.skriv_sida("historiskt-test.html", rapport.historisk_rapport(st, cfg, meta))
    lagring.spara_json(lagring.DATA / "historiskt_test.json",
                       {"meta": meta, "dagsvarden": st["dagsvarden"], "affarer": st["portfolj"]["affarer"]})
    return st
