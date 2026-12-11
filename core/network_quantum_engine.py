import numpy as np
import pandas as pd
from typing import Dict, List


class NetworkAndQuantumEngine:
    """Systemic Risk Contagion Graph (MST + Spectral Centrality) & Quantum-Inspired QUBO Portfolio Solver."""

    def __init__(self, price_df: pd.DataFrame, risk_free_rate: float = 0.042):
        self.prices = price_df.dropna()
        self.tickers = list(self.prices.columns)
        self.rf = risk_free_rate
        self.log_returns = np.log(self.prices / self.prices.shift(1)).dropna()
        self.corr = self.log_returns.corr().values
        self.cov = (self.log_returns.cov() * 252.0).values
        self.mu = (self.log_returns.mean() * 252.0).values

    def build_systemic_contagion_network(self, shock_ticker: str, shock_pct: float = -0.25) -> Dict:
        """Builds a Minimum Spanning Tree + Threshold Correlation Graph & simulates systemic shock cascade."""
        n = len(self.tickers)
        dist_mat = np.sqrt(np.clip(2.0 * (1.0 - self.corr), 0.0, 4.0))

        # Kruskal's Minimum Spanning Tree (MST)
        edges = []
        for i in range(n):
            for j in range(i + 1, n):
                edges.append((dist_mat[i, j], i, j, self.corr[i, j]))
        edges.sort(key=lambda x: x[0])

        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        mst_edges = []
        extra_edges = []
        for d, u, v, c_val in edges:
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[ru] = rv
                mst_edges.append((u, v, c_val, True))
            elif c_val > 0.55:
                extra_edges.append((u, v, c_val, False))

        all_edges = mst_edges + extra_edges

        # Spectral Graph Layout using Graph Laplacian Eigenvectors
        adj = np.clip(self.corr, 0.0, 1.0)
        np.fill_diagonal(adj, 0.0)
        deg = np.diag(adj.sum(axis=1))
        laplacian = deg - adj
        eigvals, eigvecs = np.linalg.eigh(laplacian)

        if n >= 3:
            coords = eigvecs[:, 1:3]
        else:
            angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
            coords = np.column_stack([np.cos(angles), np.sin(angles)])

        # Normalize coordinates to [-1, 1]
        max_abs = np.max(np.abs(coords)) + 1e-8
        coords = coords / max_abs

        # Eigenvector Centrality via Power Iteration
        cent = np.ones(n) / n
        for _ in range(50):
            cent = adj @ cent
            norm_c = np.linalg.norm(cent)
            if norm_c > 0:
                cent /= norm_c
        cent = cent / (cent.sum() + 1e-8)

        # Systemic Contagion Cascade Simulation from Shock Origin
        origin_idx = self.tickers.index(shock_ticker) if shock_ticker in self.tickers else 0
        vol_vec = np.sqrt(np.diag(self.cov))
        origin_vol = max(vol_vec[origin_idx], 1e-4)

        induced_losses = np.zeros(n)
        for i in range(n):
            if i == origin_idx:
                induced_losses[i] = shock_pct
            else:
                beta_ij = self.corr[origin_idx, i] * (vol_vec[i] / origin_vol)
                induced_losses[i] = np.clip(shock_pct * beta_ij * 0.85, -0.90, 0.25)

        node_df = pd.DataFrame({
            "Ticker": self.tickers,
            "X": coords[:, 0],
            "Y": coords[:, 1],
            "Systemic Centrality": cent,
            "Annual Volatility": vol_vec,
            "Contagion Shock Impact": induced_losses,
        }).sort_values("Systemic Centrality", ascending=False)

        return {
            "node_df": node_df,
            "coords": coords,
            "edges": all_edges,
            "avg_portfolio_loss": float(np.mean(induced_losses)),
        }

    def solve_quantum_qubo_portfolio(
        self,
        target_k: int = 4,
        risk_aversion: float = 0.65,
        n_steps: int = 1200,
        trotter_slices: int = 8
    ) -> Dict:
        """Simulated Quantum Annealing (Transverse-Field Ising Solver) for Discrete Cardinality Portfolio Selection."""
        n = len(self.tickers)
        target_k = min(max(target_k, 1), n)
        rng = np.random.default_rng(42)

        # Construct QUBO Matrix Q: minimize risk_aversion * (x^T Sigma x) - (1 - risk_aversion) * (mu^T x) + P * (sum(x) - K)^2
        penalty = 2.5 * max(float(np.max(np.diag(self.cov))), 0.25)
        Q = risk_aversion * (self.cov / (target_k ** 2))
        for i in range(n):
            Q[i, i] += -(1.0 - risk_aversion) * (self.mu[i] / target_k) + penalty * (1.0 - 2.0 * target_k)
            for j in range(i + 1, n):
                Q[i, j] += penalty
                Q[j, i] += penalty

        def energy(x_vec: np.ndarray) -> float:
            return float(x_vec @ Q @ x_vec)

        # Initialize Trotter replicas with exact cardinality K
        replicas = np.zeros((trotter_slices, n), dtype=float)
        for m in range(trotter_slices):
            chosen = rng.choice(n, size=target_k, replace=False)
            replicas[m, chosen] = 1.0

        best_x = replicas[0].copy()
        best_e = energy(best_x)
        energy_trace = []

        for step in range(n_steps):
            progress = step / max(n_steps - 1, 1)
            temp = 0.5 * ((0.005 / 0.5) ** progress)
            gamma_tunnel = 1.8 * (1.0 - progress) + 0.02
            j_perp = -0.5 * temp * np.log(np.tanh(gamma_tunnel / (trotter_slices * temp) + 1e-8) + 1e-8)

            for m in range(trotter_slices):
                # Swap one active asset with one inactive asset to preserve cardinality K
                ones = np.where(replicas[m] == 1.0)[0]
                zeros = np.where(replicas[m] == 0.0)[0]
                if len(ones) == 0 or len(zeros) == 0:
                    continue

                i_off = rng.choice(ones)
                i_on = rng.choice(zeros)

                cand = replicas[m].copy()
                cand[i_off] = 0.0
                cand[i_on] = 1.0

                d_e_classical = (energy(cand) - energy(replicas[m])) / trotter_slices

                # Quantum transverse coupling between adjacent Trotter slices
                m_prev = (m - 1) % trotter_slices
                m_next = (m + 1) % trotter_slices
                spin_old = 2.0 * replicas[m] - 1.0
                spin_new = 2.0 * cand - 1.0
                neighbor_spin = (2.0 * replicas[m_prev] - 1.0) + (2.0 * replicas[m_next] - 1.0)
                d_e_quantum = -j_perp * np.sum((spin_new - spin_old) * neighbor_spin)

                total_de = d_e_classical + d_e_quantum
                if total_de < 0 or rng.random() < np.exp(-total_de / max(temp, 1e-6)):
                    replicas[m] = cand
                    e_curr = energy(cand)
                    if e_curr < best_e:
                        best_e = e_curr
                        best_x = cand.copy()

            energy_trace.append(best_e)

        selected_idx = np.where(best_x == 1.0)[0]
        selected_tickers = [self.tickers[i] for i in selected_idx]

        # Equal-weight metrics of quantum-selected subset vs full universe
        w_sub = np.zeros(n)
        w_sub[selected_idx] = 1.0 / len(selected_idx)
        sub_ret = float(w_sub @ self.mu)
        sub_vol = float(np.sqrt(w_sub @ self.cov @ w_sub))
        sub_sharpe = (sub_ret - self.rf) / sub_vol if sub_vol > 0 else 0.0

        w_all = np.ones(n) / n
        all_ret = float(w_all @ self.mu)
        all_vol = float(np.sqrt(w_all @ self.cov @ w_all))
        all_sharpe = (all_ret - self.rf) / all_vol if all_vol > 0 else 0.0

        return {
            "selected_tickers": selected_tickers,
            "hamiltonian_energy": best_e,
            "energy_trace": np.array(energy_trace),
            "quantum_subset_ret": sub_ret,
            "quantum_subset_vol": sub_vol,
            "quantum_subset_sharpe": sub_sharpe,
            "benchmark_all_sharpe": all_sharpe,
        }