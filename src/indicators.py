import numpy as np
import pandas as pd


def compute_ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(100)


def enrich_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    close = out["Close"]
    vol = out["Volume"]

    out["ema20"] = compute_ema(close, 20)
    out["ema50"] = compute_ema(close, 50)
    out["rsi14"] = compute_rsi(close, 14)
    out["vol_ma20"] = vol.rolling(20, min_periods=1).mean()
    out["vol_ratio"] = np.where(out["vol_ma20"] > 0, vol / out["vol_ma20"], 0.0)
    out["candle_dir"] = np.where(
        out["Close"] > out["Open"],
        "BULLISH",
        np.where(out["Close"] < out["Open"], "BEARISH", "DOJI"),
    )
    return out
