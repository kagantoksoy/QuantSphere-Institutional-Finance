import numpy as np
import pandas as pd
from scipy.stats import norm, skew, kurtosis
from typing import Dict


class StochasticRiskEngine:
    """Stochastic simulation (GBM & Merton Jump-Diffusion), Tail Risk (VaR/CVaR), and Stress Testing."""

    def __init__(self, close_series: pd.Series):
        self.prices = close_series.dropna()
        self.log_returns = np.log(self.prices / self.prices.shift(1)).dropna()

    def compute_ewma_volatility(self, decay: float = 0.94) -> float:
        sq_ret = self.log_returns.values ** 2
        weights = np.array([(1 - decay) * (decay ** i) for i in range(len(sq_ret) - 1, -1, -1)])
        weights /= weights.sum()
        ewma_var = np.sum(weights * sq_ret)
        return float(np.sqrt(ewma_var * 252))

    def run_monte_carlo(
        self,
        horizon_days: int = 252,
        n_sims: int = 2000,
        model_type: str = "Merton Jump-Diffusion",
        jump_intensity: float = 2.0,
        jump_mean: float = -0.04,
        jump_vol: float = 0.08,
        seed: int = 42
    ) -> Dict:
        rng = np.random.default_rng(seed)
        S0 = float(self.prices.iloc[-1])
        recent_ret = self.log_returns.tail(504)

        mu_daily = float(recent_ret.mean())
        sigma_daily = float(recent_ret.std())
        dt = 1.0 / 252.0
        mu_ann = mu_daily * 252.0
        sigma_ann = sigma_daily * np.sqrt(252.0)

        Z = rng.standard_normal((horizon_days, n_sims))

        if model_type == "Merton Jump-Diffusion":
            kappa = np.exp(jump_mean + 0.5 * jump_vol**2) - 1.0
            drift = (mu_ann - 0.5 * sigma_ann**2 - jump_intensity * kappa) * dt
            diffusion = sigma_ann * np.sqrt(dt) * Z

            N_jumps = rng.poisson(jump_intensity * dt, (horizon_days, n_sims))
            J_sizes = rng.normal(jump_mean, jump_vol, (horizon_days, n_sims)) * N_jumps
            step_log_ret = drift + diffusion + J_sizes
        else:
            drift = (mu_ann - 0.5 * sigma_ann**2) * dt
            diffusion = sigma_ann * np.sqrt(dt) * Z
            step_log_ret = drift + diffusion

        log_paths = np.vstack([np.zeros((1, n_sims)), np.cumsum(step_log_ret, axis=0)])
        price_paths = S0 * np.exp(log_paths)

        terminal_prices = price_paths[-1, :]
        terminal_returns = (terminal_prices - S0) / S0

        return {
            "S0": S0,
            "paths": price_paths,
            "terminal_prices": terminal_prices,
            "terminal_returns": terminal_returns,
            "mean_terminal": float(np.mean(terminal_prices)),
            "median_terminal": float(np.median(terminal_prices)),
            "ann_vol": sigma_ann,
            "ewma_vol": self.compute_ewma_volatility(),
        }

    def compute_tail_risk_metrics(self, terminal_returns: np.ndarray, confidence_pct: int = 99) -> Dict:
        alpha = 1.0 - (confidence_pct / 100.0)

        # 1. Monte Carlo Empirical VaR & CVaR
        mc_var = float(np.percentile(terminal_returns, alpha * 100.0))
        mc_cvar = float(terminal_returns[terminal_returns <= mc_var].mean())

        # 2. Parametric Normal & Cornish-Fisher Adjusted VaR (accounts for skewness & fat tails)
        mu_p = float(np.mean(terminal_returns))
        sd_p = float(np.std(terminal_returns))
        s = float(skew(terminal_returns))
        k = float(kurtosis(terminal_returns))  # excess kurtosis

        z = norm.ppf(alpha)
        z_cf = (
            z
            + (1.0 / 6.0) * (z**2 - 1.0) * s
            + (1.0 / 24.0) * (z**3 - 3.0 * z) * k
            - (1.0 / 36.0) * (2.0 * z**3 - 5.0 * z) * (s**2)
        )

        normal_var = mu_p + z * sd_p
        cf_var = mu_p + z_cf * sd_p

        return {
            "mc_var": mc_var,
            "mc_cvar": mc_cvar,
            "normal_var": float(normal_var),
            "cornish_fisher_var": float(cf_var),
            "skewness": s,
            "excess_kurtosis": k,
        }

    def run_stress_tests(self, notional_exposure: float = 100000.0) -> pd.DataFrame:
        ann_vol = float(self.log_returns.tail(252).std() * np.sqrt(252))
        vol_multiplier = max(ann_vol / 0.22, 0.65)

        scenarios = [
            ("2008 Global Financial Crisis (Lehman Shock)", -0.38 * vol_multiplier, "+185% Volatility Spike"),
            ("2020 COVID-19 Liquidity Crash (30-Day)", -0.29 * vol_multiplier, "+210% Volatility Spike"),
            ("2022 Aggressive Rate Hike & Inflation Shock", -0.21 * vol_multiplier, "+65% Volatility Spike"),
            ("Sovereign / Credit Contagion Event", -0.16 * vol_multiplier, "+90% Volatility Spike"),
        ]

        rows = []
        for name, shock_pct, regime in scenarios:
            clamped_shock = max(shock_pct, -0.85)
            pnl_impact = notional_exposure * clamped_shock
            rows.append({
                "Macro Stress Scenario": name,
                "Volatility Regime": regime,
                "Estimated Shock (%)": clamped_shock * 100.0,
                "Portfolio P&L Impact ($)": pnl_impact,
                "Post-Shock Valuation ($)": notional_exposure + pnl_impact,
            })

        return pd.DataFrame(rows)