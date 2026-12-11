import re
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.stats import norm
from typing import Dict, List


class AIRegimeAndSentimentEngine:
    """3-State Gaussian Mixture Market Regime Detector (EM Algorithm) & Institutional News NLP Engine."""

    POSITIVE_LEXICON = {
        "surge", "beat", "outperform", "upgrade", "growth", "record", "profit", "strong",
        "bullish", "rally", "breakthrough", "innovation", "dividend", "buyback", "expand",
        "expansion", "soar", "gain", "optimistic", "exceed", "momentum", "leadership", "wins"
    }
    NEGATIVE_LEXICON = {
        "drop", "plunge", "miss", "downgrade", "loss", "weak", "bearish", "crash", "lawsuit",
        "investigation", "recall", "debt", "default", "bankruptcy", "slump", "decline", "cut",
        "warning", "risk", "inflation", "recession", "selloff", "fraud", "layoff", "layoffs", "fine"
    }
    NEGATORS = {"not", "no", "never", "neither", "without", "unlikely", "fails"}

    def __init__(self, ticker: str, close_series: pd.Series):
        self.ticker = ticker
        self.prices = close_series.dropna()
        self.returns = np.log(self.prices / self.prices.shift(1)).dropna()

    def detect_market_regimes_em(self, n_states: int = 3, max_iter: int = 60) -> Dict:
        """Fits a 3-State Gaussian Mixture Model via Expectation-Maximization to classify volatility regimes."""
        r = self.returns.values
        n = len(r)
        if n < 60:
            return {}

        # Initialize parameters across low, medium, and high volatility regimes
        overall_mu = float(np.mean(r))
        overall_sd = float(np.std(r))
        means = np.array([overall_mu + 0.3 * overall_sd, overall_mu, overall_mu - 0.5 * overall_sd])
        stds = np.array([overall_sd * 0.55, overall_sd * 1.0, overall_sd * 1.85])
        weights = np.array([0.45, 0.35, 0.20])

        gamma = np.zeros((n, n_states))

        for _ in range(max_iter):
            # E-Step
            for k in range(n_states):
                gamma[:, k] = weights[k] * norm.pdf(r, loc=means[k], scale=max(stds[k], 1e-5))
            row_sums = gamma.sum(axis=1, keepdims=True) + 1e-12
            gamma /= row_sums

            # M-Step
            nk = gamma.sum(axis=0) + 1e-8
            weights = nk / n
            means = (gamma.T @ r) / nk
            for k in range(n_states):
                var_k = np.sum(gamma[:, k] * ((r - means[k]) ** 2)) / nk[k]
                stds[k] = np.sqrt(max(var_k, 1e-8))

        # Sort states ascending by annualized volatility: 0=Low-Vol Bull, 1=Transition, 2=Crisis
        order = np.argsort(stds)
        means = means[order]
        stds = stds[order]
        weights = weights[order]
        gamma = gamma[:, order]

        state_labels = [
            "Regime 0: Low-Vol Bullish Expansion",
            "Regime 1: Normal / Transitional Volatility",
            "Regime 2: High-Vol Tail / Stress Regime",
        ]
        assigned_states = np.argmax(gamma, axis=1)

        df_reg = pd.DataFrame({
            "Date": self.returns.index,
            "Price": self.prices.loc[self.returns.index].values,
            "Return": r,
            "State": assigned_states,
            "Prob_Bull": gamma[:, 0],
            "Prob_Trans": gamma[:, 1],
            "Prob_Crisis": gamma[:, 2],
        })

        summary_df = pd.DataFrame({
            "Market Regime": state_labels,
            "Stationary Weight": weights,
            "Annualized Drift": means * 252.0,
            "Annualized Volatility": stds * np.sqrt(252.0),
        })

        curr_probs = gamma[-1, :]
        curr_regime = state_labels[int(np.argmax(curr_probs))]

        return {
            "df_regimes": df_reg,
            "summary_df": summary_df,
            "current_regime": curr_regime,
            "current_probs": curr_probs,
        }

    def analyze_live_news_sentiment(self) -> Dict:
        """Fetches live Yahoo Finance headlines and applies financial lexicon + negation NLP scoring."""
        raw_news = []
        try:
            tk = yf.Ticker(self.ticker)
            raw_news = tk.news or []
        except Exception:
            raw_news = []

        parsed_items = []
        for item in raw_news[:20]:
            if not isinstance(item, dict):
                continue
            content = item.get("content", item)
            title = content.get("title") or item.get("title") or ""
            if not title:
                continue

            provider = content.get("provider", {})
            publisher = provider.get("displayName") if isinstance(provider, dict) else item.get("publisher", "Market Wire")

            canon = content.get("canonicalUrl", {})
            link = canon.get("url") if isinstance(canon, dict) else item.get("link", "#")

            tokens = re.findall(r"[a-zA-Z]+", title.lower())
            score = 0.0
            for idx, tok in enumerate(tokens):
                negated = any(tokens[max(0, idx - 2):idx][j] in self.NEGATORS for j in range(len(tokens[max(0, idx - 2):idx])))
                if tok in self.POSITIVE_LEXICON:
                    score += -1.0 if negated else 1.0
                elif tok in self.NEGATIVE_LEXICON:
                    score += 0.6 if negated else -1.0

            # Normalize headline sentiment to [-1, +1]
            norm_score = float(np.tanh(score / 1.8))
            if norm_score > 0.15:
                label = "BULLISH"
            elif norm_score < -0.15:
                label = "BEARISH"
            else:
                label = "NEUTRAL"

            parsed_items.append({
                "Title": title,
                "Publisher": publisher or "Financial Wire",
                "Link": link,
                "Sentiment Score": norm_score,
                "Signal": label,
            })

        if not parsed_items:
            return {"articles": [], "aggregate_score": 0.0, "bullish_pct": 0.0, "bearish_pct": 0.0}

        df_news = pd.DataFrame(parsed_items)
        agg_score = float(df_news["Sentiment Score"].mean())
        bull_pct = float((df_news["Signal"] == "BULLISH").mean() * 100.0)
        bear_pct = float((df_news["Signal"] == "BEARISH").mean() * 100.0)

        return {
            "articles": parsed_items,
            "df_news": df_news,
            "aggregate_score": agg_score,
            "bullish_pct": bull_pct,
            "bearish_pct": bear_pct,
        }