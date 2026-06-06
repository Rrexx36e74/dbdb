# 🤖 TA Pro Bot — Panduan Setup Lengkap

Bot Telegram analisa teknikal canggih bertenaga AI Groq + Gemini (GRATIS).

---

## 📋 Daftar Fitur

- ✅ **10+ Indikator TA**: RSI, MACD, BB, EMA 9/20/50/100/200, Stoch, ADX, ATR, Williams %R
- ✅ **Multi Aset**: Crypto (Binance), Forex, Saham US & IDX
- ✅ **8 Timeframe**: 1m, 5m, 15m, 30m, 1j, 4j, 1H, 1M
- ✅ **Sinyal BUY/SELL/NEUTRAL** dengan kekuatan sinyal
- ✅ **TP 1/2/3 + Stop Loss** otomatis berbasis ATR & S/R
- ✅ **Risk/Reward ratio** otomatis
- ✅ **Deteksi Pola Candlestick**: Doji, Hammer, Engulfing, Marubozu, dll
- ✅ **Support & Resistance** otomatis
- ✅ **Narasi AI** dalam Bahasa Indonesia
- ✅ **Alert Harga** otomatis
- ✅ **Riwayat Analisa** per user
- ✅ **Full Button UI** — tanpa perlu ketik command
- ✅ **AI Groq (primary) + Gemini (fallback)** — 100% GRATIS

---

## 🚀 Cara Setup

### Step 1 — Buat Bot Telegram
1. Buka Telegram, cari `@BotFather`
2. Kirim `/newbot`
3. Ikuti instruksi, copy **token bot**

### Step 2 — Dapat API Key Gratis

**Groq** (RECOMMENDED — paling cepat):
1. Buka https://console.groq.com
2. Daftar gratis, buka "API Keys"
3. Klik "Create API Key", copy key-nya

**Gemini** (backup):
1. Buka https://aistudio.google.com/app/apikey
2. Login Google, klik "Create API Key"
3. Copy key-nya

### Step 3 — Setup File

```bash
# Clone / upload file ke server
# Masuk ke folder ta_bot

# Install dependencies
pip install -r requirements.txt

# Copy file env
cp .env.example .env

# Edit .env, isi token & API key
nano .env
```

Isi `.env`:
```
TELEGRAM_BOT_TOKEN=1234567890:ABCdef...
GROQ_API_KEY=gsk_xxxxxxxxxxxx
GEMINI_API_KEY=AIzaSyxxxxxxxx
```

### Step 4 — Jalankan Bot

```bash
python bot.py
```

---

## 🖥️ Deploy di Pterodactyl Panel

### Setup di Panel:
1. Buat server baru, pilih egg **Python Generic** atau **Python 3.11**
2. Upload semua file ke `/home/container/`
3. Set **Startup Command**:
   ```
   pip install -r requirements.txt && python bot.py
   ```
4. Tambahkan **Environment Variables** di panel:
   - `TELEGRAM_BOT_TOKEN` = token bot kamu
   - `GROQ_API_KEY` = groq key
   - `GEMINI_API_KEY` = gemini key
5. Start server

### Jika panel tidak support pip install otomatis:
Di startup command pakai:
```
pip install -r requirements.txt --quiet && python bot.py
```

---

## 📊 Cara Pakai Bot

| Aksi | Cara |
|------|------|
| Analisa aset baru | Menu → Analisa Teknikal → pilih jenis → ketik simbol |
| Analisa cepat | Menu → Sinyal Cepat → pilih dari daftar |
| Ganti timeframe | Setelah analisa → Ganti TF |
| Set alert harga | Setelah analisa → Set Alert Harga |
| Lihat indikator detail | Setelah analisa → Indikator Detail |
| Riwayat analisa | Menu → Riwayat Analisa |

### Contoh Simbol Valid:
| Jenis | Simbol |
|-------|--------|
| Crypto | `BTC/USDT`, `ETH/USDT`, `SOL/USDT` |
| Forex | `EURUSD=X`, `GBPUSD=X`, `USDJPY=X` |
| Gold | `GC=F` |
| Saham US | `AAPL`, `TSLA`, `NVDA`, `MSFT` |
| Saham IDX | `BBCA.JK`, `TLKM.JK`, `BMRI.JK` |

---

## ⚙️ Limit API Gratis

| Layanan | Limit Gratis |
|---------|-------------|
| Groq | 30 req/menit, 14.400 req/hari |
| Gemini 1.5 Flash | 60 req/menit, 1.500 req/hari |
| Binance (data) | Unlimited public data |
| Yahoo Finance | Unlimited (rate limit auto) |

Lebih dari cukup untuk penggunaan normal!

---

## ⚠️ Disclaimer

Bot ini hanya untuk tujuan edukasi dan informasi.
**BUKAN saran investasi.** Selalu lakukan riset sendiri (DYOR)
dan gunakan manajemen risiko yang tepat.
