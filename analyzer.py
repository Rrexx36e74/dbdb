"""
=============================================================
  analyzer.py — Engine Analisa Teknikal
  Data: CCXT (crypto) + yfinance (forex/saham)
  Indikator: pandas-ta
  AI: Groq (primary) → Gemini (fallback) — GRATIS
=============================================================
"""

import os
import json
import time
import logging
import warnings
import numpy as np
import pandas as pd
import pandas_ta as ta
import ccxt
import yfinance as yf
from groq import Groq
import google.generativeai as genai

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

# ── TF mapping ───────────────────────────────────────────────
TF_MAP_CCXT = {
    "1m":"1m","5m":"5m","15m":"15m","30m":"30m",
    "1h":"1h","4h":"4h","1d":"1d","1wk":"1w",
}
TF_MAP_YFINANCE = {
    "1m":"1m","5m":"5m","15m":"15m","30m":"30m",
    "1h":"1h","4h":"1h","1d":"1d","1wk":"1wk",
}


class TechnicalAnalyzer:

    def __init__(self):
        # Groq — gratis 30 req/menit, sangat cepat
        groq_key = os.getenv("GROQ_API_KEY", "")
        self.groq = Groq(api_key=groq_key) if groq_key else None

        # Gemini — gratis 60 req/menit
        gem_key = os.getenv("GEMINI_API_KEY", "")
        if gem_key:
            genai.configure(api_key=gem_key)
            self.gemini = genai.GenerativeModel("gemini-1.5-flash")
        else:
            self.gemini = None

        # CCXT Binance (no API key needed for public data)
        self.exchange = ccxt.binance({"enableRateLimit": True})

    # ── Determine data source ────────────────────────────────
    def _is_crypto(self, symbol: str) -> bool:
        return "/" in symbol

    def _fetch_crypto(self, symbol: str, tf: str, limit: int = 300):
        ccxt_tf = TF_MAP_CCXT.get(tf, "1h")
        ohlcv = self.exchange.fetch_ohlcv(symbol, ccxt_tf, limit=limit)
        df = pd.DataFrame(ohlcv, columns=["timestamp","open","high","low","close","volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df.astype(float)

    def _fetch_traditional(self, symbol: str, tf: str):
        yf_tf = TF_MAP_YFINANCE.get(tf, "1h")
        # Period berdasarkan timeframe
        period_map = {
            "1m":"7d","5m":"60d","15m":"60d","30m":"60d",
            "1h":"730d","4h":"730d","1d":"5y","1wk":"10y",
        }
        period = period_map.get(tf, "60d")

        # Yahoo Finance 4h workaround: pakai 1h lalu resample
        if tf == "4h":
            df = yf.download(symbol, period="730d", interval="1h",
                             progress=False, auto_adjust=True)
            if df.empty:
                raise ValueError(f"Data kosong untuk {symbol}")
            df = df.resample("4h").agg({
                "Open":"first","High":"max","Low":"min",
                "Close":"last","Volume":"sum"
            }).dropna()
        else:
            df = yf.download(symbol, period=period, interval=yf_tf,
                             progress=False, auto_adjust=True)

        if df.empty:
            raise ValueError(f"Data kosong untuk {symbol}")

        df.columns = [c.lower() for c in df.columns]
        return df.astype(float)

    def get_current_price(self, symbol: str) -> dict:
        try:
            if self._is_crypto(symbol):
                ticker = self.exchange.fetch_ticker(symbol)
                return {"price": ticker["last"]}
            else:
                t = yf.Ticker(symbol)
                info = t.fast_info
                return {"price": info.last_price}
        except Exception as e:
            logger.warning(f"Price fetch error {symbol}: {e}")
            return None

    # ── Calculate all indicators ─────────────────────────────
    def _calculate_indicators(self, df: pd.DataFrame) -> dict:
        close = df["close"]
        high  = df["high"]
        low   = df["low"]
        vol   = df["volume"]

        # RSI
        rsi_s  = ta.rsi(close, length=14)
        rsi    = float(rsi_s.iloc[-1]) if rsi_s is not None else 50.0

        # MACD
        macd_df = ta.macd(close, fast=12, slow=26, signal=9)
        macd     = float(macd_df["MACD_12_26_9"].iloc[-1])   if macd_df is not None else 0
        macd_sig = float(macd_df["MACDs_12_26_9"].iloc[-1])  if macd_df is not None else 0
        macd_hist= float(macd_df["MACDh_12_26_9"].iloc[-1])  if macd_df is not None else 0

        # Bollinger Bands
        bb_df  = ta.bbands(close, length=20, std=2)
        bb_u   = float(bb_df["BBU_20_2.0"].iloc[-1]) if bb_df is not None else 0
        bb_m   = float(bb_df["BBM_20_2.0"].iloc[-1]) if bb_df is not None else 0
        bb_l   = float(bb_df["BBL_20_2.0"].iloc[-1]) if bb_df is not None else 0

        # EMA
        ema9   = float(ta.ema(close, 9).iloc[-1])
        ema20  = float(ta.ema(close, 20).iloc[-1])
        ema50  = float(ta.ema(close, 50).iloc[-1])
        ema100 = float(ta.ema(close, 100).iloc[-1])
        ema200 = float(ta.ema(close, 200).iloc[-1])

        # SMA
        sma20  = float(ta.sma(close, 20).iloc[-1])

        # Stochastic
        stoch_df = ta.stoch(high, low, close, k=14, d=3)
        stoch_k  = float(stoch_df["STOCHk_14_3_3"].iloc[-1]) if stoch_df is not None else 50
        stoch_d  = float(stoch_df["STOCHd_14_3_3"].iloc[-1]) if stoch_df is not None else 50

        # ADX / DMI
        adx_df   = ta.adx(high, low, close, length=14)
        adx      = float(adx_df["ADX_14"].iloc[-1])   if adx_df is not None else 0
        di_plus  = float(adx_df["DMP_14"].iloc[-1])   if adx_df is not None else 0
        di_minus = float(adx_df["DMN_14"].iloc[-1])   if adx_df is not None else 0

        # ATR
        atr = float(ta.atr(high, low, close, length=14).iloc[-1])

        # Williams %R
        wr_s = ta.willr(high, low, close, length=14)
        williams_r = float(wr_s.iloc[-1]) if wr_s is not None else -50

        # Volume ratio
        vol_ma     = vol.rolling(20).mean()
        vol_ratio  = float(vol.iloc[-1] / vol_ma.iloc[-1]) if vol_ma.iloc[-1] > 0 else 1.0

        # Support & Resistance (pivot sederhana)
        recent = df.tail(50)
        support    = float(recent["low"].rolling(10).min().iloc[-1])
        resistance = float(recent["high"].rolling(10).max().iloc[-1])

        price = float(close.iloc[-1])

        return {
            "price": price,
            "rsi": rsi,
            "macd": macd, "macd_signal": macd_sig, "macd_hist": macd_hist,
            "bb_upper": bb_u, "bb_mid": bb_m, "bb_lower": bb_l,
            "ema9": ema9, "ema20": ema20, "ema50": ema50,
            "ema100": ema100, "ema200": ema200, "sma20": sma20,
            "stoch_k": stoch_k, "stoch_d": stoch_d,
            "adx": adx, "di_plus": di_plus, "di_minus": di_minus,
            "atr": atr, "williams_r": williams_r,
            "volume": float(vol.iloc[-1]),
            "vol_ratio": vol_ratio,
            "support": support, "resistance": resistance,
        }

    # ── Candlestick pattern detection ────────────────────────
    def _detect_patterns(self, df: pd.DataFrame) -> str:
        patterns = []
        o = df["open"].values
        h = df["high"].values
        l = df["low"].values
        c = df["close"].values

        # Doji
        body = abs(c[-1] - o[-1])
        wick = h[-1] - l[-1]
        if wick > 0 and body / wick < 0.1:
            patterns.append("Doji (indikasi pembalikan)")

        # Hammer / Inverted Hammer
        lower_wick = min(o[-1], c[-1]) - l[-1]
        upper_wick = h[-1] - max(o[-1], c[-1])
        if lower_wick > body * 2 and upper_wick < body * 0.5:
            patterns.append("Hammer 🔨 (bullish reversal)")
        if upper_wick > body * 2 and lower_wick < body * 0.5:
            patterns.append("Shooting Star ⭐ (bearish reversal)")

        # Engulfing
        prev_body = abs(c[-2] - o[-2])
        curr_body = abs(c[-1] - o[-1])
        if (c[-2] < o[-2] and c[-1] > o[-1]
                and o[-1] < c[-2] and c[-1] > o[-2]
                and curr_body > prev_body):
            patterns.append("Bullish Engulfing 🟢")
        if (c[-2] > o[-2] and c[-1] < o[-1]
                and o[-1] > c[-2] and c[-1] < o[-2]
                and curr_body > prev_body):
            patterns.append("Bearish Engulfing 🔴")

        # Marubozu
        if body > wick * 0.9 and c[-1] > o[-1]:
            patterns.append("Bullish Marubozu (momentum kuat)")
        elif body > wick * 0.9 and c[-1] < o[-1]:
            patterns.append("Bearish Marubozu (tekanan jual kuat)")

        # Morning/Evening Star (3 candle)
        if len(df) >= 3:
            if (c[-3] < o[-3] and abs(c[-2]-o[-2]) < prev_body*0.3 and c[-1] > o[-1]):
                patterns.append("Morning Star ⭐ (bullish reversal kuat)")
            if (c[-3] > o[-3] and abs(c[-2]-o[-2]) < prev_body*0.3 and c[-1] < o[-1]):
                patterns.append("Evening Star 🌆 (bearish reversal kuat)")

        return "• " + "\n• ".join(patterns) if patterns else "Tidak ada pola signifikan"

    # ── Determine signal from indicators ─────────────────────
    def _score_signal(self, ind: dict) -> tuple:
        score = 0
        reasons = []

        rsi = ind["rsi"]
        if rsi < 30:
            score += 2; reasons.append("RSI oversold")
        elif rsi < 45:
            score += 1; reasons.append("RSI bullish zone")
        elif rsi > 70:
            score -= 2; reasons.append("RSI overbought")
        elif rsi > 55:
            score -= 1; reasons.append("RSI bearish zone")

        if ind["macd"] > ind["macd_signal"]:
            score += 1; reasons.append("MACD bullish crossover")
        else:
            score -= 1; reasons.append("MACD bearish crossover")

        if ind["macd_hist"] > 0 and ind["macd_hist"] > 0:
            score += 1
        else:
            score -= 1

        if ind["ema20"] > ind["ema50"]:
            score += 1; reasons.append("EMA20 > EMA50 bullish")
        else:
            score -= 1; reasons.append("EMA20 < EMA50 bearish")

        if ind["ema50"] > ind["ema200"]:
            score += 1; reasons.append("Golden zone")
        else:
            score -= 1; reasons.append("Death zone")

        stk = ind["stoch_k"]
        if stk < 20:
            score += 1; reasons.append("Stoch oversold")
        elif stk > 80:
            score -= 1; reasons.append("Stoch overbought")

        adx = ind["adx"]
        if adx > 25:
            if ind["di_plus"] > ind["di_minus"]:
                score += 1
            else:
                score -= 1

        if ind["vol_ratio"] > 1.5:
            score = int(score * 1.3)

        if score >= 3:
            signal = "BUY"
            strength = "Kuat 💪" if score >= 5 else "Sedang 🟡"
        elif score <= -3:
            signal = "SELL"
            strength = "Kuat 💪" if score <= -5 else "Sedang 🟡"
        else:
            signal = "NEUTRAL"
            strength = "Lemah ⚪"

        return signal, strength, score, reasons

    # ── Calculate TP / SL ────────────────────────────────────
    def _calculate_tp_sl(self, ind: dict, signal: str) -> dict:
        price  = ind["price"]
        atr    = ind["atr"] if ind["atr"] > 0 else price * 0.01
        sup    = ind["support"]
        res    = ind["resistance"]

        if signal == "BUY":
            sl     = max(sup, price - atr * 1.5)
            risk   = price - sl
            tp1    = price + risk * 1.0
            tp2    = price + risk * 2.0
            tp3    = min(res * 1.02, price + risk * 3.0)
            entry  = f"{(price - atr * 0.2):,.4f} – {price:,.4f}" if price < 10 else \
                     f"{(price - atr * 0.2):,.2f} – {price:,.2f}"
            trend  = "📈 Uptrend"
        elif signal == "SELL":
            sl     = min(res, price + atr * 1.5)
            risk   = sl - price
            tp1    = price - risk * 1.0
            tp2    = price - risk * 2.0
            tp3    = max(sup * 0.98, price - risk * 3.0)
            entry  = f"{price:,.4f} – {(price + atr * 0.2):,.4f}" if price < 10 else \
                     f"{price:,.2f} – {(price + atr * 0.2):,.2f}"
            trend  = "📉 Downtrend"
        else:
            sl  = price - atr * 1.5
            tp1 = price + atr * 1.0
            tp2 = price + atr * 2.0
            tp3 = price + atr * 3.0
            entry = f"~{price:,.2f}"
            trend = "↔️ Sideways"
            risk  = atr * 1.5

        rr = (tp2 - price) / (price - sl) if signal == "BUY" and (price - sl) > 0 else \
             (price - tp2) / (sl - price) if signal == "SELL" and (sl - price) > 0 else 1.0

        return {
            "tp1": tp1, "tp2": tp2, "tp3": tp3,
            "sl": sl, "entry_zone": entry,
            "risk_reward": round(abs(rr), 2),
            "trend": trend,
        }

    # ── AI Analysis via Groq or Gemini ───────────────────────
    def _ai_analysis(self, ind: dict, signal: str, reasons: list,
                     symbol: str, tf: str, pattern: str) -> dict:

        prompt = f"""Kamu adalah analis teknikal profesional berpengalaman 15 tahun. 
Analisa data teknikal berikut dan berikan insight mendalam dalam Bahasa Indonesia.

ASET: {symbol} | TIMEFRAME: {tf}
SINYAL UTAMA: {signal}
HARGA: {ind['price']}

INDIKATOR:
- RSI(14): {ind['rsi']:.1f}
- MACD: {ind['macd']:.5f} | Signal: {ind['macd_signal']:.5f} | Histogram: {ind['macd_hist']:.5f}
- Stochastic K/D: {ind['stoch_k']:.1f}/{ind['stoch_d']:.1f}
- ADX: {ind['adx']:.1f} (+DI:{ind['di_plus']:.1f} -DI:{ind['di_minus']:.1f})
- Williams %R: {ind['williams_r']:.1f}
- BB: Upper={ind['bb_upper']:.4f} Mid={ind['bb_mid']:.4f} Lower={ind['bb_lower']:.4f}
- EMA 9/20/50/200: {ind['ema9']:.4f}/{ind['ema20']:.4f}/{ind['ema50']:.4f}/{ind['ema200']:.4f}
- ATR(14): {ind['atr']:.4f}
- Volume Ratio: {ind['vol_ratio']:.2f}x rata-rata
- Support: {ind['support']:.4f} | Resistance: {ind['resistance']:.4f}
- Pola Candlestick: {pattern}

ALASAN SINYAL: {', '.join(reasons)}

Berikan analisa dalam format JSON berikut PERSIS (tanpa komentar):
{{
  "narrative": "narasi analisa mendalam 3-4 kalimat, jelaskan kondisi market dan konfluensi sinyal",
  "recommendation": "rekomendasi aksi spesifik 1-2 kalimat",
  "confidence": "angka 0-100 tingkat keyakinan sinyal",
  "key_level": "level harga kunci yang paling penting"
}}"""

        result = {
            "narrative": "Analisa AI tidak tersedia saat ini.",
            "recommendation": "Gunakan indikator di atas sebagai panduan.",
            "confidence": 50,
            "key_level": str(ind["price"]),
        }

        # Coba Groq dulu
        if self.groq:
            try:
                resp = self.groq.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=600,
                )
                raw = resp.choices[0].message.content.strip()
                # Bersihkan markdown jika ada
                raw = raw.replace("```json","").replace("```","").strip()
                parsed = json.loads(raw)
                result.update(parsed)
                return result
            except Exception as e:
                logger.warning(f"Groq error, fallback ke Gemini: {e}")

        # Fallback Gemini
        if self.gemini:
            try:
                resp = self.gemini.generate_content(
                    prompt + "\n\nPenting: Balas HANYA dengan JSON, tanpa teks lain."
                )
                raw = resp.text.strip()
                raw = raw.replace("```json","").replace("```","").strip()
                parsed = json.loads(raw)
                result.update(parsed)
                return result
            except Exception as e:
                logger.warning(f"Gemini error: {e}")

        return result

    # ── Main entry point ─────────────────────────────────────
    def full_analysis(self, symbol: str, tf: str) -> dict:
        try:
            logger.info(f"Analyzing {symbol} TF:{tf}")

            # 1. Fetch data
            if self._is_crypto(symbol):
                df = self._fetch_crypto(symbol, tf)
            else:
                df = self._fetch_traditional(symbol, tf)

            if len(df) < 50:
                return {"error": f"Data tidak cukup untuk {symbol} (min 50 candle)"}

            # 2. Calculate indicators
            ind = self._calculate_indicators(df)

            # 3. Detect patterns
            pattern = self._detect_patterns(df)

            # 4. Score signal
            signal, strength, score, reasons = self._score_signal(ind)

            # 5. Calculate TP/SL
            tp_sl = self._calculate_tp_sl(ind, signal)

            # 6. AI analysis
            ai = self._ai_analysis(ind, signal, reasons, symbol, tf, pattern)

            # Merge AI result into tp_sl dict for bot.py
            ai_merged = {**tp_sl, **ai, "pattern": pattern}

            return {
                "signal": signal,
                "strength": strength,
                "score": score,
                "indicators": ind,
                "ai_analysis": ai_merged,
            }

        except Exception as e:
            logger.error(f"full_analysis error [{symbol}]: {e}")
            return {"error": str(e)}
