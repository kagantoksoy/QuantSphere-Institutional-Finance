import numpy as np
import yfinance as yf
from typing import Dict


class OrderFlowAndPositioningEngine:
    """Institutional Order Flow, Buy/Sell Volume Delta, VPVR Point of Control & Long/Short Positioning."""

    def __init__(self, bundle: Dict):
        self.ticker = bundle["ticker"]
        self.hist = bundle["history"].copy()
        self.info = bundle.get("info") or {}

    def analyze_order_flow(self) -> Dict:
        df = self.hist.tail(90).copy()
        if df.empty or len(df) < 15:
            return {}

        high = df["High"].values.astype(float)
        low = df["Low"].values.astype(float)
        close = df["Close"].values.astype(float)
        vol = df["Volume"].values.astype(float)

        # Close Location Value (CLV) splits bar volume into aggressive buyer vs seller flow
        spread = np.where((high - low) > 1e-8, high - low, 1.0)
        clv = np.where((high - low) > 1e-8, ((close - low) - (high - close)) / spread, 0.0)
        clv = np.clip(clv, -1.0, 1.0)

        buy_vol = vol * (0.5 * (1.0 + clv))
        sell_vol = vol * (0.5 * (1.0 - clv))
        net_delta = buy_vol - sell_vol
        cum_delta_20d = np.cumsum(net_delta[-20:])

        avg_vol_20 = float(np.mean(vol[-20:])) if len(vol) >= 20 else float(np.mean(vol))
        latest_vol = float(vol[-1])
        rvol = latest_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0

        # 14-Period Money Flow Index (MFI)
        tp = (high + low + close) / 3.0
        raw_mf = tp * vol
        pos_mf = np.where(np.diff(tp, prepend=tp[0]) > 0, raw_mf, 0.0)
        neg_mf = np.where(np.diff(tp, prepend=tp[0]) < 0, raw_mf, 0.0)
        pos_sum = float(np.sum(pos_mf[-14:]))
        neg_sum = float(np.sum(neg_mf[-14:])) + 1e-8
        mfr = pos_sum / neg_sum
        mfi_14 = float(100.0 - (100.0 / (1.0 + mfr)))

        # Volume-at-Price (VPVR) Histogram & Point of Control (POC)
        price_bins = np.linspace(float(np.min(low)), float(np.max(high)), 18)
        bin_centers = 0.5 * (price_bins[:-1] + price_bins[1:])
        bin_buy = np.zeros(len(bin_centers))
        bin_sell = np.zeros(len(bin_centers))

        idx_bins = np.clip(np.digitize(close, price_bins) - 1, 0, len(bin_centers) - 1)
        for i, b_idx in enumerate(idx_bins):
            bin_buy[b_idx] += buy_vol[i]
            bin_sell[b_idx] += sell_vol[i]

        total_bin_vol = bin_buy + bin_sell
        poc_price = float(bin_centers[int(np.argmax(total_bin_vol))])

        # Options Call/Put Volume & Short Interest Telemetry
        short_float = self.info.get("shortPercentOfFloat")
        short_ratio = self.info.get("shortRatio")
        call_vol_total = 0
        put_vol_total = 0
        try:
            tk = yf.Ticker(self.ticker)
            if tk.options:
                chain = tk.option_chain(tk.options[0])
                call_vol_total = int(chain.calls["volume"].fillna(0).sum())
                put_vol_total = int(chain.puts["volume"].fillna(0).sum())
        except Exception:
            pass

        # Composite Long vs. Short Positioning Score [18% .. 84%]
        buy_ratio_20d = float(np.sum(buy_vol[-20:]) / (np.sum(vol[-20:]) + 1e-8))
        opt_bull_bias = 0.5
        if (call_vol_total + put_vol_total) > 0:
            opt_bull_bias = call_vol_total / (call_vol_total + put_vol_total)

        long_pct = float(
            np.clip((0.45 * buy_ratio_20d + 0.35 * (mfi_14 / 100.0) + 0.20 * opt_bull_bias) * 100.0, 18.0, 84.0)
        )
        short_pct = round(100.0 - long_pct, 1)
        long_pct = round(long_pct, 1)

        if long_pct >= 56.0:
            tape_bias = {"en": "BUYER (LONG) DOMINANT", "de": "KÄUFER (LONG) DOMINANT"}
        elif long_pct <= 44.0:
            tape_bias = {"en": "SELLER (SHORT) DOMINANT", "de": "VERKÄUFER (SHORT) DOMINANT"}
        else:
            tape_bias = {"en": "BALANCED / NEUTRAL FLOW", "de": "AUSGEGLICHENER / NEUTRALER FLUSS"}

        dates_20 = [d.strftime("%Y-%m-%d") for d in df.index[-20:]]
        return {
            "latest_volume": latest_vol,
            "avg_volume_20d": avg_vol_20,
            "rvol": rvol,
            "mfi_14": mfi_14,
            "poc_price": poc_price,
            "spot_price": float(close[-1]),
            "long_pct": long_pct,
            "short_pct": short_pct,
            "tape_bias": tape_bias,
            "short_percent_float": float(short_float * 100.0) if isinstance(short_float, (int, float)) else None,
            "short_ratio_days": float(short_ratio) if isinstance(short_ratio, (int, float)) else None,
            "options_call_vol": call_vol_total,
            "options_put_vol": put_vol_total,
            "delta_series": {
                "dates": dates_20,
                "buy_vol": buy_vol[-20:].tolist(),
                "sell_vol": (-sell_vol[-20:]).tolist(),
                "cvd": cum_delta_20d.tolist(),
            },
            "vpvr": {
                "price_levels": [round(float(x), 2) for x in bin_centers],
                "buy_vol": bin_buy.tolist(),
                "sell_vol": bin_sell.tolist(),
            },
        }