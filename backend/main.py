from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import MetaTrader5 as mt5
from datetime import datetime, timezone

app = FastAPI(
    title="AURIX MARKET INTELLIGENCE",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

SYMBOL = "XAUUSD.s"

TIMEFRAMES = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
}


def connect_mt5():
    if not mt5.initialize():
        raise HTTPException(
            status_code=503,
            detail=f"Connexion MT5 impossible : {mt5.last_error()}"
        )


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "application": "AURIX MARKET INTELLIGENCE",
        "time": datetime.now(timezone.utc).isoformat()
    }


@app.get("/api/market/overview")
def market_overview(limit: int = Query(default=100, ge=10, le=500)):
    try:
        connect_mt5()

        if not mt5.symbol_select(SYMBOL, True):
            raise HTTPException(
                status_code=503,
                detail=f"Symbole {SYMBOL} indisponible"
            )

        info = mt5.symbol_info(SYMBOL)
        tick = mt5.symbol_info_tick(SYMBOL)

        if info is None or tick is None:
            raise HTTPException(
                status_code=503,
                detail=f"Données de marché indisponibles : {mt5.last_error()}"
            )

        candles = {}

        for name, timeframe in TIMEFRAMES.items():
            rates = mt5.copy_rates_from_pos(
                SYMBOL,
                timeframe,
                0,
                limit
            )

            if rates is None or len(rates) == 0:
                candles[name] = []
                continue

            candles[name] = [
                {
                    "time": int(candle["time"]),
                    "open": float(candle["open"]),
                    "high": float(candle["high"]),
                    "low": float(candle["low"]),
                    "close": float(candle["close"]),
                    "tick_volume": int(candle["tick_volume"]),
                    "spread": int(candle["spread"]),
                }
                for candle in rates
            ]

        return {
            "symbol": SYMBOL,
            "description": info.description,
            "digits": info.digits,
            "point": info.point,
            "contract_size": info.trade_contract_size,
            "bid": tick.bid,
            "ask": tick.ask,
            "spread": round(tick.ask - tick.bid, info.digits),
            "last_tick_time": int(tick.time),
            "timeframes": candles,
            "server_time": datetime.now(timezone.utc).isoformat()
        }

    finally:
        mt5.shutdown()


@app.get("/api/intelligence/analyze")
def intelligence_analyze(timeframe: str = Query(default="M5", pattern="^(M1|M5|M15|H1|H4)$")):
    """Deterministic technical snapshot. This is not an LLM and does not execute orders."""
    import numpy as np

    try:
        connect_mt5()
        if not mt5.symbol_select(SYMBOL, True):
            raise HTTPException(status_code=503, detail=f"Symbole {SYMBOL} indisponible")
        tf = TIMEFRAMES[timeframe]
        rates = mt5.copy_rates_from_pos(SYMBOL, tf, 0, 250)
        if rates is None or len(rates) < 60:
            raise HTTPException(status_code=503, detail="Historique insuffisant pour une analyse fiable")
        closes = np.asarray([float(x["close"]) for x in rates], dtype=float)
        highs = np.asarray([float(x["high"]) for x in rates], dtype=float)
        lows = np.asarray([float(x["low"]) for x in rates], dtype=float)
        def ema(values, period):
            alpha = 2.0 / (period + 1.0)
            result = float(values[0])
            for value in values[1:]:
                result = alpha * float(value) + (1 - alpha) * result
            return result
        delta = np.diff(closes)
        gains = np.where(delta > 0, delta, 0.0)
        losses = np.where(delta < 0, -delta, 0.0)
        avg_gain = float(np.mean(gains[-14:]))
        avg_loss = float(np.mean(losses[-14:]))
        rsi = 100.0 if avg_loss == 0 else 100.0 - (100.0 / (1.0 + avg_gain / avg_loss))
        prev = np.asarray([float(x["close"]) for x in rates[:-1]])
        tr = np.maximum(highs[1:] - lows[1:], np.maximum(np.abs(highs[1:] - prev[-len(highs[1:]):]), np.abs(lows[1:] - prev[-len(lows[1:]):])))
        atr = float(np.mean(tr[-14:]))
        e20, e50 = ema(closes[-100:], 20), ema(closes[-150:], 50)
        trend = "HAUSSIÈRE" if e20 > e50 and closes[-1] > e20 else "BAISSIÈRE" if e20 < e50 and closes[-1] < e20 else "NEUTRE / MIXTE"
        score_buy = 0
        score_sell = 0
        score_buy += 25 if e20 > e50 else 0
        score_sell += 25 if e20 < e50 else 0
        score_buy += 20 if closes[-1] > e20 else 0
        score_sell += 20 if closes[-1] < e20 else 0
        score_buy += 15 if 52 <= rsi <= 68 else 0
        score_sell += 15 if 32 <= rsi <= 48 else 0
        momentum = float(closes[-1] - closes[-6])
        score_buy += 15 if momentum > 0 else 0
        score_sell += 15 if momentum < 0 else 0
        score_buy += 10 if closes[-1] > closes[-2] else 0
        score_sell += 10 if closes[-1] < closes[-2] else 0
        score_buy += 15 if 45 <= rsi <= 70 else 0
        score_sell += 15 if 30 <= rsi <= 55 else 0
        score = max(score_buy, score_sell)
        direction = "BUY" if score_buy >= 65 and score_buy > score_sell + 10 else "SELL" if score_sell >= 65 and score_sell > score_buy + 10 else "NEUTRAL"
        support, resistance = float(np.min(lows[-30:])), float(np.max(highs[-30:]))
        rationale = [f"Structure {trend.lower()} sur {timeframe}.", f"RSI 14 à {rsi:.1f} ; momentum récent {'positif' if momentum > 0 else 'négatif' if momentum < 0 else 'neutre'}.", f"EMA20 {'au-dessus' if e20 > e50 else 'en dessous' if e20 < e50 else 'proche'} de l'EMA50."]
        agents = {
            "SPOTTER": {"status": "SCANNING", "detail": "Surveillance des variations et de la volatilité"},
            "EDGE": {"status": "CALCULATED", "detail": f"EMA / RSI / ATR calculés en {timeframe}"},
            "PRIOR": {"status": "LIMITED", "detail": "Contexte macro non connecté dans cette version"},
            "KELLY": {"status": "GUARDING", "detail": "Aucun ordre ; risque d'exécution désactivé"},
            "TAKER": {"status": "NEUTRAL" if direction == "NEUTRAL" else "CANDIDATE", "detail": f"Biais {direction} — score technique {score}/100"},
            "CLOSER": {"status": "MONITORING", "detail": "Surveillance du prix, sans position réelle"},
        }
        return {"symbol": SYMBOL, "timeframe": timeframe, "direction": direction, "score": int(score), "trend": trend, "rsi": round(rsi, 2), "ema20": round(e20, 2), "ema50": round(e50, 2), "atr": round(atr, 2), "support": round(support, 2), "resistance": round(resistance, 2), "rationale": rationale, "agents": agents, "data_quality": f"{len(rates)} bougies MT5", "execution_enabled": False, "note": "Score technique indicatif, non assimilable à une probabilité de gain."}
    finally:
        mt5.shutdown()
