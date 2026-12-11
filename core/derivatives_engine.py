import numpy as np
import pandas as pd
import yfinance as yf
from scipy.stats import norm
from scipy.optimize import brentq
from typing import Dict, Tuple


class DerivativesVolatilityEngine:
    """3D Implied Volatility Surface Builder, Analytical Greeks & Exotic Options Monte Carlo Pricer."""

    def __init__(self, ticker: str, spot_price: float, hist_vol: float, risk_free_rate: float = 0.042):
        self.ticker = ticker
        self.S = float(spot_price)
        self.hist_vol = max(float(hist_vol), 0.08)
        self.r = float(risk_free_rate)

    @staticmethod
    def black_scholes_price(S: float, K: float, T: float, r: float, sigma: float, option_type: str = "call") -> float:
        if T <= 1e-6 or sigma <= 1e-6:
            return max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0)
        d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        if option_type == "call":
            return float(S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2))
        return float(K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1))

    @classmethod
    def solve_implied_vol(cls, mkt_price: float, S: float, K: float, T: float, r: float) -> float:
        intrinsic = max(S - K * np.exp(-r * T), 0.0)
        if mkt_price <= intrinsic + 1e-4 or mkt_price >= S:
            return np.nan
        try:
            return float(
                brentq(
                    lambda sig: cls.black_scholes_price(S, K, T, r, sig, "call") - mkt_price,
                    1e-4,
                    4.5,
                    maxiter=80,
                )
            )
        except Exception:
            return np.nan

    def compute_all_greeks(self, K: float, T: float, sigma: float) -> Dict[str, float]:
        d1 = (np.log(self.S / K) + (self.r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        pdf_d1 = norm.pdf(d1)

        call_px = self.black_scholes_price(self.S, K, T, self.r, sigma, "call")
        put_px = self.black_scholes_price(self.S, K, T, self.r, sigma, "put")

        delta_call = float(norm.cdf(d1))
        delta_put = float(delta_call - 1.0)
        gamma = float(pdf_d1 / (self.S * sigma * np.sqrt(T)))
        vega = float((self.S * pdf_d1 * np.sqrt(T)) / 100.0)  # per 1% vol change
        theta_call = float(
            (-(self.S * pdf_d1 * sigma) / (2.0 * np.sqrt(T)) - self.r * K * np.exp(-self.r * T) * norm.cdf(d2)) / 365.0
        )
        rho_call = float((K * T * np.exp(-self.r * T) * norm.cdf(d2)) / 100.0)

        return {
            "Call Price": call_px,
            "Put Price": put_px,
            "Delta (Call)": delta_call,
            "Delta (Put)": delta_put,
            "Gamma": gamma,
            "Vega (1%)": vega,
            "Theta (Daily)": theta_call,
            "Rho (1%)": rho_call,
        }

    def build_volatility_surface(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, str]:
        """Builds a 3D Implied Volatility Surface from live option chains or SVI parametric calibration."""
        moneyness_grid = np.linspace(0.75, 1.25, 22)
        maturity_grid = np.array([0.08, 0.16, 0.25, 0.50, 0.75, 1.0, 1.5])

        try:
            tk = yf.Ticker(self.ticker)
            expirations = tk.options
            if expirations and len(expirations) >= 2:
                now = pd.Timestamp.now().normalize()
                records = []
                for exp_str in expirations[:6]:
                    T = max((pd.to_datetime(exp_str) - now).days / 365.0, 0.02)
                    chain = tk.option_chain(exp_str).calls
                    if chain.empty:
                        continue
                    chain = chain[(chain["strike"] >= self.S * 0.72) & (chain["strike"] <= self.S * 1.28)].copy()
                    for _, row in chain.iterrows():
                        k_val = float(row["strike"])
                        mid_px = float((row.get("bid", 0) + row.get("ask", 0)) / 2.0)
                        if mid_px <= 0:
                            mid_px = float(row.get("lastPrice", 0))
                        iv = self.solve_implied_vol(mid_px, self.S, k_val, T, self.r)
                        if np.isnan(iv):
                            iv = float(row.get("impliedVolatility", np.nan))
                        if 0.04 <= iv <= 2.5:
                            records.append((k_val / self.S, T, iv))

                if len(records) >= 15:
                    df_iv = pd.DataFrame(records, columns=["M", "T", "IV"])
                    maturities = np.sort(df_iv["T"].unique())
                    iv_matrix = np.zeros((len(maturities), len(moneyness_grid)))
                    for i, t_val in enumerate(maturities):
                        sub = df_iv[df_iv["T"] == t_val].sort_values("M")
                        iv_matrix[i, :] = np.interp(moneyness_grid, sub["M"].values, sub["IV"].values)
                    strikes = moneyness_grid * self.S
                    return strikes, maturities, iv_matrix * 100.0, "Live Market Option Chain IV Surface"
        except Exception:
            pass

        # Fallback: Gatheral SVI-inspired parametric Volatility Smile & Term Structure calibrated to realized vol
        M_mesh, T_mesh = np.meshgrid(moneyness_grid, maturity_grid)
        log_m = np.log(M_mesh)
        skew_term = -0.18 * log_m / np.sqrt(T_mesh + 0.15)
        smile_convexity = 0.42 * (log_m ** 2) / np.sqrt(T_mesh + 0.10)
        term_slope = 0.03 * np.log1p(T_mesh)
        iv_surf = np.clip(self.hist_vol + skew_term + smile_convexity + term_slope, 0.06, 2.0)

        return moneyness_grid * self.S, maturity_grid, iv_surf * 100.0, "SVI-Calibrated Parametric Volatility Surface"

    def price_exotic_options_mc(
        self,
        K: float,
        T: float,
        sigma: float,
        barrier_down: float,
        n_paths: int = 8000,
        n_steps: int = 126
    ) -> Dict[str, float]:
        """Prices European, Arithmetic Asian, and Down-and-Out Barrier Calls via Antithetic Monte Carlo."""
        rng = np.random.default_rng(42)
        dt = T / n_steps
        half_paths = n_paths // 2

        Z = rng.standard_normal((n_steps, half_paths))
        Z_full = np.concatenate([Z, -Z], axis=1)

        drift = (self.r - 0.5 * sigma**2) * dt
        diffusion = sigma * np.sqrt(dt) * Z_full
        log_paths = np.vstack([np.zeros((1, Z_full.shape[1])), np.cumsum(drift + diffusion, axis=0)])
        paths = self.S * np.exp(log_paths)

        disc = np.exp(-self.r * T)
        S_T = paths[-1, :]

        # 1. Vanilla European Call (MC vs Analytical)
        euro_payoff = np.maximum(S_T - K, 0.0)
        euro_mc = float(disc * np.mean(euro_payoff))
        euro_bs = self.black_scholes_price(self.S, K, T, self.r, sigma, "call")

        # 2. Arithmetic Asian Call (Path-Average Strike/Price)
        avg_price = np.mean(paths[1:, :], axis=0)
        asian_payoff = np.maximum(avg_price - K, 0.0)
        asian_mc = float(disc * np.mean(asian_payoff))

        # 3. Down-and-Out Barrier Call (Knocks out if path touches barrier_down)
        min_price = np.min(paths, axis=0)
        alive = (min_price > barrier_down).astype(float)
        barrier_payoff = np.maximum(S_T - K, 0.0) * alive
        barrier_mc = float(disc * np.mean(barrier_payoff))
        knockout_prob = float((1.0 - np.mean(alive)) * 100.0)

        return {
            "European Call (BS Analytical)": euro_bs,
            "European Call (MC Antithetic)": euro_mc,
            "Arithmetic Asian Call (MC)": asian_mc,
            "Down-and-Out Barrier Call (MC)": barrier_mc,
            "Barrier Knockout Probability (%)": knockout_prob,
        }