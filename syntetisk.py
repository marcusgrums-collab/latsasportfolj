"""Påhittad kursdata för tester (används aldrig i den riktiga portföljen)."""
import numpy as np
import pandas as pd

from .aktielista import alla_aktier, SVERIGE, USA
from .data import Marknadsdata


def skapa(dagar=900, antal_per_marknad=25, seed=1, start="2019-01-01", split=True):
    rng = np.random.default_rng(seed)
    kal = pd.bdate_range(start, periods=dagar)
    alla = alla_aktier()
    se = [k for k, v in alla.items() if v["marknad"] == SVERIGE][:antal_per_marknad]
    us = [k for k, v in alla.items() if v["marknad"] == USA][:antal_per_marknad]
    koder = se + us
    # Helgdagar: varje marknad saknar ca 2 % av dagarna
    stangt = {SVERIGE: rng.random(dagar) < 0.02, USA: rng.random(dagar) < 0.02}

    close, openp, utd, spl = {}, {}, {}, {}
    for i, k in enumerate(koder):
        m = alla[k]["marknad"]
        drift = rng.normal(0.0003, 0.0006)
        vol = rng.uniform(0.01, 0.025)
        r = rng.normal(drift, vol, dagar)
        c = (50 if m == SVERIGE else 30) * rng.uniform(1, 8) * np.exp(np.cumsum(r))
        o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, vol / 3, dagar))
        d = np.zeros(dagar)
        d[rng.integers(50, dagar, 3)] = c.mean() * 0.01
        s = np.zeros(dagar)
        c, o = pd.Series(c, kal), pd.Series(o, kal)
        if split and i == 0:
            # Priserna i Yahoo är redan justerade för splitten bakåt i tiden
            s[dagar // 2] = 2.0
        close[k], openp[k] = c.where(~stangt[m]), o.where(~stangt[m])
        utd[k] = pd.Series(d, kal).where(~stangt[m], 0.0)
        spl[k] = pd.Series(s, kal)
    close, openp = pd.DataFrame(close), pd.DataFrame(openp)
    utd, spl = pd.DataFrame(utd), pd.DataFrame(spl)
    # Justerad kurs: räkna in utdelningar bakåt (enkel modell)
    adj = close.copy()
    for k in koder:
        faktor = (1 - utd[k] / close[k].ffill()).iloc[::-1].cumprod().iloc[::-1].shift(-1).fillna(1.0)
        adj[k] = close[k] * faktor
    fx = pd.Series(10 * np.exp(np.cumsum(rng.normal(0, 0.005, dagar))), kal)
    idx_se = pd.Series(2000 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, dagar))), kal).where(~stangt[SVERIGE])
    idx_us = pd.Series(4000 * np.exp(np.cumsum(rng.normal(0.0004, 0.01, dagar))), kal).where(~stangt[USA])
    info = {k: alla[k] for k in koder}
    return Marknadsdata(openp, close, adj, utd, spl, fx * (1 + rng.normal(0, 0.001, dagar)), fx,
                        {SVERIGE: idx_se, USA: idx_us},
                        {"XACT-OMXS30.ST": idx_se * 1.0, "^SP500TR": idx_us * 1.0}, info, [])
