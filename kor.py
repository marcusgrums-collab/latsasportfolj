"""Daglig körning av låtsasportföljen.

Körs automatiskt av GitHub varje vardagskväll. Kan också köras för hand:
    python kor.py                 (vanlig daglig körning)
    python kor.py --historiskt    (kör om det historiska testet)
"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from portfolj import lagring, motor, rapport
from portfolj.aktielista import TRENDINDEX, USA
from portfolj.data import hamta_marknadsdata, Datafel
from portfolj.historik import kor_historiskt_test
from portfolj.installningar import las_installningar, FelIInstallningar

SVENSK_TID = ZoneInfo("Europe/Stockholm")


def dagar_att_kora(kal, data, senast, nu):
    """Vilka börsdagar som inte körts än. Dagens datum tas bara med om New York har stängt
    och dagens kurser finns, annars tas den med nästa gång."""
    idag = pd.Timestamp(nu.date())
    efter_stangning = nu.hour * 60 + nu.minute >= 22 * 60 + 15
    usa = data.trendindex.get(USA)
    usa_idag = usa is not None and idag in usa.dropna().index
    dagar = [t for t in kal if (senast is None or t > pd.Timestamp(senast)) and t <= idag]
    if dagar and dagar[-1] == idag and not (efter_stangning and usa_idag):
        dagar = dagar[:-1]
    return dagar


def main():
    nu = datetime.now(SVENSK_TID)
    print(f"Låtsasportföljen – körning {nu:%Y-%m-%d %H:%M} (svensk tid)")
    try:
        cfg = las_installningar(lagring.ROT / "installningar.yaml")
    except FelIInstallningar as fel:
        print(f"FEL I INSTÄLLNINGARNA: {fel}")
        st = lagring.las_tillstand() or motor.nytt_tillstand(las_installningar("finns-inte.yaml"))
        lagring.skriv_sida("index.html", rapport.daglig_rapport(
            st, las_installningar("finns-inte.yaml"),
            f"Programmet kördes inte {nu:%Y-%m-%d}: det finns ett fel i installningar.yaml. {fel}"))
        sys.exit(1)

    if "--historiskt" in sys.argv:
        kor_historiskt_test(cfg)
        return

    st = lagring.las_tillstand()
    senast = st["senast_datum"] if st else None
    fran = (pd.Timestamp(senast) if senast else pd.Timestamp(nu.date())) - pd.Timedelta(days=620)
    try:
        data = hamta_marknadsdata(str(fran.date()))
    except Datafel as fel:
        print(f"Kunde inte hämta data: {fel}")
        if st:
            lagring.skriv_sida("index.html", rapport.daglig_rapport(
                st, cfg, f"Kurserna kunde inte hämtas vid körningen {nu:%Y-%m-%d %H:%M}. "
                         f"Programmet försöker igen nästa körning och tar då igen de missade dagarna."))
        return

    dagar = dagar_att_kora(data.kalender, data, senast, nu)
    if st is None:
        dagar = dagar[-1:]   # ny portfölj: starta på senaste stängda börsdagen
        print("Startar en ny portfölj.")
    if dagar:
        print(f"Kör {len(dagar)} börsdag(ar): {dagar[0].date()} – {dagar[-1].date()}")
        m = motor.Motor(cfg, data, st, lage="live", korning=nu.isoformat(timespec="minutes"))
        st = m.kor(dagar)
        berakn, faktisk = m.p.kontrollera_kassa()
        if abs(berakn - faktisk) > 0.01:
            raise SystemExit(f"Kassakontrollen stämmer inte ({berakn} mot {faktisk}). Sparar inget.")
        st["korningar"].append({"tid": nu.isoformat(timespec="minutes"), "dagar": [str(d.date()) for d in dagar]})
        st["korningar"] = st["korningar"][-200:]
        lagring.spara_tillstand(st)
    else:
        print("Inga nya börsdagar att köra (helg, helgdag eller redan kört idag).")
        if st is None:
            return

    lagring.skriv_csv(st, lagring.DOCS / "filer")
    lagring.skriv_sida("index.html", rapport.daglig_rapport(st, cfg))
    v = st["dagsvarden"][-1]
    print(f"Klart. Portföljens värde: {v['varde']:,.0f} kr ({v['datum']}).")

    if not (lagring.DOCS / "historiskt-test.html").exists():
        print("Inget historiskt test finns än – kör det nu.")
        kor_historiskt_test(cfg)


if __name__ == "__main__":
    main()
