import numpy as np
import pandas as pd
from scipy.optimize import minimize
from typing import Dict, List


class PortfolioOptimizationEngine:
    """Institutional Multi-Asset Portfolio Optimization (Markowitz & Risk Parity) & CAPM Analytics."""

    def __init__(self, price_df: pd.DataFrame, risk_free_rate: float = 0.042):
        self.prices = price_df.dropna()
        self.tickers = list(self.prices.columns)
        self.rf = risk_free_rate
        self.log_returns = np.log(self.prices / self.prices.shift(1)).dropna()
        self.mean_returns = self.log_returns.mean() * 252.0
        self.cov_matrix = self.log_returns.cov() * 252.0
        self.corr_matrix = self.log_returns.corr()

    def _portfolio_performance(self, weights: np.ndarray) -> np.ndarray:
        ret = float(np.sum(self.mean_returns.values * weights))
        vol = float(np.sqrt(np.dot(weights.T, np.dot(self.cov_matrix.values, weights))))
        sharpe = (ret - self.rf) / vol if vol > 0 else 0.0
        return np.array([ret, vol, sharpe])

    def _risk_contributions(self, weights: np.ndarray) -> np.ndarray:
        cov = self.cov_matrix.values
        port_vol = np.sqrt(np.dot(weights.T, np.dot(cov, weights)))
        marginal_contrib = np.dot(cov, weights) / port_vol
        risk_contrib = weights * marginal_contrib
        return risk_contrib / np.sum(risk_contrib)

    def optimize_all_portfolios(self, n_frontier_sims: int = 3500) -> Dict:
        n = len(self.tickers)
        init_w = np.ones(n) / n
        bounds = tuple((0.0, 1.0) for _ in range(n))
        sum_constraint = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

        # 1. Tangency Portfolio (Max Sharpe Ratio)
        res_sharpe = minimize(
            lambda w: -self._portfolio_performance(w)[2],
            init_w,
            method="SLSQP",
            bounds=bounds,
            constraints=sum_constraint,
        )
        w_sharpe = res_sharpe.x
        perf_sharpe = self._portfolio_performance(w_sharpe)

        # 2. Global Minimum Variance (GMV)
        res_gmv = minimize(
            lambda w: self._portfolio_performance(w)[1],
            init_w,
            method="SLSQP",
            bounds=bounds,
            constraints=sum_constraint,
        )
        w_gmv = res_gmv.x
        perf_gmv = self._portfolio_performance(w_gmv)

        # 3. Equal Risk Contribution (Risk Parity)
        cov = self.cov_matrix.values

        def erc_objective(w: np.ndarray) -> float:
            port_var = np.dot(w.T, np.dot(cov, w))
            sigma_p = np.sqrt(port_var)
            rc = w * np.dot(cov, w) / sigma_p
            target_rc = sigma_p / n
            return float(np.sum((rc - target_rc) ** 2))

        res_erc = minimize(
            erc_objective,
            init_w,
            method="SLSQP",
            bounds=tuple((1e-4, 1.0) for _ in range(n)),
            constraints=sum_constraint,
        )
        w_erc = res_erc.x
        perf_erc = self._portfolio_performance(w_erc)

        # 4. Monte Carlo Efficient Frontier Cloud
        rng = np.random.default_rng(42)
        rand_w = rng.random((n_frontier_sims, n))
        rand_w /= rand_w.sum(axis=1, keepdims=True)

        sim_metrics = np.array([self._portfolio_performance(w) for w in rand_w])

        weights_df = pd.DataFrame({
            "Asset": self.tickers,
            "Max Sharpe Weight": w_sharpe,
            "Min Variance Weight": w_gmv,
            "Risk Parity Weight": w_erc,
            "Risk Parity Risk Contrib": self._risk_contributions(w_erc),
            "Max Sharpe Risk Contrib": self._risk_contributions(w_sharpe),
        })

        return {
            "weights_df": weights_df,
            "corr_matrix": self.corr_matrix,
            "sim_metrics": sim_metrics,
            "sharpe_stats": {"ret": perf_sharpe[0], "vol": perf_sharpe[1], "sr": perf_sharpe[2]},
            "gmv_stats": {"ret": perf_gmv[0], "vol": perf_gmv[1], "sr": perf_gmv[2]},
            "erc_stats": {"ret": perf_erc[0], "vol": perf_erc[1], "sr": perf_erc[2]},
        }

    def compute_capm_metrics(self, benchmark_prices: pd.Series) -> pd.DataFrame:
        bench_ret = np.log(benchmark_prices / benchmark_prices.shift(1)).dropna()
        aligned = self.log_returns.join(bench_ret.rename("BENCH"), how="inner").dropna()
        if aligned.empty:
            return pd.DataFrame()

        b_series = aligned["BENCH"]
        b_var = float(b_series.var() * 252.0)
        b_ann_ret = float(b_series.mean() * 252.0)

        rows = []
        for t in self.tickers:
            a_series = aligned[t]
            cov_ab = float(a_series.cov(b_series) * 252.0)
            beta = cov_ab / b_var if b_var > 0 else 1.0
            ann_ret = float(a_series.mean() * 252.0)
            ann_vol = float(a_series.std() * np.sqrt(252.0))
            alpha = ann_ret - (self.rf + beta * (b_ann_ret - self.rf))
            treynor = (ann_ret - self.rf) / beta if abs(beta) > 1e-4 else np.nan
            rows.append({
                "Asset": t,
                "Annual Return": ann_ret,
                "Annual Volatility": ann_vol,
                "CAPM Beta": beta,
                "Jensen Alpha": alpha,
                "Treynor Ratio": treynor,
            })

        return pd.DataFrame(rows)