"""Testar hela den dagliga körningen från början till slut, med påhittad data."""
import json
from datetime import datetime

import pandas as pd

import kor
from portfolj import lagring, syntetisk, historik


def test_hela_korningen(tmp_path, monkeypatch):
    for namn, varde in (("DATA", tmp_path / "data"), ("DOCS", tmp_path / "docs"),
                        ("TILLSTAND", tmp_path / "data" / "tillstand.json")):
        monkeypatch.setattr(lagring, namn, varde)
    allt = syntetisk.skapa(dagar=700, seed=21, split=False, start="2024-01-01")
    kal = allt.kalender
    monkeypatch.setattr(historik, "hamta_marknadsdata", lambda start: allt)

    # Körning 1: ny portfölj
    monkeypatch.setattr(kor, "hamta_marknadsdata", lambda start: allt.till_och_med(kal[400]))
    kor.main()
    st = json.loads((tmp_path / "data" / "tillstand.json").read_text(encoding="utf-8"))
    assert st["start_datum"] == str(kal[400].date())
    assert (tmp_path / "docs" / "index.html").exists()
    assert (tmp_path / "docs" / "historiskt-test.html").exists()
    assert (tmp_path / "docs" / "filer" / "affarer.csv").exists()

    # Körning 2: datorn/GitHub missade 30 börsdagar – ska tas igen
    monkeypatch.setattr(kor, "hamta_marknadsdata", lambda start: allt.till_och_med(kal[430]))
    kor.main()
    st = json.loads((tmp_path / "data" / "tillstand.json").read_text(encoding="utf-8"))
    assert st["senast_datum"] == str(kal[430].date())
    assert len(st["dagsvarden"]) == 31
    assert len(st["portfolj"]["affarer"]) > 5

    # Körning 3: samma dag igen – inget dubbelräknas
    kor.main()
    st2 = json.loads((tmp_path / "data" / "tillstand.json").read_text(encoding="utf-8"))
    assert st2["dagsvarden"] == st["dagsvarden"]

    # Körning 4: Yahoo svarar inte – inget går sönder, rapporten visar ett meddelande
    def fel(start):
        raise kor.Datafel("test")
    monkeypatch.setattr(kor, "hamta_marknadsdata", fel)
    kor.main()
    assert "kunde inte hämtas" in (tmp_path / "docs" / "index.html").read_text(encoding="utf-8")


def test_dagens_datum_vantar_tills_new_york_stangt():
    data = syntetisk.skapa(dagar=300, seed=1, start="2025-06-02")
    kal = data.kalender
    sista = kal[-1]
    tidigt = datetime(sista.year, sista.month, sista.day, 15, 0)
    sent = datetime(sista.year, sista.month, sista.day, 22, 50)
    assert kor.dagar_att_kora(kal, data, str(kal[-5].date()), tidigt)[-1] < sista
    usa_oppet = sista in data.trendindex["US"].dropna().index
    assert (kor.dagar_att_kora(kal, data, str(kal[-5].date()), sent)[-1] == sista) == usa_oppet
