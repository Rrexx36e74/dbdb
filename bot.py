"""
=============================================================
  TA PRO BOT — Full Technical Analysis Telegram Bot
  AI: Groq (primary) + Gemini (fallback) — GRATIS
  Data: Binance CCXT (crypto) + Yahoo Finance (forex/saham)
=============================================================
"""

import os
import logging
import asyncio
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    BotCommand
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from dotenv import load_dotenv
from analyzer import TechnicalAnalyzer

load_dotenv()
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── Conversation states ──────────────────────────────────────
WAIT_SYMBOL, WAIT_TF, WAIT_ALERT_PRICE = range(3)

analyzer = TechnicalAnalyzer()

# ── Helpers ─────────────────────────────────────────────────
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Analisa Teknikal", callback_data="menu_analyze"),
         InlineKeyboardButton("⚡ Sinyal Cepat", callback_data="menu_quick")],
        [InlineKeyboardButton("🔔 Kelola Alert", callback_data="menu_alert"),
         InlineKeyboardButton("📋 Riwayat Analisa", callback_data="menu_history")],
        [InlineKeyboardButton("💡 Cara Pakai", callback_data="menu_help"),
         InlineKeyboardButton("⚙️ Pengaturan", callback_data="menu_settings")],
    ])

def timeframe_keyboard(symbol: str):
    tfs = [
        ("1m","1m"), ("5m","5m"), ("15m","15m"), ("30m","30m"),
        ("1j","1h"), ("4j","4h"), ("1H","1d"), ("1M","1wk"),
    ]
    rows = []
    row = []
    for label, tf in tfs:
        row.append(InlineKeyboardButton(label, callback_data=f"tf_{symbol}_{tf}"))
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")])
    return InlineKeyboardMarkup(rows)

def asset_type_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("₿ Crypto (BTC, ETH, dll)", callback_data="asset_crypto"),
         InlineKeyboardButton("💱 Forex (EUR/USD, dll)", callback_data="asset_forex")],
        [InlineKeyboardButton("📈 Saham US (AAPL, TSLA)", callback_data="asset_us"),
         InlineKeyboardButton("🇮🇩 Saham IDX (BBCA, dll)", callback_data="asset_idx")],
        [InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")],
    ])

def result_keyboard(symbol: str, tf: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Analisa Ulang", callback_data=f"reanalyze_{symbol}_{tf}"),
         InlineKeyboardButton("⏱️ Ganti TF", callback_data=f"changetf_{symbol}")],
        [InlineKeyboardButton("🔔 Set Alert Harga", callback_data=f"setalert_{symbol}"),
         InlineKeyboardButton("📊 Indikator Detail", callback_data=f"detail_{symbol}_{tf}")],
        [InlineKeyboardButton("📤 Bagikan Analisa", callback_data=f"share_{symbol}_{tf}"),
         InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")],
    ])

def quick_symbol_keyboard():
    symbols = [
        ("BTC/USDT","BTC/USDT"), ("ETH/USDT","ETH/USDT"), ("SOL/USDT","SOL/USDT"),
        ("EUR/USD","EURUSD=X"), ("GBP/USD","GBPUSD=X"), ("XAU/USD","GC=F"),
        ("AAPL","AAPL"), ("TSLA","TSLA"), ("BBCA.JK","BBCA.JK"),
    ]
    rows = []
    row = []
    for label, sym in symbols:
        row.append(InlineKeyboardButton(label, callback_data=f"quick_{sym}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")])
    return InlineKeyboardMarkup(rows)

# ── Command Handlers ─────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = (
        f"🤖 *Selamat datang, {user.first_name}!*\n\n"
        "Saya *TA Pro Bot* — asisten analisa teknikal bertenaga AI.\n\n"
        "✅ Analisa Crypto, Forex & Saham\n"
        "✅ 8 Timeframe (1m hingga Weekly)\n"
        "✅ 10+ Indikator + Interpretasi AI\n"
        "✅ TP, Stop Loss & Risk Management\n"
        "✅ Alert harga otomatis\n\n"
        "Pilih menu di bawah untuk mulai:"
    )
    await update.message.reply_text(
        text, parse_mode="Markdown",
        reply_markup=main_menu_keyboard()
    )

async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📚 *Cara Pakai TA Pro Bot*\n\n"
        "1️⃣ Tekan *Analisa Teknikal*\n"
        "2️⃣ Pilih jenis aset atau ketik simbol langsung\n"
        "3️⃣ Pilih timeframe sesuai gaya trading\n"
        "4️⃣ Tunggu analisa AI (5-10 detik)\n"
        "5️⃣ Baca sinyal, TP, SL & rekomendasi\n\n"
        "💡 *Contoh simbol:*\n"
        "`BTC/USDT` — Bitcoin\n"
        "`ETH/USDT` — Ethereum\n"
        "`EURUSD=X` — Euro/Dollar\n"
        "`AAPL` — Apple Inc\n"
        "`BBCA.JK` — BCA (IDX)\n"
        "`GC=F` — Gold Futures",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")
        ]])
    )

# ── Callback Handler ─────────────────────────────────────────
async def button_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    # ── Main menu ──
    if data == "back_main" or data == "menu_main":
        await query.edit_message_text(
            "🤖 *TA Pro Bot* — Menu Utama\n\nPilih aksi:",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard()
        )

    elif data == "menu_analyze":
        await query.edit_message_text(
            "📊 *Analisa Teknikal*\n\nPilih jenis aset:",
            parse_mode="Markdown",
            reply_markup=asset_type_keyboard()
        )

    elif data == "menu_quick":
        await query.edit_message_text(
            "⚡ *Sinyal Cepat* — Pilih aset populer:",
            parse_mode="Markdown",
            reply_markup=quick_symbol_keyboard()
        )

    elif data == "menu_help":
        await query.edit_message_text(
            "📚 *Cara Pakai TA Pro Bot*\n\n"
            "1️⃣ Pilih *Analisa Teknikal* atau *Sinyal Cepat*\n"
            "2️⃣ Pilih jenis aset atau ketik simbol manual\n"
            "3️⃣ Pilih timeframe (1m, 5m, 15m, 30m, 1j, 4j, 1H, 1M)\n"
            "4️⃣ Baca hasil analisa AI yang lengkap\n\n"
            "💡 *Tips Timeframe:*\n"
            "• 1m-5m → Scalping\n"
            "• 15m-30m → Day Trading\n"
            "• 1j-4j → Swing Trading\n"
            "• 1H-1M → Investasi",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")
            ]])
        )

    elif data == "menu_settings":
        await query.edit_message_text(
            "⚙️ *Pengaturan*\n\n"
            "Fitur pengaturan akan segera hadir!\n"
            "Meliputi: bahasa, mata uang default, notifikasi",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")
            ]])
        )

    elif data == "menu_alert":
        alerts = ctx.bot_data.get("alerts", {})
        user_alerts = {k: v for k, v in alerts.items()
                       if v.get("user_id") == query.from_user.id}
        if user_alerts:
            txt = "🔔 *Alert Aktif Kamu:*\n\n"
            rows = []
            for key, a in user_alerts.items():
                txt += f"• {a['symbol']} — Target: `{a['price']}`\n"
                rows.append([InlineKeyboardButton(
                    f"❌ Hapus {a['symbol']}", callback_data=f"delalert_{key}")])
            rows.append([InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")])
            await query.edit_message_text(txt, parse_mode="Markdown",
                                          reply_markup=InlineKeyboardMarkup(rows))
        else:
            await query.edit_message_text(
                "🔔 *Alert Harga*\n\nBelum ada alert aktif.\n"
                "Lakukan analisa dulu, lalu tekan 'Set Alert Harga'.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("📊 Analisa Dulu", callback_data="menu_analyze"),
                    InlineKeyboardButton("🏠 Menu", callback_data="back_main")
                ]])
            )

    elif data == "menu_history":
        history = ctx.user_data.get("history", [])
        if history:
            txt = "📋 *Riwayat Analisa Terakhir:*\n\n"
            rows = []
            for h in history[-5:]:
                txt += f"• {h['symbol']} TF:{h['tf']} — {h['signal']}\n"
                rows.append([InlineKeyboardButton(
                    f"🔄 Ulang {h['symbol']} {h['tf']}",
                    callback_data=f"tf_{h['symbol']}_{h['tf']}")])
            rows.append([InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")])
            await query.edit_message_text(txt, parse_mode="Markdown",
                                          reply_markup=InlineKeyboardMarkup(rows))
        else:
            await query.edit_message_text(
                "📋 Belum ada riwayat analisa.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("📊 Analisa Sekarang", callback_data="menu_analyze"),
                    InlineKeyboardButton("🏠 Menu", callback_data="back_main")
                ]])
            )

    # ── Asset type selected → ask symbol ──
    elif data.startswith("asset_"):
        hints = {
            "asset_crypto": ("Crypto", "BTC/USDT, ETH/USDT, SOL/USDT, BNB/USDT"),
            "asset_forex":  ("Forex",  "EURUSD=X, GBPUSD=X, USDJPY=X, XAUUSD=X"),
            "asset_us":     ("Saham US", "AAPL, TSLA, NVDA, MSFT, AMZN"),
            "asset_idx":    ("Saham IDX", "BBCA.JK, TLKM.JK, BMRI.JK, GOTO.JK"),
        }
        name, example = hints[data]
        ctx.user_data["asset_type"] = data
        await query.edit_message_text(
            f"📝 *{name}*\n\nKetik simbol aset yang ingin dianalisa:\n\n"
            f"💡 Contoh: `{example}`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ Kembali", callback_data="menu_analyze")
            ]])
        )
        ctx.user_data["waiting_symbol"] = True

    # ── Quick symbol ──
    elif data.startswith("quick_"):
        symbol = data[6:]
        await query.edit_message_text(
            f"⏱️ Pilih *Timeframe* untuk `{symbol}`:",
            parse_mode="Markdown",
            reply_markup=timeframe_keyboard(symbol)
        )

    # ── Change TF ──
    elif data.startswith("changetf_"):
        symbol = data[9:]
        await query.edit_message_text(
            f"⏱️ Pilih *Timeframe* untuk `{symbol}`:",
            parse_mode="Markdown",
            reply_markup=timeframe_keyboard(symbol)
        )

    # ── Timeframe selected → RUN ANALYSIS ──
    elif data.startswith("tf_"):
        parts = data.split("_", 2)
        symbol = parts[1]
        tf     = parts[2]
        await run_analysis(query, ctx, symbol, tf)

    # ── Re-analyze ──
    elif data.startswith("reanalyze_"):
        _, symbol, tf = data.split("_", 2)
        await run_analysis(query, ctx, symbol, tf)

    # ── Detail indicators ──
    elif data.startswith("detail_"):
        _, symbol, tf = data.split("_", 2)
        cached = ctx.user_data.get("last_indicators")
        if cached:
            txt = format_detail_indicators(cached, symbol, tf)
            await query.edit_message_text(txt, parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("◀️ Kembali", callback_data=f"reanalyze_{symbol}_{tf}"),
                    InlineKeyboardButton("🏠 Menu", callback_data="back_main")
                ]]))
        else:
            await run_analysis(query, ctx, symbol, tf)

    # ── Set alert ──
    elif data.startswith("setalert_"):
        symbol = data[9:]
        ctx.user_data["alert_symbol"] = symbol
        ctx.user_data["waiting_alert"] = True
        await query.edit_message_text(
            f"🔔 *Set Alert — {symbol}*\n\n"
            "Ketik harga target alert kamu:\n"
            "💡 Contoh: `67500` atau `0.45`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("❌ Batal", callback_data="back_main")
            ]])
        )

    elif data.startswith("delalert_"):
        key = data[9:]
        ctx.bot_data.get("alerts", {}).pop(key, None)
        await query.edit_message_text(
            "✅ Alert berhasil dihapus.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")
            ]])
        )

    elif data.startswith("share_"):
        _, symbol, tf = data.split("_", 2)
        cached_text = ctx.user_data.get("last_analysis_text", "")
        if cached_text:
            share_text = f"📊 *Analisa TA Pro Bot*\n\n{cached_text}\n\n_Powered by TA Pro Bot_"
            await query.message.reply_text(share_text, parse_mode="Markdown")
        else:
            await query.answer("Tidak ada analisa untuk dibagikan.", show_alert=True)


# ── Core Analysis Runner ─────────────────────────────────────
async def run_analysis(query, ctx, symbol: str, tf: str):
    msg = await query.edit_message_text(
        f"⏳ *Menganalisa {symbol} TF {tf}...*\n\n"
        "🔄 Mengambil data market...\n"
        "📐 Menghitung indikator...\n"
        "🧠 AI sedang menganalisa...\n\n"
        "_Harap tunggu 5-15 detik_",
        parse_mode="Markdown"
    )

    try:
        result = await asyncio.get_event_loop().run_in_executor(
            None, analyzer.full_analysis, symbol, tf
        )

        if "error" in result:
            await query.edit_message_text(
                f"❌ *Gagal menganalisa {symbol}*\n\n"
                f"Alasan: {result['error']}\n\n"
                "Pastikan simbol benar dan coba lagi.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Coba Lagi", callback_data=f"tf_{symbol}_{tf}")],
                    [InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")]
                ])
            )
            return

        # Cache for history & detail
        ctx.user_data.setdefault("history", []).append({
            "symbol": symbol, "tf": tf,
            "signal": result.get("signal", "N/A")
        })
        ctx.user_data["last_indicators"] = result.get("indicators", {})
        
        text = format_analysis_result(result, symbol, tf)
        ctx.user_data["last_analysis_text"] = text

        await query.edit_message_text(
            text, parse_mode="Markdown",
            reply_markup=result_keyboard(symbol, tf),
            disable_web_page_preview=True
        )

    except Exception as e:
        logger.error(f"Analysis error: {e}")
        await query.edit_message_text(
            f"❌ Terjadi error. Coba beberapa saat lagi.\n`{str(e)[:100]}`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")
            ]])
        )


# ── Format Hasil Analisa ─────────────────────────────────────
def format_analysis_result(r: dict, symbol: str, tf: str) -> str:
    ind = r.get("indicators", {})
    ai  = r.get("ai_analysis", {})
    
    signal = r.get("signal", "NEUTRAL")
    signal_emoji = {"BUY": "🟢", "SELL": "🔴", "NEUTRAL": "🟡"}.get(signal, "⚪")
    strength = r.get("strength", "—")
    
    price     = ind.get("price", 0)
    price_fmt = f"{price:,.4f}" if price < 10 else f"{price:,.2f}"

    rsi   = ind.get("rsi", 0)
    macd  = ind.get("macd", 0)
    macd_s= ind.get("macd_signal", 0)
    bb_u  = ind.get("bb_upper", 0)
    bb_l  = ind.get("bb_lower", 0)
    bb_m  = ind.get("bb_mid", 0)
    ema20 = ind.get("ema20", 0)
    ema50 = ind.get("ema50", 0)
    ema200= ind.get("ema200", 0)
    adx   = ind.get("adx", 0)
    stoch_k=ind.get("stoch_k", 0)
    vol_ratio=ind.get("vol_ratio", 1.0)

    tp1   = ai.get("tp1", 0)
    tp2   = ai.get("tp2", 0)
    tp3   = ai.get("tp3", 0)
    sl    = ai.get("sl", 0)
    rr    = ai.get("risk_reward", 0)
    entry = ai.get("entry_zone", "—")
    trend = ai.get("trend", "—")
    
    def fmt(v):
        return f"{v:,.4f}" if v < 10 else f"{v:,.2f}"

    rsi_status = "Overbought ⚠️" if rsi > 70 else ("Oversold ⚠️" if rsi < 30 else "Normal ✅")
    macd_cross = "Bullish 🟢" if macd > macd_s else "Bearish 🔴"
    ema_trend  = "Bullish 🟢" if ema20 > ema50 else "Bearish 🔴"
    adx_str    = "Kuat 💪" if adx > 25 else "Lemah 😴"
    vol_str    = f"{'Tinggi 🔥' if vol_ratio > 1.5 else 'Normal ✅'} ({vol_ratio:.1f}x avg)"

    narrative = ai.get("narrative", "Analisa AI tidak tersedia.")
    recommendation = ai.get("recommendation", "")
    pattern = ai.get("pattern", "")
    support = ai.get("support", 0)
    resistance = ai.get("resistance", 0)

    text = (
        f"📊 *{symbol}* | TF: `{tf}` | {signal_emoji} *{signal}*\n"
        f"{'─' * 30}\n\n"

        f"💰 *Harga:* `{price_fmt}`\n"
        f"📈 *Trend:* {trend}\n"
        f"💪 *Kekuatan Sinyal:* {strength}\n\n"

        f"━━━ 📐 INDIKATOR ━━━\n"
        f"• RSI (14): `{rsi:.1f}` — {rsi_status}\n"
        f"• MACD: `{macd:.4f}` — {macd_cross}\n"
        f"• Stoch %K: `{stoch_k:.1f}`\n"
        f"• ADX: `{adx:.1f}` — Trend {adx_str}\n"
        f"• Volume: {vol_str}\n\n"

        f"━━━ 📏 EMA ━━━\n"
        f"• EMA 20: `{fmt(ema20)}`\n"
        f"• EMA 50: `{fmt(ema50)}`\n"
        f"• EMA 200: `{fmt(ema200)}`\n"
        f"• Posisi: {ema_trend}\n\n"

        f"━━━ 📉 BOLLINGER BANDS ━━━\n"
        f"• Upper: `{fmt(bb_u)}`\n"
        f"• Middle: `{fmt(bb_m)}`\n"
        f"• Lower: `{fmt(bb_l)}`\n\n"
    )

    if pattern:
        text += f"━━━ 🕯️ POLA CANDLESTICK ━━━\n{pattern}\n\n"

    if support and resistance:
        text += (
            f"━━━ 🗺️ SUPPORT & RESISTANCE ━━━\n"
            f"• Support: `{fmt(support)}`\n"
            f"• Resistance: `{fmt(resistance)}`\n\n"
        )

    text += (
        f"━━━ 🎯 MANAJEMEN POSISI ━━━\n"
        f"• Entry Zone: `{entry}`\n"
        f"• 🟢 TP 1: `{fmt(tp1)}`\n"
        f"• 🟢 TP 2: `{fmt(tp2)}`\n"
        f"• 🟢 TP 3: `{fmt(tp3)}`\n"
        f"• 🔴 Stop Loss: `{fmt(sl)}`\n"
        f"• ⚖️ Risk/Reward: `1:{rr:.1f}`\n\n"

        f"━━━ 🧠 ANALISA AI ━━━\n"
        f"{narrative}\n\n"
    )

    if recommendation:
        text += f"✅ *Rekomendasi:* {recommendation}\n\n"

    text += "_⚠️ Bukan saran investasi. DYOR & gunakan manajemen risiko._"
    return text


def format_detail_indicators(ind: dict, symbol: str, tf: str) -> str:
    def fmt(v):
        if not v: return "N/A"
        return f"{v:,.4f}" if v < 10 else f"{v:,.2f}"
    return (
        f"📋 *Detail Indikator — {symbol} TF {tf}*\n"
        f"{'─'*28}\n\n"
        f"*Momentum:*\n"
        f"• RSI (14): `{ind.get('rsi',0):.2f}`\n"
        f"• Stoch K: `{ind.get('stoch_k',0):.2f}`\n"
        f"• Stoch D: `{ind.get('stoch_d',0):.2f}`\n"
        f"• Williams %R: `{ind.get('williams_r',0):.2f}`\n\n"
        f"*Trend:*\n"
        f"• MACD: `{ind.get('macd',0):.5f}`\n"
        f"• MACD Signal: `{ind.get('macd_signal',0):.5f}`\n"
        f"• MACD Hist: `{ind.get('macd_hist',0):.5f}`\n"
        f"• ADX: `{ind.get('adx',0):.2f}`\n"
        f"• +DI: `{ind.get('di_plus',0):.2f}`\n"
        f"• -DI: `{ind.get('di_minus',0):.2f}`\n\n"
        f"*Moving Average:*\n"
        f"• EMA 9: `{fmt(ind.get('ema9'))}`\n"
        f"• EMA 20: `{fmt(ind.get('ema20'))}`\n"
        f"• EMA 50: `{fmt(ind.get('ema50'))}`\n"
        f"• EMA 100: `{fmt(ind.get('ema100'))}`\n"
        f"• EMA 200: `{fmt(ind.get('ema200'))}`\n"
        f"• SMA 20: `{fmt(ind.get('sma20'))}`\n\n"
        f"*Volatility:*\n"
        f"• BB Upper: `{fmt(ind.get('bb_upper'))}`\n"
        f"• BB Mid: `{fmt(ind.get('bb_mid'))}`\n"
        f"• BB Lower: `{fmt(ind.get('bb_lower'))}`\n"
        f"• ATR (14): `{fmt(ind.get('atr'))}`\n\n"
        f"*Volume:*\n"
        f"• Volume: `{ind.get('volume',0):,.0f}`\n"
        f"• Vol Ratio: `{ind.get('vol_ratio',1):.2f}x`\n"
    )


# ── Message Handler (ketik simbol / alert price) ─────────────
async def text_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().upper()

    # Alert price input
    if ctx.user_data.get("waiting_alert"):
        ctx.user_data.pop("waiting_alert")
        symbol = ctx.user_data.get("alert_symbol", "")
        try:
            price = float(text.replace(",", ""))
            key = f"{update.effective_user.id}_{symbol}"
            ctx.bot_data.setdefault("alerts", {})[key] = {
                "user_id": update.effective_user.id,
                "symbol": symbol,
                "price": price,
                "chat_id": update.effective_chat.id,
            }
            await update.message.reply_text(
                f"✅ *Alert berhasil disimpan!*\n\n"
                f"• Aset: `{symbol}`\n"
                f"• Target: `{price:,.4f}`\n\n"
                "Kamu akan dapat notifikasi saat harga mencapai target.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🏠 Menu Utama", callback_data="back_main")
                ]])
            )
        except ValueError:
            await update.message.reply_text(
                "❌ Harga tidak valid. Masukkan angka, contoh: `67500`",
                parse_mode="Markdown"
            )
        return

    # Symbol input
    if ctx.user_data.get("waiting_symbol"):
        ctx.user_data.pop("waiting_symbol")
        symbol = text
        await update.message.reply_text(
            f"⏱️ Pilih *Timeframe* untuk `{symbol}`:",
            parse_mode="Markdown",
            reply_markup=timeframe_keyboard(symbol)
        )
        return

    # Fallback
    await update.message.reply_text(
        "👋 Gunakan menu di bawah:",
        reply_markup=main_menu_keyboard()
    )


# ── Alert Checker (background job) ──────────────────────────
async def check_alerts(ctx: ContextTypes.DEFAULT_TYPE):
    alerts = ctx.bot_data.get("alerts", {})
    if not alerts:
        return
    to_delete = []
    for key, alert in alerts.items():
        try:
            data = await asyncio.get_event_loop().run_in_executor(
                None, analyzer.get_current_price, alert["symbol"]
            )
            if data is None:
                continue
            current = data["price"]
            target  = alert["price"]
            hit = False
            if target > current * 0.995:
                hit = abs(current - target) / target < 0.005
            if hit:
                await ctx.bot.send_message(
                    chat_id=alert["chat_id"],
                    text=f"🔔 *Alert Triggered!*\n\n"
                         f"• Aset: `{alert['symbol']}`\n"
                         f"• Target: `{target:,.4f}`\n"
                         f"• Harga Sekarang: `{current:,.4f}`\n\n"
                         "Alert ini sudah dihapus otomatis.",
                    parse_mode="Markdown"
                )
                to_delete.append(key)
        except Exception as e:
            logger.warning(f"Alert check error: {e}")
    for k in to_delete:
        alerts.pop(k, None)


# ── Main ─────────────────────────────────────────────────────
def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN tidak ditemukan di .env!")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    # Alert checker tiap 60 detik
    app.job_queue.run_repeating(check_alerts, interval=60, first=10)

    app.run_polling(allowed_updates=Update.ALL_TYPES)
    logger.info("✅ TA Pro Bot berjalan!")


if __name__ == "__main__":
    main()
