import numpy as np
import json
import os

WATCHLIST_FILE = "watchlist.json"

def compute_rsi(prices, period: int = 14):
    prices = np.asarray(prices, dtype=float)
    if prices.size < period + 1:
        return np.array([np.nan]*prices.size)
    deltas = np.diff(prices)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = np.zeros_like(prices)
    avg_loss = np.zeros_like(prices)
    avg_gain[period] = gains[:period].mean()
    avg_loss[period] = losses[:period].mean()
    for i in range(period+1, prices.size):
        avg_gain[i] = (avg_gain[i-1]*(period-1) + gains[i-1]) / period
        avg_loss[i] = (avg_loss[i-1]*(period-1) + losses[i-1]) / period
    rs = np.where(avg_loss == 0, np.inf, avg_gain/avg_loss)
    rsi = 100 - (100/(1+rs))
    rsi[:period] = np.nan
    return rsi

def momentum_score(pct1h, pct24h, vol_mcap):
    s = (pct1h.fillna(0)*0.4 + pct24h.fillna(0)*0.6) + (vol_mcap.fillna(0)*50)
    return s

def nice_change(x):
    if x is None:
        return "-"
    return f"{x:+.2f}%"
    
def load_watchlist():
    if os.path.exists(WATCHLIST_FILE):
        try:
            with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_watchlist(lst):
    try:
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
