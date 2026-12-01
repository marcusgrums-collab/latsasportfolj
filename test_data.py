"""Kontrollerar att data i Yahoos format tolkas rätt."""
import numpy as np
import pandas as pd

from portfolj import data as datamodul


def falsk_yahoo(koder, start):
    dagar = pd.date_range("2024-01-02", periods=60, freq="B", tz="America/New_York")
    falt = ["Adj Close", "Close", "Dividends", "High", "Low", "Open", "Stock Splits", "Volume"]
    kol = pd.MultiIndex.from_product([falt, koder], names=["Price", "Ticker"])
    df = pd.DataFrame(np.nan, index=dagar, columns=kol)
    for k in koder:
        if k == "BKNG":   # en aktie som Yahoo inte har data för
            continue
        bas = 10.5 if "SEK" in k else 100.0
        df[("Close", k)] = bas
        df[("Open", k)] = bas
        df[("Adj Close", k)] = bas * 0.98
        df[("Dividends", k)] = 0.0
        df[("Stock Splits", k)] = 0.0
    return [datamodul._normalisera_index(df)]


def test_tolkning_av_yahoo_data(monkeypatch):
    monkeypatch.setattr(datamodul, "_ladda_ner", falsk_yahoo)
    d = datamodul.hamta_marknadsdata("2024-01-01")
    assert "VOLV-B.ST" in d.info and "AAPL" in d.info
    assert "BKNG" not in d.info and "BKNG" in d.saknas
    assert d.fx_close.iloc[-1] == 10.5
    assert d.close.index.tz is None
    assert set(d.trendindex) == {"SE", "US"}
    assert "XACT-OMXS30.ST" in d.jamforelse and "^SP500TR" in d.jamforelse
    assert len(d.kalender) == 60
