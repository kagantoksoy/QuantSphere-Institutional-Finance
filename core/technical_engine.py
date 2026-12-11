import pandas as pd
from typing import Dict


class TechnicalConfluenceEngine:
    """Candlestick OHLCV, Bollinger Bands, EMA Ribbon, Fibonacci Retracements, ATR & Technical Score."""

    def __init__(self, hist_df: pd.DataFrame):
        self.hist = hist_df.copy()

    def analyze_technicals(self) -> Dict:
        df = self.hist.tail(260).copy()
        if df.empty or len(df) < 50:
            return {}

        close = df["Close"]
        high = df["High"]
        low = df["Low"]

        ema20 = close.ewm(span=20, adjust=False).mean()
        ema50 = close.ewm(span=50, adjust=False).mean()
        ema200 = close.ewm(span=200, adjust=False).mean()

        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        bb_upper = sma20 + 2.0 * std20
        bb_lower = sma20 - 2.0 * std20

        # RSI 14
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / (loss + 1e-8)
        rsi14 = 100.0 - (100.0 / (1.0 + rs))

        # ATR 14
        tr = pd.concat(
            [
                high - low,
                (high - close.shift(1)).abs(),
                (low - close.shift(1)).abs(),
            ],
            axis=1,
        ).max(axis=1)
        atr14 = float(tr.rolling(14).mean().iloc[-1])

        # 6-Month Fibonacci Retracement Levels
        win_126 = df.tail(126)
        swing_high = float(win_126["High"].max())
        swing_low = float(win_126["Low"].min())
        diff = swing_high - swing_low
        fib_levels = {
            "0.0% High": round(swing_high, 2),
            "23.6% Fib": round(swing_high - 0.236 * diff, 2),
            "38.2% Fib": round(swing_high - 0.382 * diff, 2),
            "50.0% Mid": round(swing_high - 0.500 * diff, 2),
            "61.8% Golden": round(swing_high - 0.618 * diff, 2),
            "100.0% Low": round(swing_low, 2),
        }

        spot = float(close.iloc[-1])
        e20 = float(ema20.iloc[-1])
        e50 = float(ema50.iloc[-1])
        e200 = float(ema200.iloc[-1])
        curr_rsi = float(rsi14.iloc[-1])

        # Multi-Factor Technical Confluence Score [-100 .. +100]
        score = 0
        score += 25 if spot > e20 else -25
        score += 25 if spot > e50 else -25
        score += 25 if spot > e200 else -25
        if curr_rsi > 70:
            score -= 15
        elif curr_rsi < 30:
            score += 15
        elif curr_rsi >= 52:
            score += 15
        else:
            score -= 15

        if score >= 35:
            regime_label = {"en": "STRONG UPTREND", "de": "STARKER AUFWÄRTSTREND"}
        elif score <= -35:
            regime_label = {"en": "STRONG DOWNTREND", "de": "STARKER ABWÄRTSTREND"}
        else:
            regime_label = {"en": "SIDEWAYS / CONSOLIDATION", "de": "SEITWÄRTS / KONSOLIDIERUNG"}

        tail_140 = df.tail(140)
        dates_140 = [d.strftime("%Y-%m-%d") for d in tail_140.index]

        return {
            "spot": spot,
            "ema20": e20,
            "ema50": e50,
            "ema200": e200,
            "rsi14": curr_rsi,
            "atr14": atr14,
            "atr_pct": (atr14 / spot) * 100.0 if spot > 0 else 0.0,
            "technical_score": score,
            "trend_label": regime_label,
            "support_1": round(swing_high - 0.618 * diff, 2),
            "resistance_1": round(swing_high, 2),
            "fib_levels": fib_levels,
            "ohlc": {
                "dates": dates_140,
                "open": tail_140["Open"].tolist(),
                "high": tail_140["High"].tolist(),
                "low": tail_140["Low"].tolist(),
                "close": tail_140["Close"].tolist(),
                "volume": tail_140["Volume"].tolist(),
                "ema20": ema20.tail(140).tolist(),
                "ema50": ema50.tail(140).tolist(),
                "bb_upper": bb_upper.tail(140).tolist(),
                "bb_lower": bb_lower.tail(140).tolist(),
            },
        }