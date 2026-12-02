"""Automatiska kontroller. Körs före varje daglig körning på GitHub.
Om någon kontroll misslyckas görs ingen körning den dagen."""
import json
import math

import pandas as pd
import pytest

from portfolj import kostnader, syntetisk, motor
from portfolj.bokforing import Portfolj, Bokforingsfel
from portfolj.installningar import skapa_installningar, FelIInstallningar, las_installningar
from portfolj.aktielista import alla_aktier

CFG = skapa_installningar({})
INFO = alla_aktier()


def kor_historiskt(data, cfg=CFG, fran=260, till=None):
    m = motor.Motor(cfg, data, lage="historiskt")
    st = m.kor(m.sig.kalender[fran:till])
    return m, st


# ---------- Avgifter ----------
def test_avgifter_svensk_aktie():
    k = kostnader.kop(100, 100.0, "SE", 1.0, CFG)
    assert math.isclose(k["kurs_lokal"], 100.1)                # spread 0,10 %
    assert k["belopp_sek"] == 10010.0
    assert abs(k["courtage_sek"] - 25.03) <= 0.011             # 0,25 %
    assert k["valuta_sek"] == 0
    assert k["totalt_sek"] == round(k["belopp_sek"] + k["courtage_sek"], 2)
    assert kostnader.kop(1, 50.0, "SE", 1.0, CFG)["courtage_sek"] == 1.0  # minst 1 kr


def test_avgifter_amerikansk_aktie():
    k = kostnader.kop(10, 100.0, "US", 10.0, CFG)
    assert math.isclose(k["kurs_lokal"], 100.05)
    assert k["belopp_sek"] == 10005.0
    assert abs(k["courtage_sek"] - 25.01) <= 0.01
    assert abs(k["valuta_sek"] - 25.08) <= 0.011               # 0,25 % växling
    s = kostnader.salj(10, 100.0, "US", 10.0, CFG)
    assert s["totalt_sek"] < 10000 < k["totalt_sek"]            # köp + sälj kostar alltid något
    assert kostnader.kop(1, 5.0, "US", 10.0, CFG)["courtage_sek"] == 10.0  # minst 1 dollar


def test_max_antal_ryms_i_budget():
    for budget in (500, 1234.56, 9999, 50000):
        for marknad, fx in (("SE", 1.0), ("US", 10.7)):
            n = kostnader.max_antal(budget, 37.3, marknad, fx, CFG)
            assert kostnader.kop(n, 37.3, marknad, fx, CFG)["totalt_sek"] <= budget if n else True
            assert kostnader.kop(n + 1, 37.3, marknad, fx, CFG)["totalt_sek"] > budget


# ---------- Bokföring ----------
def test_bara_hela_aktier_och_ingen_negativ_kassa():
    p = Portfolj(10000)
    with pytest.raises(Bokforingsfel):
        p.kop("2024-01-02", "VOLV-B.ST", INFO["VOLV-B.ST"], 2.5, 100, 1, CFG, "")
    with pytest.raises(Bokforingsfel):
        p.kop("2024-01-02", "VOLV-B.ST", INFO["VOLV-B.ST"], 1000, 100, 1, CFG, "")
    assert p.kassa == 10000
    p.kop("2024-01-02", "VOLV-B.ST", INFO["VOLV-B.ST"], 10, 100, 1, CFG, "")
    with pytest.raises(Bokforingsfel):
        p.salj("2024-01-03", "VOLV-B.ST", 11, 100, 1, CFG, "")


def test_utan_avgifter_forsvinner_inga_pengar():
    cfg = skapa_installningar({k: 0 for k in ("courtage_procent", "courtage_minst_kr", "courtage_usa_minst_dollar",
                                              "valutaavgift_procent", "spread_sverige_procent", "spread_usa_procent")})
    p = Portfolj(100000)
    p.kop("d", "AAPL", INFO["AAPL"], 7, 123.45, 10.33, cfg, "")
    p.kop("d", "VOLV-B.ST", INFO["VOLV-B.ST"], 13, 251.7, 1, cfg, "")
    p.salj("d", "AAPL", 3, 123.45, 10.33, cfg, "")
    p.salj("d", "AAPL", 4, 123.45, 10.33, cfg, "")
    p.salj("d", "VOLV-B.ST", 13, 251.7, 1, cfg, "")
    assert abs(p.kassa - 100000) < 0.02  # högst några ören avrundning
    assert p.innehav == {}


def test_split_andrar_antal_men_inte_varde():
    p = Portfolj(100000)
    p.kop("d", "AAPL", INFO["AAPL"], 7, 100, 10, CFG, "")
    fore = p.innehav_varde("AAPL", 100, 10) + p.kassa
    p.split("d2", "AAPL", 2.0, 50, 10)
    assert p.innehav["AAPL"]["antal"] == 14
    assert abs(p.innehav_varde("AAPL", 50, 10) + p.kassa - fore) < 1e-6
    p.split("d3", "AAPL", 1 / 4, 200, 10)   # omvänd split 4:1 -> 3,5 aktier: 3 kvar + 0,5 i kontanter
    assert p.innehav["AAPL"]["antal"] == 3
    assert abs(p.innehav_varde("AAPL", 200, 10) + p.kassa - fore) < 0.01


# ---------- Hela motorn ----------
@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_pengar_stammer_genom_hela_testet(seed):
    data = syntetisk.skapa(dagar=800, seed=seed)
    m, st = kor_historiskt(data)
    p = m.p
    # 1. Kassan går att räkna om från alla affärer och utdelningar
    berakn, faktisk = p.kontrollera_kassa()
    assert abs(berakn - faktisk) < 0.01
    # 2. Kassan har aldrig varit negativ, alla affärer är hela aktier
    assert all(d["kassa"] >= 0 for d in st["dagsvarden"])
    assert all(isinstance(a["antal"], int) and a["antal"] > 0 for a in p.affarer)
    # 3. Varje affärs kassaflöde = belopp ± avgifter
    for a in p.affarer:
        tecken = -1 if a["typ"] == "Köp" else 1
        vant = tecken * a["belopp_sek"] - a["courtage_sek"] - a["valuta_sek"]
        assert abs(a["kassaflode_sek"] - vant) < 0.011
    # 4. Vinst/förlust går ihop: slutvärde − start = realiserat + orealiserat + utdelningar
    t = m.sig.kalender[-1]
    varde, per, fx = m._vardering(t)
    realiserat = sum(a["resultat_sek"] for a in p.affarer if a["typ"] == "Sälj")
    orealiserat = sum(per[k] - h["anskaffning_sek"] for k, h in p.innehav.items())
    utd = sum(u["kassaflode_sek"] for u in p.utdelningar)
    assert abs((varde - p.startkapital) - (realiserat + orealiserat + utd)) < 0.05
    # 5. Antal aktier i innehaven = köpta − sålda
    for kod, h in p.innehav.items():
        netto = sum(a["antal"] if a["typ"] == "Köp" else -a["antal"] for a in p.affarer if a["kod"] == kod)
        assert netto == h["antal"]
    assert len(p.affarer) > 20


def test_riskregler_foljs():
    data = syntetisk.skapa(dagar=900, seed=7)
    m, st = kor_historiskt(data)
    varde_per_dag = {d["datum"]: d for d in st["dagsvarden"]}
    datum = [d["datum"] for d in st["dagsvarden"]]
    for a in m.p.affarer:
        if a["typ"] != "Köp":
            continue
        igar = varde_per_dag[datum[datum.index(a["datum"]) - 1]]
        # Max 10 % per aktie vid köp
        assert -a["kassaflode_sek"] <= CFG.max_andel_per_aktie_procent / 100 * igar["varde"] + 0.01
        # Kassan efter dagens köp ligger kvar över minsta kassa
        assert varde_per_dag[a["datum"]]["kassa"] >= CFG.minsta_kassa_procent / 100 * igar["varde"] - 0.01
    # Ingen aktie är någonsin mycket större än taket (dagliga kontrollen trimmar)
    # och stop-loss har använts
    assert any("Stop-loss" in a["motivering"] for a in m.p.affarer)


def test_inget_framtidsfusk():
    """Kör med all data, och med data som klipps efter dag X. Allt fram till X ska bli exakt likadant."""
    data = syntetisk.skapa(dagar=800, seed=5)
    kal = data.kalender
    for klipp in (500, 650):
        tX = kal[klipp]
        m_full, st_full = kor_historiskt(data, till=klipp + 1)
        m_klipp, st_klipp = kor_historiskt(data.till_och_med(tX), till=klipp + 1)
        assert st_full["dagsvarden"] == st_klipp["dagsvarden"]
        assert m_full.p.affarer == m_klipp.p.affarer
        assert st_full["vantande_order"] == st_klipp["vantande_order"]


def test_missade_dagar_och_omstart_ger_samma_resultat():
    """Körs programmet i omgångar (med sparat läge emellan, som vid missade dagar)
    ska det bli exakt samma som en lång körning."""
    data = syntetisk.skapa(dagar=700, seed=9, split=False)
    kal = data.kalender
    m = motor.Motor(CFG, data, lage="live", korning="a")
    facit = m.kor(kal[260:])
    st = None
    for i, (a, b) in enumerate([(260, 300), (300, 301), (301, 450), (450, 700)]):
        st = json.loads(json.dumps(st)) if st else None  # som att spara till fil och läsa in igen
        mm = motor.Motor(CFG, data.till_och_med(kal[b - 1]), st, lage="live", korning=str(i))
        st = mm.kor(kal[a:b])
    assert st["dagsvarden"] == facit["dagsvarden"]
    assert st["portfolj"]["affarer"] == facit["portfolj"]["affarer"]


def test_split_i_daglig_korning():
    """Aktie köpt i en tidigare körning splittas: antalet dubblas, värdet hoppar inte."""
    data = syntetisk.skapa(dagar=700, seed=11, split=False)
    kal = data.kalender
    m = motor.Motor(CFG, data.till_och_med(kal[400]), lage="live", korning="1")
    st = json.loads(json.dumps(m.kor(kal[260:401])))
    kod = next(iter(st["portfolj"]["innehav"]))
    antal_fore = st["portfolj"]["innehav"][kod]["antal"]
    varde_fore = st["dagsvarden"][-1]["varde"]
    # Nästa dag: Yahoo har nu justerat historiken för en 2:1-split
    d2 = data.till_och_med(kal[401])
    for df in (d2.open, d2.close, d2.adj):
        df.loc[:kal[400], kod] = df.loc[:kal[400], kod] / 2
        df.loc[kal[401], kod] = df.loc[kal[400], kod]   # oförändrad kurs (justerad)
    d2.open.loc[kal[401], kod] = d2.close.loc[kal[401], kod]
    d2.split.loc[kal[401], kod] = 2.0
    d2.utdelning.loc[kal[401], kod] = 0.0
    m2 = motor.Motor(CFG, d2, st, lage="live", korning="2")
    st2 = m2.kor([kal[401]])
    assert st2["portfolj"]["innehav"][kod]["antal"] == 2 * antal_fore
    assert any(b["typ"] == "split" for b in st2["beslut"])
    # Värdet får bara ändras av övriga aktiers kursrörelser, inte hoppa till följd av splitten
    assert abs(st2["dagsvarden"][-1]["varde"] / varde_fore - 1) < 0.15


# ---------- Inställningar ----------
def test_installningsfilen_gar_att_lasa():
    cfg = las_installningar("installningar.yaml")
    assert cfg.startkapital == 100000 and cfg.risknivå == "mellan" and cfg.antal_aktier == 15


def test_fel_i_installningar_ger_tydligt_besked():
    with pytest.raises(FelIInstallningar):
        skapa_installningar({"risknivå": "galen"})
    with pytest.raises(FelIInstallningar):
        skapa_installningar({"max_andel_per_aktie_procent": 25})
    with pytest.raises(FelIInstallningar):
        skapa_installningar({"startkapitl": 5})


def test_varianter_marknadsfilter_och_utan_stop_loss():
    data = syntetisk.skapa(dagar=800, seed=3)
    for andring in ({"marknadsfilter": "hela"}, {"marknadsfilter": "hela", "stop_loss_procent": 0}):
        cfg = skapa_installningar(andring)
        m, st = kor_historiskt(data, cfg)
        berakn, faktisk = m.p.kontrollera_kassa()
        assert abs(berakn - faktisk) < 0.01
        assert all(d["kassa"] >= 0 for d in st["dagsvarden"])
        if cfg.stop_loss_procent == 0:
            assert not any(a["motivering"].startswith("Stop-loss") for a in m.p.affarer)
    with pytest.raises(FelIInstallningar):
        skapa_installningar({"marknadsfilter": "kanske"})


def test_procenttext():
    from portfolj.strategi import procent
    assert procent(-0.003) == "−0,3 %"
    assert procent(0.123) == "+12 %"
