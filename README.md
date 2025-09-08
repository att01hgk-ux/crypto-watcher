# Crypto Watcher (Streamlit)

**Ne yapar?**
- CoinGecko verileriyle ilk 250–1000 arası (market cap'e göre) coinleri tarar
- 1s / 24s değişim, Hacim/MCAP ve basit momentum skoruyla potansiyel hareketlileri listeler
- Seçili coinin 7 günlük OHLC ve RSI grafiğini gösterir
- Yerel bir **izleme listesi** tutar

> Yatırım tavsiyesi değildir; tamamen bilgi amaçlıdır.

## Kurulum
1) Python 3.10+ kurulu olmalı.
2) Bu klasörde terminal aç:
```bash
pip install -r requirements.txt
streamlit run app.py
```
3) Tarayıcıda otomatik açılmazsa: http://localhost:8501

## Kullanım İpuçları
- Sol kenardan filtreleri ayarla (min momentum, min 1s/24s %, Hacim/MCAP eşiği).
- Sağdaki "Ayrıntı" bölümünden coin seç, **RSI** grafiğine bak ve izleme listene ekle.
- Piyasa daralırken eşikleri düşür, volatil dönemlerde yükselt.

## SSS
- **API anahtarı gerekiyor mu?** Hayır, CoinGecko’nun herkese açık uç noktaları kullanılır. Çok sık istek yaparsan hız kısıtına takılabilirsin.
- **TRY/EUR seçebilir miyim?** Evet, kenar çubuğundan para birimini değiştirebilirsin.
- **Neden “kesin yükseliş” vermez?** Piyasa belirsizdir; bu araç yalnızca veriyi toplar ve basit sinyaller üretir.

## Uyarı
Bu uygulama, finansal tavsiye vermez. Tüm kararlar sana aittir.
