"""Historiskt test: kör strategin på de senaste årens riktiga kurser."""
from datetime import datetime
from zoneinfo import ZoneInfo

from dataclasses import replace

import pandas as pd

from . import motor, rapport, lagring
from .data import hamta_marknadsdata
from .statistik import serie, nyckeltal, avgifter

# Varianter som bestämdes I FÖRVÄG (innan resultaten sågs), för att undvika att
# strategin anpassas efter facit. Alla redovisas, oavsett hur de gick.
VARIANTER = [
    ("A. Nuvarande inställningar", {}),
    ("B. Marknadsfiltret gäller hela portföljen", {"marknadsfilter": "hela"}),
    ("C. Som B, men stop-loss vid 25 %", {"marknadsfilter": "hela", "stop_loss_procent": 25}),
    ("D. Som B, men ingen daglig stop-loss", {"marknadsfilter": "hela", "stop_loss_procent": 0}),
]


def _kor(cfg, data, dagar):
    m = motor.Motor(cfg, data, lage="historiskt", korning="historiskt")
    st = m.kor(dagar)
    berakn, faktisk = m.p.kontrollera_kassa()
    assert abs(berakn - faktisk) < 0.01, "Kassakontrollen stämmer inte!"
    return st


def sammanfatta(namn, st):
    dv = st["dagsvarden"]
    n = nyckeltal(serie(dv, "varde"))
    aff = st["portfolj"]["affarer"]
    return {"namn": namn, "total": n["total"], "arlig": n["arlig"], "max_nedgang": n["max_nedgang"],
            "kassa": sum(d["kassa"] / d["varde"] for d in dv) / len(dv), "affarer": len(aff),
            "avgifter": sum(avgifter(aff).values())}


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
    st = _kor(cfg, data, dagar)
    varianter = []
    for namn, andring in VARIANTER:
        c = replace(cfg, **andring)
        sv = st if not andring or all(getattr(cfg, k) == v for k, v in andring.items()) else _kor(c, data, dagar)
        varianter.append(sammanfatta(namn, sv))
        print(f"  {namn}: {varianter[-1]['total'] * 100:+.1f} %")
    ni = nyckeltal(serie(st["dagsvarden"], "index_blandat"))
    saknas = data.saknas
    meta = {"kord": f"{nu.day} {rapport.MANADER[nu.month - 1]} {nu.year}",
            "saknas_text": (f"{len(data.info)} aktier ingick i testet." +
                            (f" Data saknades för {len(saknas)}: {', '.join(saknas)}." if saknas else "")),
            "varianter": varianter, "index": ni}
    lagring.skriv_sida("historiskt-test.html", rapport.historisk_rapport(st, cfg, meta))
    lagring.spara_json(lagring.DATA / "historiskt_test.json",
                       {"meta": meta, "dagsvarden": st["dagsvarden"], "affarer": st["portfolj"]["affarer"]})
    return st
