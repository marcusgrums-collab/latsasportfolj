"""Avgifter för köp och försäljning: courtage, valutaväxling och spread.

Alla belopp avrundas till hela ören. Totalen är alltid exakt summan av delarna,
så att inga ören försvinner eller uppstår.
"""
import math

from .aktielista import USA


def _ore(x):
    return round(x + 0.0, 2)


def _courtage_lokal(belopp_lokal, marknad, cfg):
    minst = cfg.courtage_usa_minst_dollar if marknad == USA else cfg.courtage_minst_kr
    return max(minst, belopp_lokal * cfg.courtage_procent / 100)


def kop(antal, pris_lokal, marknad, fx, cfg):
    """Vad ett köp kostar. fx = kronor per dollar (1 för svenska aktier)."""
    if marknad != USA:
        fx = 1.0
    spread = (cfg.spread_usa_procent if marknad == USA else cfg.spread_sverige_procent) / 100
    kurs = pris_lokal * (1 + spread)
    brutto_lokal = antal * kurs
    belopp_sek = _ore(brutto_lokal * fx)
    courtage_sek = _ore(_courtage_lokal(brutto_lokal, marknad, cfg) * fx)
    valuta_sek = _ore((belopp_sek + courtage_sek) * cfg.valutaavgift_procent / 100) if marknad == USA else 0.0
    return {
        "kurs_lokal": kurs,
        "belopp_sek": belopp_sek,
        "courtage_sek": courtage_sek,
        "valuta_sek": valuta_sek,
        "spread_sek": _ore(antal * pris_lokal * spread * fx),  # ingår redan i kursen, bara info
        "totalt_sek": _ore(belopp_sek + courtage_sek + valuta_sek),
    }


def salj(antal, pris_lokal, marknad, fx, cfg):
    """Vad en försäljning ger efter avgifter."""
    if marknad != USA:
        fx = 1.0
    spread = (cfg.spread_usa_procent if marknad == USA else cfg.spread_sverige_procent) / 100
    kurs = pris_lokal * (1 - spread)
    brutto_lokal = antal * kurs
    belopp_sek = _ore(brutto_lokal * fx)
    courtage_sek = _ore(_courtage_lokal(brutto_lokal, marknad, cfg) * fx)
    valuta_sek = _ore((belopp_sek - courtage_sek) * cfg.valutaavgift_procent / 100) if marknad == USA else 0.0
    return {
        "kurs_lokal": kurs,
        "belopp_sek": belopp_sek,
        "courtage_sek": courtage_sek,
        "valuta_sek": valuta_sek,
        "spread_sek": _ore(antal * pris_lokal * spread * fx),
        "totalt_sek": _ore(belopp_sek - courtage_sek - valuta_sek),
    }


def max_antal(budget_sek, pris_lokal, marknad, fx, cfg):
    """Största antal hela aktier vars totala köpkostnad ryms i budgeten."""
    if budget_sek <= 0 or pris_lokal <= 0:
        return 0
    fx_ = fx if marknad == USA else 1.0
    n = int(math.floor(budget_sek / (pris_lokal * fx_)))
    while n > 0 and kop(n, pris_lokal, marknad, fx, cfg)["totalt_sek"] > budget_sek:
        n -= 1
    return max(n, 0)
