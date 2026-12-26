# RALES IDX Support Alert

Aplikasi pemantau swing trading & peringatan *support* saham IDX (Python + GitHub Actions + PWA untuk Web & Android).

## Fitur Utama
- Sumber data OHLCV gratis dari **yfinance** (`.JK`).
- Perhitungan lokal indikator **EMA 20**, **EMA 50**, **RSI(14)**, rasio volume, dan arah candle.
- Pemisahan `data/watchlist.json` (level manual) dan `data/alerts_log.json` (status `TRIGGERED`, cooldown, reset mingguan, dan `last_bar_date`).
- Otomatisasi harian hari bursa WIB via GitHub Actions (`.github/workflows/monitor.yml`) dengan commit `[skip ci]`.
- Antarmuka web & PWA Android sederhana di folder `web/` untuk melihat status watchlist dan menambah emiten IDX.

## Cara Menjalankan Lokal
1. Instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan monitor sekali:
   ```bash
   python src/monitor.py
   ```
3. Jalankan unit test:
   ```bash
   pytest
   ```

## Konfigurasi Notifikasi (GitHub Secrets)
Tambahkan di **Settings → Secrets and variables → Actions**:
- `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` (opsional, untuk notifikasi Telegram)
- `NTFY_TOPIC` (opsional, untuk notifikasi push via https://ntfy.sh)
