"""Nyckeltal: avkastning, årlig avkastning, största nedgång m.m."""
import math

import pandas as pd


def serie(dagsvarden, falt):
    s = pd.Series({pd.Timestamp(d["datum"]): d.get(falt) for d in dagsvarden}, dtype="float64")
    return s.dropna()


def nyckeltal(s: pd.Series):
    if len(s) < 2:
        return None
    total = s.iloc[-1] / s.iloc[0] - 1
    ar = max((s.index[-1] - s.index[0]).days / 365.25, 1e-9)
    arlig = (1 + total) ** (1 / ar) - 1 if ar >= 0.99 else None
    topp = s.cummax()
    ned = (s / topp - 1).min()
    r = s.pct_change().dropna()
    vol = r.std() * math.sqrt(252) if len(r) > 20 else None
    return {"total": total, "arlig": arlig, "max_nedgang": ned, "volatilitet": vol, "ar": ar}


def per_ar(s: pd.Series):
    """Avkastning per kalenderår (första året räknas från startdagen)."""
    ut = {}
    forra = s.iloc[0]
    for ar, grupp in s.groupby(s.index.year):
        ut[int(ar)] = grupp.iloc[-1] / forra - 1
        forra = grupp.iloc[-1]
    return ut


def avgifter(affarer):
    return {
        "courtage": round(sum(a["courtage_sek"] for a in affarer), 2),
        "valuta": round(sum(a["valuta_sek"] for a in affarer), 2),
        "spread": round(sum(a["spread_sek"] for a in affarer), 2),
    }
