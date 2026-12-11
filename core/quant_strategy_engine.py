import numpy as np
import pandas as pd
from typing import Dict


class QuantStrategyEngine:
    """Algorithmic Trading Backtester with Transaction Costs & Ridge Regression Time-Series Forecaster."""

    def __init__(self, hist_df: pd.DataFrame, risk_free_rate: float = 0.042):
        self.df = hist_df[["Close"]].copy().dropna()
        self.rf = risk_free_rate

    def run_backtest(
        self,
        strategy_name: str = "Dual SMA Trend Following",
        fast_param: int = 50,
        slow_param: int = 200,
        tx_cost_bps: float = 10.0
    ) -> Dict:
        data = self.df.copy()

        if strategy_name == "Dual SMA Trend Following":
            data["Ind_Fast"] = data["Close"].rolling(fast_param).mean()
            data["Ind_Slow"] = data["Close"].rolling(slow_param).mean()
            data["Signal"] = np.where(data["Ind_Fast"] > data["Ind_Slow"], 1.0, 0.0)

        elif strategy_name == "RSI Mean-Reversion":
            delta = data["Close"].diff()
            gain = delta.clip(lower=0).rolling(fast_param).mean()
            loss = (-delta.clip(upper=0)).rolling(fast_param).mean()
            rs = gain / loss.replace(0, np.nan)
            data["RSI"] = 100.0 - (100.0 / (1.0 + rs))
            sig = np.zeros(len(data))
            pos = 0.0
            for i in range(len(data)):
                rsi_val = data["RSI"].iloc[i]
                if pd.notna(rsi_val):
                    if rsi_val < 30:
                        pos = 1.0
                    elif rsi_val > 70:
                        pos = 0.0
                sig[i] = pos
            data["Signal"] = sig

        else:  # MACD Momentum Crossover
            ema_fast = data["Close"].ewm(span=12, adjust=False).mean()
            ema_slow = data["Close"].ewm(span=26, adjust=False).mean()
            macd = ema_fast - ema_slow
            signal_line = macd.ewm(span=9, adjust=False).mean()
            data["Signal"] = np.where(macd > signal_line, 1.0, 0.0)

        data["Position"] = data["Signal"].shift(1).fillna(0.0)
        data["Trades"] = data["Position"].diff().abs().fillna(0.0)
        tx_cost = data["Trades"] * (tx_cost_bps / 10000.0)

        data["Market_Ret"] = data["Close"].pct_change().fillna(0.0)
        data["Strategy_Ret"] = (data["Position"] * data["Market_Ret"]) - tx_cost

        data["Cum_Market"] = (1.0 + data["Market_Ret"]).cumprod()
        data["Cum_Strategy"] = (1.0 + data["Strategy_Ret"]).cumprod()

        n_years = max(len(data) / 252.0, 0.1)
        tot_mkt = float(data["Cum_Market"].iloc[-1] - 1.0)
        tot_str = float(data["Cum_Strategy"].iloc[-1] - 1.0)
        cagr_str = float((data["Cum_Strategy"].iloc[-1] ** (1.0 / n_years)) - 1.0)

        ann_vol = float(data["Strategy_Ret"].std() * np.sqrt(252.0))
        downside_ret = data["Strategy_Ret"][data["Strategy_Ret"] < 0]
        downside_vol = float(downside_ret.std() * np.sqrt(252.0)) if len(downside_ret) > 1 else ann_vol

        sharpe = (cagr_str - self.rf) / ann_vol if ann_vol > 0 else 0.0
        sortino = (cagr_str - self.rf) / downside_vol if downside_vol > 0 else 0.0

        roll_max = data["Cum_Strategy"].cummax()
        dd_series = (data["Cum_Strategy"] - roll_max) / roll_max
        max_dd = float(dd_series.min())
        calmar = cagr_str / abs(max_dd) if abs(max_dd) > 1e-6 else 0.0

        active_days = data[data["Position"] > 0]
        win_rate = float((active_days["Strategy_Ret"] > 0).mean()) if len(active_days) > 0 else 0.0

        return {
            "df": data,
            "drawdown_series": dd_series,
            "total_market_ret": tot_mkt,
            "total_strategy_ret": tot_str,
            "cagr": cagr_str,
            "sharpe": sharpe,
            "sortino": sortino,
            "calmar": calmar,
            "max_drawdown": max_dd,
            "win_rate": win_rate,
            "total_trades": int(data["Trades"].sum()),
        }

    def forecast_ridge_regression(self, forecast_days: int = 30, alpha_reg: float = 5.0) -> Dict:
        """L2-Regularized Ridge Regression on technical momentum & volatility features."""
        df = self.df.copy()
        df["ret_1"] = df["Close"].pct_change(1)
        df["ret_5"] = df["Close"].pct_change(5)
        df["ret_20"] = df["Close"].pct_change(20)
        df["vol_20"] = df["ret_1"].rolling(20).std()
        df["mom_ratio"] = df["Close"] / df["Close"].rolling(20).mean() - 1.0
        df["target_next_ret"] = df["ret_1"].shift(-1)
        df.dropna(inplace=True)

        features = ["ret_1", "ret_5", "ret_20", "vol_20", "mom_ratio"]
        X = df[features].values
        y = df["target_next_ret"].values

        # Standardize features
        X_mean = X.mean(axis=0)
        X_std = X.std(axis=0) + 1e-8
        X_norm = (X - X_mean) / X_std
        X_design = np.column_stack([np.ones(len(X_norm)), X_norm])

        # Closed-form Ridge solution: (X^T X + alpha * I)^(-1) X^T y
        I = np.eye(X_design.shape[1])
        I[0, 0] = 0.0
        beta = np.linalg.solve(X_design.T @ X_design + alpha_reg * I, X_design.T @ y)

        in_sample_pred = X_design @ beta
        resid_std = float(np.std(y - in_sample_pred))

        # Iterative recursive multi-step forecast
        sim_prices = list(self.df["Close"].tail(30).values)
        forecast_prices = []
        upper_band = []
        lower_band = []

        for step in range(1, forecast_days + 1):
            p_arr = np.array(sim_prices)
            r1 = (p_arr[-1] / p_arr[-2]) - 1.0
            r5 = (p_arr[-1] / p_arr[-6]) - 1.0
            r20 = (p_arr[-1] / p_arr[-21]) - 1.0
            v20 = np.std(np.diff(p_arr[-21:]) / p_arr[-21:-1])
            mom = (p_arr[-1] / np.mean(p_arr[-20:])) - 1.0

            x_vec = np.array([r1, r5, r20, v20, mom])
            x_norm = (x_vec - X_mean) / X_std
            pred_r = float(np.dot(np.concatenate([[1.0], x_norm]), beta))
            pred_r = np.clip(pred_r, -0.05, 0.05)

            next_p = sim_prices[-1] * (1.0 + pred_r)
            sim_prices.append(next_p)
            forecast_prices.append(next_p)

            band_width = 1.96 * resid_std * np.sqrt(step) * next_p
            upper_band.append(next_p + band_width)
            lower_band.append(max(next_p - band_width, 0.0))

        last_date = self.df.index[-1]
        future_dates = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=forecast_days)

        return {
            "dates": future_dates,
            "forecast": np.array(forecast_prices),
            "upper_95": np.array(upper_band),
            "lower_95": np.array(lower_band),
            "residual_vol": resid_std,
        }