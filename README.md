# QuantSphere — Institutional Equity Valuation & Quantitative Risk Intelligence

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Bilingual](https://img.shields.io/badge/Language-EN%20%7C%20DE-blue)

A Python-based institutional equity valuation, corporate financial health (Altman Z-Score, Piotroski F-Score, Beneish M-Score, DuPont ROE), and quantitative risk intelligence platform with **English / German (EN / DE)** interface support, FastAPI web backend (`server.py`, `app.py`), and Windows desktop launcher integration (`desktop_app.py`, `Launch_QuantSphere.bat`).

---

## Key Analytical Modules

1. **Forensic Accounting & DCF Valuation (`core/fundamental_engine.py`)**
   * 5-year Free Cash Flow (FCF) projection and WACC vs. terminal growth sensitivity matrix.
   * **Altman Z-Score** (distress risk), **Piotroski F-Score** (9-point fundamental strength), **Beneish M-Score** (earnings manipulation detection), and 5-step **DuPont ROE** decomposition.
2. **Merton Structural Credit Risk (`core/credit_risk_engine.py`)**
   * Models corporate equity as a call option on firm assets (Merton, 1974) using non-linear least-squares optimization (`scipy.optimize.least_squares`) to estimate implied asset value ($V_0$), asset volatility ($\sigma_A$), Distance-to-Default (DD), 1-year Probability of Default (PD), and a synthetic credit rating.
3. **Stochastic Jump-Diffusion & Tail Risk (`core/stochastic_engine.py`)**
   * Geometric Brownian Motion (GBM) and Merton Jump-Diffusion Monte Carlo simulations, EWMA volatility ($\lambda = 0.94$), Historical/Monte Carlo VaR, Conditional VaR (Expected Shortfall), Cornish-Fisher VaR, and macro crisis stress tests.
4. **Derivatives & Implied Volatility Surface (`core/derivatives_engine.py`)**
   * Black-Scholes analytical pricing and Greeks ($\Delta, \Gamma, \nu, \Theta, \rho$), root-solved implied volatility surfaces (`brentq`), and Monte Carlo pricing for Arithmetic Asian and Down-and-Out Barrier options.
5. **Portfolio Optimization & CAPM (`core/portfolio_engine.py`)**
   * Mean-variance efficient frontier simulation, Maximum Sharpe Ratio, Global Minimum Variance (GMV), Equal Risk Contribution (Risk Parity), and CAPM Beta/Alpha analytics.
6. **Algorithmic Backtesting & Forecasting (`core/quant_strategy_engine.py`)**
   * Dual SMA, RSI Mean-Reversion, and MACD strategy backtesting net of transaction costs (bps), paired with L2 Ridge regression price projections.
7. **Multi-Factor Global Equity Screener (`core/universe_screener.py`)**
   * Cross-market screening across DAX 40, MDAX, EURO STOXX 50, NASDAQ 100, and S&P 500 universes.
8. **Quantum QUBO & Systemic Contagion Network (`core/network_quantum_engine.py`)**
   * Combinatorial QUBO/Ising portfolio subset selection and Minimum Spanning Tree (MST) shock propagation modeling.
9. **Market Regimes & News NLP (`core/nlp_regime_engine.py`)**
   * Gaussian Expectation-Maximization (EM) volatility regime classification and headline sentiment scoring.
10. **Order Flow & Liquidity Ladder (`core/orderflow_engine.py`)**
    * Buyer/seller volume delta proxies, Relative Volume (RVOL), Money Flow Index (MFI 14), Volume Point of Control (POC), and liquidity ladder analytics.
11. **Technical Confluence & Fibonacci (`core/technical_engine.py`)**
    * Multi-pane OHLC candlestick charts with EMA 20/50 ribbons, Bollinger Bands, ATR (14), RSI (14), and Fibonacci retracement levels.
12. **Global Macro Radar & Bulletins (`core/macro_engine.py`)**
    * Global benchmark tracking, macro factor betas, and bilingual (**EN / DE**) central bank & market bulletins.

---

## Repository Structure

```text
QuantSphere-Institutional-Finance/
├── core/                         # Quantitative, valuation, risk & data engines
│   ├── credit_risk_engine.py
│   ├── data_loader.py
│   ├── derivatives_engine.py
│   ├── fundamental_engine.py
│   ├── macro_engine.py
│   ├── network_quantum_engine.py
│   ├── nlp_regime_engine.py
│   ├── orderflow_engine.py
│   ├── portfolio_engine.py
│   ├── quant_strategy_engine.py
│   ├── stochastic_engine.py
│   ├── technical_engine.py
│   ├── ui_theme.py
│   ├── universe_screener.py
│   └── verdict_engine.py
├── ui/                           # Interactive frontend assets
│   ├── index.html
│   ├── app.js
│   ├── charts.js
│   ├── i18n.js
│   ├── styles.css
│   └── quantsphere.ico
├── .streamlit/                   # Streamlit configuration
│   └── config.toml
├── server.py                     # FastAPI REST API & static file server
├── app.py                        # Application entry point
├── desktop_app.py                # Desktop window wrapper
├── install_desktop_app.py        # Windows desktop shortcut installer
├── icon_builder.py               # Application icon generator
├── Launch_QuantSphere.bat        # Windows one-click desktop launcher
├── Launch_Quant_Terminal.bat     # Windows terminal server launcher
├── launch_quant.bat              # Quick startup script
├── requirements.txt              # Python package dependencies
├── LICENSE                       # MIT License
└── README.md                     # Project documentation
```

---

## Open-Source Libraries & External Data Sources

### Backend & Quantitative Engines (Python)
* **[FastAPI](https://fastapi.tiangolo.com/) & [Uvicorn](https://www.uvicorn.org/)**: REST API endpoints and local web server hosting.
* **[Pydantic](https://docs.pydantic.dev/)**: Request/response data validation and schema serialization.
* **[NumPy](https://numpy.org/) & [Pandas](https://pandas.pydata.org/)**: Vectorized numerical computing, return/covariance matrices, and financial statement parsing.
* **[SciPy](https://scipy.org/)**: Non-linear least squares (`scipy.optimize.least_squares`), root finding (`scipy.optimize.brentq`), and statistical distributions (`scipy.stats.norm`).
* **[yfinance](https://github.com/ranaroussi/yfinance) & Yahoo Finance Search API**: Historical OHLCV market prices, corporate financial statements (`balance_sheet`, `income_stmt`, `cashflow`), metadata, and ticker autocomplete.

### Frontend
* **[Tailwind CSS](https://tailwindcss.com/) (CDN)** & **[Plotly.js](https://plotly.com/javascript/) (CDN)**: Responsive dark-mode UI layout and interactive 2D/3D financial visualizations.
* **[Google Fonts](https://fonts.google.com/) (`Inter` & `JetBrains Mono`)**: UI and tabular numeric typography.

---

## Estimated, Synthetic & Heuristic Data Disclosure

This software is developed for quantitative research, financial education, and portfolio demonstration purposes. Not all displayed metrics represent raw institutional exchange feeds; several outputs rely on **model estimates, statistical proxies, synthetic mappings, or fallback defaults**:

* **Market & Statement Fallbacks**: Data fetched via `yfinance` may be cached in memory with TTL or fall back to default/empty values (`0`, `N/A`), static ticker watchlists, or default parameters (such as a `0.042` / `4.20%` risk-free rate) when upstream fields are missing or unreachable.
* **DCF & Forensic Metrics**: Multi-year cash flow projections, WACC sensitivity tables, and accounting scores (Altman Z, Piotroski F, Beneish M, DuPont) are deterministic calculations based on available statement items and configurable assumptions—not investment advice or official audit opinions.
* **Merton Credit Risk & Synthetic Rating**: Implied asset values, Distance-to-Default (DD), and 1-year Probability of Default (PD) are numerically estimated from market equity, historical log-return volatility, and balance-sheet debt. The displayed **Synthetic Credit Rating** (`AAA/AA` through `CCC-D`) is a rule-based threshold mapping, not an official rating from S&P, Moody's, or Fitch.
* **Stochastic & Derivatives Outputs**: Simulated price trajectories, VaR/CVaR/Cornish-Fisher estimates, 3D implied volatility surfaces, and exotic option valuations are **model-generated simulations and numerical approximations**.
* **Quantum QUBO, Order Flow, NLP & Macro Bulletins**:
  * *Quantum QUBO / Network* runs classical combinatorial/heuristic optimization rather than quantum hardware.
  * *Order Flow & Liquidity Ladder* metrics (buyer/seller delta, VPVR, POC) are **OHLCV-derived statistical proxies**, not Level-2 exchange order book (LOB) tick depth.
  * *AI Regimes & News NLP* apply statistical EM clustering and lexicon/rule-based scoring on public headlines.
  * *Macro Bulletins* provide curated analytical commentary rather than live central bank wire feeds.

*Nothing in this repository constitutes investment, financial, legal, or tax advice.*

---

## Installation & Local Usage

```bash
# 1. Clone the repository
git clone https://github.com/kagantoksoy/QuantSphere-Institutional-Finance.git
cd QuantSphere-Institutional-Finance

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Run the FastAPI server
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

Then open `http://127.0.0.1:8000` in your browser, or double-click `Launch_QuantSphere.bat` on Windows.

---

## License

This project is licensed under the [MIT License](LICENSE).