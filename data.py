"""Hämtar riktig kursdata från Yahoo Finance (gratis) via paketet yfinance."""
import time
from dataclasses import dataclass, field

import pandas as pd

from .aktielista import alla_aktier, TRENDINDEX, JAMFORELSE_KANDIDATER, VALUTA, SVERIGE, USA


class Datafel(Exception):
    pass


@dataclass
class Marknadsdata:
    open: pd.DataFrame        # öppningskurs per dag, en kolumn per aktie
    close: pd.DataFrame       # stängningskurs
    adj: pd.DataFrame         # stängningskurs justerad för utdelningar (för signaler)
    utdelning: pd.DataFrame   # utdelning per aktie på X-dagen (0 = ingen)
    split: pd.DataFrame       # splitkvot (0 = ingen)
    fx_open: pd.Series        # kronor per dollar
    fx_close: pd.Series
    trendindex: dict          # marknad -> stängningsserie för prisindex
    jamforelse: dict          # kortkod -> serie (jämförelseindex)
    info: dict                # kortkod -> {"namn","bransch","marknad"} för aktier med data
    saknas: list = field(default_factory=list)

    @property
    def kalender(self):
        """Börsdagar: dagar då Stockholm eller New York hade handel."""
        dagar = set()
        for s in self.trendindex.values():
            dagar |= set(s.dropna().index)
        if not dagar:
            dagar = set(self.close.dropna(how="all").index)
        return pd.DatetimeIndex(sorted(dagar))

    def till_och_med(self, t):
        """Kopia av datan där allt efter dag t är bortklippt (används i tester mot framtidsfusk)."""
        t = pd.Timestamp(t)
        k = lambda x: x.loc[:t]
        return Marknadsdata(k(self.open), k(self.close), k(self.adj), k(self.utdelning), k(self.split),
                            k(self.fx_open), k(self.fx_close), {m: k(s) for m, s in self.trendindex.items()},
                            {m: k(s) for m, s in self.jamforelse.items()}, dict(self.info), list(self.saknas))


def _normalisera_index(df):
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    df = df.copy()
    df.index = idx.normalize()
    return df[~df.index.duplicated(keep="last")].sort_index()


def _ladda_ner(koder, start, forsok=3):
    import yfinance as yf
    delar = []
    for i in range(0, len(koder), 40):
        grupp = koder[i:i + 40]
        senaste_fel = None
        for f in range(forsok):
            try:
                df = yf.download(grupp, start=start, auto_adjust=False, actions=True, progress=False,
                                 group_by="column", threads=True, multi_level_index=True)
                if df is not None and len(df) > 0:
                    delar.append(_normalisera_index(df))
                    break
            except Exception as e:  # nätverksfel, tillfälligt stopp hos Yahoo m.m.
                senaste_fel = e
            time.sleep(10 * (f + 1))
        else:
            print(f"  Varning: kunde inte hämta {grupp[:3]}... ({senaste_fel})")
    if not delar:
        raise Datafel("Kunde inte hämta någon kursdata från Yahoo Finance.")
    return delar


def _falt(delar, namn):
    serier = []
    for df in delar:
        if isinstance(df.columns, pd.MultiIndex):
            if namn in df.columns.get_level_values(0):
                serier.append(df[namn])
        elif namn in df.columns:
            serier.append(df[[namn]])
    if not serier:
        return pd.DataFrame()
    ut = pd.concat(serier, axis=1)
    return ut.loc[:, ~ut.columns.duplicated()]


def hamta_marknadsdata(start) -> Marknadsdata:
    aktier = alla_aktier()
    trend = list(TRENDINDEX.values())
    jamf = [k for lista in JAMFORELSE_KANDIDATER.values() for k, _, _ in lista]
    koder = list(aktier) + trend + jamf + VALUTA
    koder = list(dict.fromkeys(koder))
    print(f"Hämtar kurser för {len(koder)} värdepapper från {start} ...")
    delar = _ladda_ner(koder, start)

    close = _falt(delar, "Close")
    openp = _falt(delar, "Open")
    adj = _falt(delar, "Adj Close")
    utd = _falt(delar, "Dividends")
    spl = _falt(delar, "Stock Splits")

    # Valuta
    fx_c = fx_o = None
    for k in VALUTA:
        if k in close.columns and close[k].notna().sum() > 20:
            fx_c, fx_o = close[k], openp[k] if k in openp.columns else close[k]
            break
    if fx_c is None:
        raise Datafel("Kunde inte hämta valutakursen USD/SEK.")
    # Felaktiga valutatick (t.ex. 0) rensas bort
    fx_c = fx_c.where((fx_c > 3) & (fx_c < 30))
    fx_o = fx_o.where((fx_o > 3) & (fx_o < 30)).fillna(fx_c)

    trendindex = {m: close[k] for m, k in TRENDINDEX.items() if k in close.columns}
    jamforelse = {}
    for m, lista in JAMFORELSE_KANDIDATER.items():
        for k, justerad, _ in lista:
            kalla = adj if justerad else close
            if k in kalla.columns and kalla[k].notna().sum() > 20:
                jamforelse[k] = kalla[k]

    info, saknas = {}, []
    for kod, i in aktier.items():
        if kod in close.columns and close[kod].notna().sum() > 30:
            info[kod] = i
        else:
            saknas.append(kod)
    if saknas:
        print(f"  Hittade ingen data för {len(saknas)} aktier (hoppar över): {', '.join(saknas[:10])}")
    k = list(info)
    rensa = lambda df: df.reindex(columns=k)
    close_a = rensa(close).where(lambda x: x > 0)
    open_a = rensa(openp).where(lambda x: x > 0)
    adj_a = rensa(adj).where(lambda x: x > 0).fillna(close_a)
    utd_a = rensa(utd).fillna(0.0) if not utd.empty else close_a * 0
    spl_a = rensa(spl).fillna(0.0) if not spl.empty else close_a * 0
    return Marknadsdata(open_a, close_a, adj_a, utd_a, spl_a, fx_o, fx_c, trendindex, jamforelse, info, saknas)
