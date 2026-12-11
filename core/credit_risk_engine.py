import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.stats import norm
from typing import Dict
from core.data_loader import MarketDataLoader


class MertonCreditRiskEngine:
    """Structural Credit Risk Engine based on the Merton (1974) Option-Theoretic Model."""

    def __init__(self, bundle: Dict, risk_free_rate: float = 0.042, horizon_years: float = 1.0):
        self.info = bundle["info"]
        self.bs = bundle["balance_sheet"]
        self.hist = bundle["history"]
        self.rf = risk_free_rate
        self.T = horizon_years
        self.loader = MarketDataLoader

    @staticmethod
    def _map_pd_to_rating(pd_pct: float) -> str:
        if pd_pct < 0.03:
            return "AAA / AA (Prime Investment Grade)"
        elif pd_pct < 0.15:
            return "A (Upper Medium Grade)"
        elif pd_pct < 0.60:
            return "BBB (Lower Medium Grade)"
        elif pd_pct < 2.50:
            return "BB (Non-Investment Speculative)"
        elif pd_pct < 8.00:
            return "B (Highly Speculative)"
        else:
            return "CCC - D (Substantial Default Risk)"

    def solve_merton_model(self) -> Dict:
        equity_val = float(self.info.get("marketCap", 0) or 0)
        if equity_val <= 0 or self.hist.empty:
            return {}

        log_ret = np.log(self.hist["Close"] / self.hist["Close"].shift(1)).dropna()
        sigma_E = float(log_ret.tail(252).std() * np.sqrt(252))
        mu_E = float(log_ret.tail(252).mean() * 252)

        short_debt = self.loader.get_statement_value(
            self.bs, ["Current Debt", "Current Debt And Capital Lease Obligation", "Short Long Term Debt"], 0
        )
        long_debt = self.loader.get_statement_value(
            self.bs, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"], 0
        )

        # Moody's KMV Default Point convention: Short-Term Debt + 0.5 * Long-Term Debt
        default_barrier = short_debt + 0.5 * long_debt
        if default_barrier <= 0:
            total_liab = self.loader.get_statement_value(
                self.bs, ["Total Liabilities Net Minority Interest", "Total Liab"], 0
            )
            default_barrier = total_liab * 0.5

        if default_barrier <= 0 or sigma_E <= 0:
            return {}

        r = self.rf
        T = self.T

        def residuals(params: np.ndarray) -> np.ndarray:
            V, sigma_V = params
            d1 = (np.log(V / default_barrier) + (r + 0.5 * sigma_V**2) * T) / (sigma_V * np.sqrt(T))
            d2 = d1 - sigma_V * np.sqrt(T)

            eq1 = (V * norm.cdf(d1) - default_barrier * np.exp(-r * T) * norm.cdf(d2) - equity_val) / equity_val
            eq2 = ((V / equity_val) * norm.cdf(d1) * sigma_V - sigma_E) / sigma_E
            return np.array([eq1, eq2])

        x0 = np.array([equity_val + default_barrier, sigma_E * (equity_val / (equity_val + default_barrier))])
        res = least_squares(residuals, x0, bounds=([equity_val * 0.5, 1e-4], [np.inf, 5.0]), xtol=1e-10, ftol=1e-10)

        V_0, sigma_V = float(res.x[0]), float(res.x[1])

        # Risk-neutral d1, d2
        d1_rn = (np.log(V_0 / default_barrier) + (r + 0.5 * sigma_V**2) * T) / (sigma_V * np.sqrt(T))
        d2_rn = d1_rn - sigma_V * np.sqrt(T)
        rn_pd_pct = float(norm.cdf(-d2_rn) * 100.0)

        # Physical (Real-world drift) Distance to Default & PD
        mu_A = max(mu_E * (equity_val / V_0), r)
        dd_physical = (np.log(V_0 / default_barrier) + (mu_A - 0.5 * sigma_V**2) * T) / (sigma_V * np.sqrt(T))
        physical_pd_pct = float(norm.cdf(-dd_physical) * 100.0)

        # Implied risky debt value and credit spread (bps)
        risky_debt_val = V_0 - equity_val
        if risky_debt_val > 0:
            implied_yield = -np.log(risky_debt_val / default_barrier) / T
            credit_spread_bps = max((implied_yield - r) * 10000.0, 0.0)
        else:
            credit_spread_bps = 0.0

        # Terminal Asset Value PDF curve for visualization
        expected_v_T = V_0 * np.exp((mu_A - 0.5 * sigma_V**2) * T)
        std_log_v = sigma_V * np.sqrt(T)
        v_grid = np.linspace(
            max(default_barrier * 0.4, V_0 * np.exp(-3.5 * std_log_v)),
            V_0 * np.exp(3.0 * std_log_v),
            300
        )
        pdf_vals = (1.0 / (v_grid * std_log_v * np.sqrt(2 * np.pi))) * np.exp(
            -((np.log(v_grid / V_0) - (mu_A - 0.5 * sigma_V**2) * T) ** 2) / (2 * std_log_v**2)
        )

        return {
            "equity_value": equity_val,
            "default_barrier": default_barrier,
            "implied_asset_value": V_0,
            "implied_asset_vol": sigma_V,
            "equity_vol": sigma_E,
            "distance_to_default": float(dd_physical),
            "physical_pd_pct": physical_pd_pct,
            "risk_neutral_pd_pct": rn_pd_pct,
            "credit_spread_bps": float(credit_spread_bps),
            "synthetic_rating": self._map_pd_to_rating(physical_pd_pct),
            "v_grid": v_grid,
            "pdf_vals": pdf_vals,
        }