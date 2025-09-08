import streamlit as st
import requests
import pandas as pd
import numpy as np
import time
import datetime as dt
from utils import compute_rsi, momentum_score, nice_change, save_watchlist, load_watchlist

st.set_page_config(page_title="Crypto Watcher", page_icon="📈", layout="wide")

API_BASE = "https://api.coingecko.com/api/v3"
SESSION = requests.Session()

@st.cache_data(ttl=180)
def fetch_markets(vs="usd", per_page=250, page=1, pct_windows="1h,24h,7d"):
    url = f"{API_BASE}/coins/markets"
    params = {
        "vs_currency": vs,
        "order": "market_cap_desc",
        "per_page": per_page,
        "page": page,
        "sparkline": True,
        "price_change_percentage": pct_windows
    }
    r = SESSION.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def make_dataframe(raw):
    if not raw:
        return pd.DataFrame()
    df = pd.json_normalize(raw)
    # Expand sparkline
    df["last_price"] = df["current_price"]
    # compute simple features
    df["mcap_rank"] = df["market_cap_rank"]
    for col in ["price_change_percentage_1h_in_currency","price_change_percentage_24h_in_currency","price_change_percentage_7d_in_currency"]:
        if col in df.columns:
            df[col] = df[col].astype(float)
    # compute momentum
    df["mom_1h_24h"] = df["price_change_percentage_1h_in_currency"].fillna(0)*0.4 + df["price_change_percentage_24h_in_currency"].fillna(0)*0.6
    df["vol_mcap"] = (df["total_volume"] / df["market_cap"]).replace([np.inf, -np.inf], np.nan).fillna(0)
    return df

def get_ohlc(coin_id, vs="usd", days=7):
    # CoinGecko OHLC supports days in [1,7,14,30,90,180,365,max]
    url = f"{API_BASE}/coins/{coin_id}/ohlc"
    params = {"vs_currency": vs, "days": days}
    r = SESSION.get(url, params=params, timeout=30)
    r.raise_for_status()
    # Return as DataFrame
    cols = ["timestamp","open","high","low","close"]
    data = r.json()
    df = pd.DataFrame(data, columns=cols)
    df["time"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df

def alert_text(row):
    bullets = []
    if row.get("price_change_percentage_1h_in_currency", 0) > 2:
        bullets.append("1s > %2.1f%%" % row["price_change_percentage_1h_in_currency"])
    if row.get("price_change_percentage_24h_in_currency", 0) > 5:
        bullets.append("24s > %2.1f%%" % row["price_change_percentage_24h_in_currency"])
    if row.get("vol_mcap", 0) > 0.2:
        bullets.append("Hacim/MCAP > 0.2")
    if row.get("mom_1h_24h", 0) > 3:
        bullets.append("Momentum pozitif")
    return " • ".join(bullets)

st.title("📈 Crypto Watcher — Anlık Trend & Uyarı")
st.caption("Bu uygulama, CoinGecko verilerini kullanarak potansiyel hareketli coinleri filtrelemeni sağlar. Yatırım tavsiyesi değildir.")

with st.sidebar:
    st.header("Ayarlar")
    vs = st.selectbox("Para Birimi", ["usd","eur","try"], index=0)
    pages = st.slider("İlk kaç coin (market cap sırasına göre)", min_value=250, max_value=1000, step=250, value=500)
    min_rank = st.number_input("Maks. Market Cap Sırası (küçük değer = büyük coin)", min_value=1, max_value=2000, value=500)
    vol_mcap_min = st.slider("Min Hacim / Piyasa Değeri", min_value=0.0, max_value=1.0, value=0.10, step=0.01)
    mom_min = st.slider("Min Momentum (1s/24s ağırlıklı)", min_value=-10.0, max_value=20.0, value=1.0, step=0.5)
    hour_change_min = st.slider("Min 1 Saatlik % Değişim", min_value=-10.0, max_value=20.0, value=0.5, step=0.5)
    day_change_min = st.slider("Min 24 Saatlik % Değişim", min_value=-20.0, max_value=50.0, value=1.0, step=0.5)
    refresh = st.button("Verileri Yenile")

# Fetch
all_pages = []
for p in range(1, int(pages/250)+1):
    try:
        raw = fetch_markets(vs=vs, per_page=250, page=p)
        all_pages.extend(raw)
    except Exception as e:
        st.warning(f"Veri alınamadı (sayfa {p}): {e}")
df = make_dataframe(all_pages)

if df.empty:
    st.stop()

# Filters
flt = (
    (df["mcap_rank"] <= min_rank) &
    (df["vol_mcap"] >= vol_mcap_min) &
    (df["mom_1h_24h"] >= mom_min) &
    (df["price_change_percentage_1h_in_currency"] >= hour_change_min) &
    (df["price_change_percentage_24h_in_currency"] >= day_change_min)
)
filtered = df.loc[flt].copy()

# Scoring
filtered["score"] = momentum_score(
    filtered["price_change_percentage_1h_in_currency"],
    filtered["price_change_percentage_24h_in_currency"],
    filtered["vol_mcap"]
)

# Alerts text
filtered["alert"] = filtered.apply(alert_text, axis=1)

# Display
st.subheader("Öne Çıkanlar")
st.dataframe(filtered.sort_values("score", ascending=False)[[
    "symbol","name","mcap_rank","last_price",
    "price_change_percentage_1h_in_currency",
    "price_change_percentage_24h_in_currency",
    "price_change_percentage_7d_in_currency",
    "vol_mcap","score","alert"
]].rename(columns={
    "symbol":"Sembol","name":"Ad",
    "mcap_rank":"Sıra","last_price":f"Fiyat ({vs.upper()})",
    "price_change_percentage_1h_in_currency":"1s %",
    "price_change_percentage_24h_in_currency":"24s %",
    "price_change_percentage_7d_in_currency":"7g %",
    "vol_mcap":"Hacim/MCAP","score":"Skor","alert":"Uyarı"
}), use_container_width=True)

# Details & RSI
st.subheader("Ayrıntı")
left, right = st.columns([1,1])
with left:
    sel = st.selectbox("Coin seç", df.sort_values("mcap_rank")["id"].tolist(), index=0)
with right:
    if st.button("Seçili coini izleme listesine ekle"):
        wl = load_watchlist()
        if sel not in wl:
            wl.append(sel)
            save_watchlist(wl)
            st.success(f"{sel} eklendi ✅")
        else:
            st.info("Zaten izleme listesinde.")

if sel:
    try:
        ohlc = get_ohlc(sel, vs=vs, days=7)
        ohlc["rsi"] = compute_rsi(ohlc["close"])
        st.line_chart(ohlc.set_index("time")[["close"]])
        st.line_chart(ohlc.set_index("time")[["rsi"]])
        st.caption("RSI 70 üzeri: aşırı alım | 30 altı: aşırı satım (klasik yorum).")
    except Exception as e:
        st.warning(f"OHLC/RSI getirilemedi: {e}")

st.subheader("İzleme Listem")
watch = load_watchlist()
if watch:
    st.write(", ".join(watch))
    if st.button("İzleme listesini temizle"):
        save_watchlist([])
        st.success("Temizlendi.")
else:
    st.caption("İzleme listesi boş. Ayrıntı bölümünden ekleyebilirsin.")

st.divider()
st.caption("Not: Bu uygulama yalnızca bilgi amaçlıdır; finansal tavsiye değildir.")
