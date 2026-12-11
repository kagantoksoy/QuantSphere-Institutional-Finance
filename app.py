import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

from core.ui_theme import inject_futuristic_theme, style_quant_figure
from core.data_loader import MarketDataLoader
from core.fundamental_engine import FundamentalEngine
from core.credit_risk_engine import MertonCreditRiskEngine
from core.stochastic_engine import StochasticRiskEngine
from core.portfolio_engine import PortfolioOptimizationEngine
from core.quant_strategy_engine import QuantStrategyEngine
from core.universe_screener import GlobalUniverseScreener
from core.derivatives_engine import DerivativesVolatilityEngine
from core.network_quantum_engine import NetworkAndQuantumEngine
from core.nlp_regime_engine import AIRegimeAndSentimentEngine

st.set_page_config(page_title="NEXUS QUANT // Institutional Terminal", layout="wide")
inject_futuristic_theme()

# --- HERO HEADER BANNER ---
st.markdown(
    """
    <div class="quant-hero">
        <div class="quant-hero-badge">NEXUS QUANT ENGINE v3.0 // LIVE TELEMETRY</div>
        <h1 class="quant-hero-title">Institutional Quantitative Finance, Derivatives &amp; AI Risk Terminal</h1>
        <div class="quant-hero-sub">
            Forensic Accounting &amp; DCF &bull; Merton Structural Credit Risk &bull; Jump-Diffusion &amp; Tail Risk &bull;
            3D Volatility Surfaces &bull; Quantum-Inspired QUBO &bull; Systemic Contagion Networks &bull; EM Regime AI
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- SIDEBAR CONTROLS ---
st.sidebar.header("Terminal Command Center")
ticker_input = st.sidebar.text_input("Primary Equity Ticker", "AAPL").strip().upper()
st.sidebar.caption("Global Tickers: AAPL, NVDA, MSFT, TSLA, SAP.DE, ALV.DE, SIE.DE, RHM.DE")

live_rf = MarketDataLoader.fetch_live_risk_free_rate()
risk_free_rate = st.sidebar.number_input(
    "Risk-Free Rate (10Y Yield %)",
    min_value=0.0,
    max_value=15.0,
    value=round(live_rf * 100.0, 2),
    step=0.10,
) / 100.0

benchmark_ticker = st.sidebar.selectbox("CAPM Market Benchmark", ["^GSPC", "^GDAXI", "^NDX", "^STOXX50E"], index=0)

with st.spinner(f"Synchronizing live market & fundamental feeds for {ticker_input}..."):
    bundle = MarketDataLoader.fetch_company_bundle(ticker_input, period="5y")

if bundle["history"].empty:
    st.error(f"No market data found for '{ticker_input}'. Please verify the ticker symbol.")
    st.stop()

info = bundle["info"]
spot_price = float(bundle["history"]["Close"].iloc[-1])
hist_ann_vol = float(bundle["history"]["Close"].pct_change().dropna().tail(252).std() * np.sqrt(252))

# --- 9 INSTITUTIONAL NAVIGATION TABS ---
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs([
    "1. Forensic & DCF",
    "2. Merton Credit Risk",
    "3. Jump-Diffusion & VaR",
    "4. Portfolio & CAPM",
    "5. Algo & Ridge ML",
    "6. Global Screener (500+)",
    "7. 3D Vol Surface & Exotics",
    "8. Quantum QUBO & Network",
    "9. AI Regimes & News NLP",
])

# ==============================================================================
# TAB 1: FORENSIC ACCOUNTING, DUPONT & DCF VALUATION
# ==============================================================================
with tab1:
    st.subheader(f"{info.get('longName', ticker_input)} ({ticker_input}) — Corporate Health & Intrinsic Valuation")
    st.write(
        f"**Sector:** {info.get('sector', 'N/A')} | **Industry:** {info.get('industry', 'N/A')} | "
        f"**Country:** {info.get('country', 'N/A')} | **Market Cap:** {info.get('marketCap', 0):,}"
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    cr = info.get("currentRatio")
    roe = info.get("returnOnEquity")
    roa = info.get("returnOnAssets")
    de = info.get("debtToEquity")
    pe = info.get("trailingPE")

    m1.metric("Current Ratio", f"{cr:.2f}" if isinstance(cr, (int, float)) else "N/A")
    m2.metric("ROE", f"{roe*100:.2f}%" if isinstance(roe, (int, float)) else "N/A")
    m3.metric("ROA", f"{roa*100:.2f}%" if isinstance(roa, (int, float)) else "N/A")
    m4.metric("Debt / Equity", f"{de:.2f}" if isinstance(de, (int, float)) else "N/A")
    m5.metric("Trailing P/E", f"{pe:.2f}" if isinstance(pe, (int, float)) else "N/A")

    st.divider()
    fund_engine = FundamentalEngine(bundle, risk_free_rate=risk_free_rate)

    c_z, c_f, c_m = st.columns(3)
    with c_z:
        st.markdown("#### Altman Z-Score (Insolvency)")
        z_val, z_zone, z_df = fund_engine.compute_altman_z_score()
        if not np.isnan(z_val):
            st.metric("Z-Score", f"{z_val:.2f}", z_zone)
            st.dataframe(z_df.style.format({"Raw Ratio": "{:.3f}", "Weighted Contribution": "{:.3f}"}), hide_index=True)
        else:
            st.info("Insufficient balance sheet items for Altman Z-Score.")

    with c_f:
        st.markdown("#### Piotroski F-Score (Quality)")
        f_val, f_df = fund_engine.compute_piotroski_f_score()
        if f_val >= 0:
            st.metric("F-Score (0–9)", f"{f_val} / 9")
            st.dataframe(f_df[["Accounting Signal", "Points"]], hide_index=True, height=250)
        else:
            st.info("Multi-year statements unavailable for Piotroski F-Score.")

    with c_m:
        st.markdown("#### Beneish M-Score (Forensic Audit)")
        m_val, m_status = fund_engine.compute_beneish_m_score()
        if not np.isnan(m_val):
            st.metric("M-Score", f"{m_val:.2f}", m_status)
        else:
            st.info("Insufficient data for Beneish M-Score.")

        st.markdown("#### 5-Factor DuPont ROE Decomposition")
        dupont = fund_engine.compute_dupont_analysis()
        if dupont:
            dp_df = pd.DataFrame(list(dupont.items()), columns=["DuPont Factor", "Value"])
            st.dataframe(dp_df.style.format({"Value": "{:.3f}"}), hide_index=True)

    st.divider()
    st.markdown("### Automated 5-Year Discounted Cash Flow (DCF) Valuation")
    d_col1, d_col2, d_col3 = st.columns(3)
    fcf_g = d_col1.slider("Projected 5Y FCF Growth (%)", -5.0, 25.0, 8.0, 0.5) / 100.0
    term_g = d_col2.slider("Terminal Perpetuity Growth (%)", 0.5, 4.5, 2.5, 0.25) / 100.0
    erp_val = d_col3.slider("Equity Risk Premium (%)", 3.5, 8.0, 5.5, 0.25) / 100.0

    dcf_res = fund_engine.compute_dcf_valuation(fcf_growth=fcf_g, terminal_growth=term_g, erp=erp_val)
    if dcf_res:
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("Computed WACC", f"{dcf_res['wacc']*100:.2f}%")
        v2.metric("Current Market Price", f"{dcf_res['current_price']:.2f}")
        v3.metric("DCF Intrinsic Fair Value", f"{dcf_res['fair_value']:.2f}")
        v4.metric("Implied Upside / Margin of Safety", f"{dcf_res['upside_pct']:+.2f}%")

        st.markdown("**DCF Sensitivity Matrix (WACC vs. Terminal Growth Rate):**")
        st.dataframe(dcf_res["sensitivity_matrix"].style.format("{:.2f}"), use_container_width=True)
    else:
        st.info("DCF Valuation requires positive Free Cash Flow and valid share count.")

# ==============================================================================
# TAB 2: MERTON STRUCTURAL CREDIT RISK MODEL
# ==============================================================================
with tab2:
    st.subheader(f"Merton (1974) Structural Credit Risk & Default Probability — {ticker_input}")
    merton_engine = MertonCreditRiskEngine(bundle, risk_free_rate=risk_free_rate, horizon_years=1.0)
    m_res = merton_engine.solve_merton_model()

    if m_res:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Implied Asset Value (V₀)", f"{m_res['implied_asset_value']:,.0f}")
        k2.metric("Default Barrier (D)", f"{m_res['default_barrier']:,.0f}")
        k3.metric("Implied Asset Volatility (σᵥ)", f"{m_res['implied_asset_vol']*100:.2f}%")
        k4.metric("Distance to Default (DD)", f"{m_res['distance_to_default']:.2f} σ")

        k5, k6, k7 = st.columns(3)
        k5.metric("1-Yr Physical Default Prob (PD)", f"{m_res['physical_pd_pct']:.4f}%")
        k6.metric("Implied Credit Spread", f"{m_res['credit_spread_bps']:.1f} bps")
        k7.metric("Synthetic Credit Rating", m_res["synthetic_rating"])

        fig_merton = go.Figure()
        fig_merton.add_trace(go.Scatter(
            x=m_res["v_grid"], y=m_res["pdf_vals"],
            mode="lines", fill="tozeroy",
            line=dict(color="#00F0FF", width=2.5),
            fillcolor="rgba(0, 240, 255, 0.16)",
            name="Terminal Asset Value PDF (T=1Y)"
        ))
        fig_merton.add_vline(
            x=m_res["default_barrier"], line_dash="dash", line_color="#FF2A85",
            annotation_text="Default Barrier (D)"
        )
        fig_merton.update_xaxes(title_text="Firm Asset Value at Horizon T")
        fig_merton.update_yaxes(title_text="Probability Density")
        st.plotly_chart(style_quant_figure(fig_merton, "Implied Terminal Asset Value Distribution vs. Default Threshold"), use_container_width=True)
    else:
        st.warning("Merton structural solver requires positive debt obligations and market capitalization.")

# ==============================================================================
# TAB 3: STOCHASTIC JUMP-DIFFUSION, VAR/CVAR & STRESS TESTING
# ==============================================================================
with tab3:
    st.subheader(f"Stochastic Price Simulation & Tail Risk Analytics — {ticker_input}")

    s1, s2, s3, s4 = st.columns(4)
    stoch_model = s1.selectbox("Stochastic Process", ["Merton Jump-Diffusion", "Geometric Brownian Motion (GBM)"])
    horizon_days = s2.slider("Forecast Horizon (Days)", 30, 365, 252)
    n_sims = s3.slider("Monte Carlo Paths", 500, 5000, 1500, step=500)
    conf_level = s4.selectbox("VaR / CVaR Confidence", [95, 99], index=1)

    stoch_engine = StochasticRiskEngine(bundle["history"]["Close"])
    mc_out = stoch_engine.run_monte_carlo(horizon_days=horizon_days, n_sims=n_sims, model_type=stoch_model)
    tail_out = stoch_engine.compute_tail_risk_metrics(mc_out["terminal_returns"], confidence_pct=conf_level)

    r1, r2, r3, r4, r5 = st.columns(5)
    r1.metric("EWMA Volatility (λ=0.94)", f"{mc_out['ewma_vol']*100:.2f}%")
    r2.metric(f"{conf_level}% Monte Carlo VaR", f"{tail_out['mc_var']*100:.2f}%")
    r3.metric(f"{conf_level}% Expected Shortfall (CVaR)", f"{tail_out['mc_cvar']*100:.2f}%")
    r4.metric(f"{conf_level}% Cornish-Fisher VaR", f"{tail_out['cornish_fisher_var']*100:.2f}%")
    r5.metric("Return Excess Kurtosis", f"{tail_out['excess_kurtosis']:.2f}")

    ch1, ch2 = st.columns([2, 1])
    with ch1:
        fig_paths = go.Figure()
        for idx in range(min(n_sims, 100)):
            fig_paths.add_trace(go.Scatter(
                y=mc_out["paths"][:, idx], mode="lines", opacity=0.16,
                line=dict(color="#00F0FF", width=1), showlegend=False
            ))
        fig_paths.add_trace(go.Scatter(
            y=np.mean(mc_out["paths"], axis=1), mode="lines",
            name="Expected Path", line=dict(color="#00FF9D", width=2.8)
        ))
        fig_paths.update_xaxes(title_text="Trading Days")
        fig_paths.update_yaxes(title_text="Price")
        st.plotly_chart(style_quant_figure(fig_paths, f"{stoch_model} Simulated Trajectories"), use_container_width=True)

    with ch2:
        fig_dist = px.histogram(mc_out["terminal_returns"] * 100.0, nbins=55, color_discrete_sequence=["#A855F7"])
        fig_dist.add_vline(x=tail_out["mc_var"] * 100.0, line_dash="dash", line_color="#FF2A85", annotation_text="VaR")
        fig_dist.add_vline(x=tail_out["mc_cvar"] * 100.0, line_dash="dot", line_color="#F59E0B", annotation_text="CVaR")
        fig_dist.update_layout(showlegend=False)
        fig_dist.update_xaxes(title_text="Return (%)")
        st.plotly_chart(style_quant_figure(fig_dist, "Terminal Return Distribution (%)"), use_container_width=True)

    st.markdown("### Macro Historical Stress Testing ($100,000 Notional Exposure)")
    stress_df = stoch_engine.run_stress_tests(notional_exposure=100000.0)
    st.dataframe(
        stress_df.style.format({
            "Estimated Shock (%)": "{:+.2f}%",
            "Portfolio P&L Impact ($)": "${:+,.2f}",
            "Post-Shock Valuation ($)": "${:,.2f}",
        }),
        hide_index=True,
        use_container_width=True,
    )

# ==============================================================================
# TAB 4: PORTFOLIO OPTIMIZATION & CAPM ANALYTICS
# ==============================================================================
with tab4:
    st.subheader("Institutional Portfolio Optimization (Markowitz & Risk Parity) + CAPM")
    port_tickers_str = st.text_input(
        "Portfolio Universe (Comma-separated tickers)",
        "AAPL, MSFT, NVDA, SAP.DE, ALV.DE, JPM",
    )

    if st.button("Solve Portfolio Optimization & CAPM"):
        tickers_list = [t.strip().upper() for t in port_tickers_str.split(",") if t.strip()]
        if len(tickers_list) < 2:
            st.warning("Please enter at least 2 valid tickers.")
        else:
            with st.spinner("Computing covariance matrix, Risk Parity weights, and CAPM regressions..."):
                price_df = MarketDataLoader.fetch_multi_asset_prices(tickers_list, period="3y")
                bench_df = MarketDataLoader.fetch_multi_asset_prices([benchmark_ticker], period="3y")

                if price_df.shape[1] < 2:
                    st.error("Could not retrieve overlapping historical data for at least 2 tickers.")
                else:
                    port_engine = PortfolioOptimizationEngine(price_df, risk_free_rate=risk_free_rate)
                    opt_out = port_engine.optimize_all_portfolios(n_frontier_sims=3000)

                    p1, p2, p3 = st.columns(3)
                    s_st = opt_out["sharpe_stats"]
                    g_st = opt_out["gmv_stats"]
                    e_st = opt_out["erc_stats"]

                    p1.metric("Max Sharpe Portfolio", f"SR: {s_st['sr']:.2f}", f"Ret: {s_st['ret']*100:.1f}% | Vol: {s_st['vol']*100:.1f}%")
                    p2.metric("Min Variance Portfolio", f"Vol: {g_st['vol']*100:.1f}%", f"Ret: {g_st['ret']*100:.1f}% | SR: {g_st['sr']:.2f}")
                    p3.metric("Risk Parity (ERC) Portfolio", f"SR: {e_st['sr']:.2f}", f"Ret: {e_st['ret']*100:.1f}% | Vol: {e_st['vol']*100:.1f}%")

                    ef1, ef2 = st.columns([2, 1])
                    with ef1:
                        sim_m = opt_out["sim_metrics"]
                        fig_ef = go.Figure()
                        fig_ef.add_trace(go.Scatter(
                            x=sim_m[:, 1] * 100.0, y=sim_m[:, 0] * 100.0,
                            mode="markers",
                            marker=dict(color=sim_m[:, 2], colorscale="Plasma", size=5, showscale=True, colorbar=dict(title="Sharpe")),
                            name="Feasible Portfolios"
                        ))
                        fig_ef.add_trace(go.Scatter(
                            x=[s_st["vol"] * 100.0], y=[s_st["ret"] * 100.0],
                            mode="markers", marker=dict(color="#00FF9D", size=15, symbol="star"), name="Max Sharpe (Tangency)"
                        ))
                        fig_ef.add_trace(go.Scatter(
                            x=[g_st["vol"] * 100.0], y=[g_st["ret"] * 100.0],
                            mode="markers", marker=dict(color="#00F0FF", size=13, symbol="diamond"), name="Min Variance"
                        ))
                        fig_ef.add_trace(go.Scatter(
                            x=[e_st["vol"] * 100.0], y=[e_st["ret"] * 100.0],
                            mode="markers", marker=dict(color="#F59E0B", size=13, symbol="square"), name="Risk Parity (ERC)"
                        ))
                        fig_ef.update_xaxes(title_text="Annualized Volatility (%)")
                        fig_ef.update_yaxes(title_text="Annualized Return (%)")
                        st.plotly_chart(style_quant_figure(fig_ef, "Markowitz Efficient Frontier & Risk Parity"), use_container_width=True)

                    with ef2:
                        fig_corr = px.imshow(
                            opt_out["corr_matrix"], text_auto=".2f", color_continuous_scale="RdBu_r",
                            zmin=-1, zmax=1
                        )
                        st.plotly_chart(style_quant_figure(fig_corr, "Asset Return Correlation Matrix"), use_container_width=True)

                    st.markdown("#### Optimal Capital Weights & Risk Budget Decomposition")
                    st.dataframe(
                        opt_out["weights_df"].style.format({
                            "Max Sharpe Weight": "{:.2%}",
                            "Min Variance Weight": "{:.2%}",
                            "Risk Parity Weight": "{:.2%}",
                            "Risk Parity Risk Contrib": "{:.2%}",
                            "Max Sharpe Risk Contrib": "{:.2%}",
                        }),
                        hide_index=True,
                        use_container_width=True,
                    )

                    if not bench_df.empty:
                        st.markdown(f"#### CAPM Factor Regression vs. {benchmark_ticker}")
                        capm_df = port_engine.compute_capm_metrics(bench_df.iloc[:, 0])
                        st.dataframe(
                            capm_df.style.format({
                                "Annual Return": "{:.2%}",
                                "Annual Volatility": "{:.2%}",
                                "CAPM Beta": "{:.2f}",
                                "Jensen Alpha": "{:+.2%}",
                                "Treynor Ratio": "{:.3f}",
                            }),
                            hide_index=True,
                            use_container_width=True,
                        )

# ==============================================================================
# TAB 5: ALGORITHMIC BACKTEST & RIDGE REGRESSION FORECASTING
# ==============================================================================
with tab5:
    st.subheader(f"Algorithmic Strategy Backtest & Statistical Forecasting — {ticker_input}")

    b1, b2, b3, b4 = st.columns(4)
    strat_choice = b1.selectbox(
        "Quantitative Strategy",
        ["Dual SMA Trend Following", "RSI Mean-Reversion", "MACD Momentum Crossover"],
    )
    fast_p = b2.number_input("Fast Window / RSI Period", min_value=5, max_value=100, value=50 if "SMA" in strat_choice else 14)
    slow_p = b3.number_input("Slow Window", min_value=20, max_value=300, value=200)
    tx_bps = b4.number_input("Transaction Cost (bps)", min_value=0.0, max_value=50.0, value=10.0, step=2.5)

    quant_engine = QuantStrategyEngine(bundle["history"], risk_free_rate=risk_free_rate)
    bt_res = quant_engine.run_backtest(
        strategy_name=strat_choice, fast_param=int(fast_p), slow_param=int(slow_p), tx_cost_bps=float(tx_bps)
    )

    t1, t2, t3, t4, t5, t6 = st.columns(6)
    t1.metric("Strategy Return", f"{bt_res['total_strategy_ret']*100:.1f}%", f"{(bt_res['total_strategy_ret']-bt_res['total_market_ret'])*100:+.1f}% vs B&H")
    t2.metric("Strategy CAGR", f"{bt_res['cagr']*100:.2f}%")
    t3.metric("Sharpe Ratio", f"{bt_res['sharpe']:.2f}")
    t4.metric("Sortino Ratio", f"{bt_res['sortino']:.2f}")
    t5.metric("Max Drawdown", f"{bt_res['max_drawdown']*100:.2f}%")
    t6.metric("Calmar Ratio", f"{bt_res['calmar']:.2f}")

    fig_eq = go.Figure()
    fig_eq.add_trace(go.Scatter(x=bt_res["df"].index, y=bt_res["df"]["Cum_Market"], mode="lines", name="Buy & Hold Benchmark", line=dict(color="#94A3B8", width=2)))
    fig_eq.add_trace(go.Scatter(x=bt_res["df"].index, y=bt_res["df"]["Cum_Strategy"], mode="lines", name=strat_choice, line=dict(color="#00F0FF", width=2.5)))
    fig_eq.update_xaxes(title_text="Date")
    fig_eq.update_yaxes(title_text="Growth of $1")
    st.plotly_chart(style_quant_figure(fig_eq, "Cumulative Wealth Curve (Net of Transaction Costs)"), use_container_width=True)

    st.divider()
    st.markdown("### L2-Regularized Ridge Regression Multi-Step Price Forecast")
    f_days = st.slider("Forecast Horizon (Business Days)", 10, 60, 30)
    fc_res = quant_engine.forecast_ridge_regression(forecast_days=f_days, alpha_reg=5.0)

    hist_tail = bundle["history"]["Close"].tail(120)
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist_tail.index, y=hist_tail.values, mode="lines", name="Historical Close", line=dict(color="#00F0FF", width=2)))
    fig_fc.add_trace(go.Scatter(x=fc_res["dates"], y=fc_res["forecast"], mode="lines", name="Ridge Forecast", line=dict(color="#00FF9D", width=2.8)))
    fig_fc.add_trace(go.Scatter(
        x=np.concatenate([fc_res["dates"], fc_res["dates"][::-1]]),
        y=np.concatenate([fc_res["upper_95"], fc_res["lower_95"][::-1]]),
        fill="toself", fillcolor="rgba(0, 255, 157, 0.14)", line=dict(color="rgba(255,255,255,0)"),
        name="95% Prediction Interval"
    ))
    fig_fc.update_xaxes(title_text="Date")
    fig_fc.update_yaxes(title_text="Price")
    st.plotly_chart(style_quant_figure(fig_fc, "Ridge Regression Price Trajectory & 95% Prediction Interval"), use_container_width=True)

# ==============================================================================
# TAB 6: MULTI-EXCHANGE UNIVERSE SCREENER (500+ EQUITIES)
# ==============================================================================
with tab6:
    st.subheader("Multi-Exchange Equity Universe Screener & Factor Ranking Engine")
    u_col1, u_col2 = st.columns([2, 1])
    selected_universe = u_col1.selectbox(
        "Select Exchange / Index Universe",
        [
            "DAX 40 (Germany Blue-Chip)",
            "MDAX (Germany Mid-Cap)",
            "EURO STOXX 50 (Eurozone)",
            "NASDAQ 100 (US Tech & Growth)",
            "S&P 500 Core (US Large-Cap)",
            "S&P 500 Full Live (500+ Stocks)",
            "All Global Exchanges Combined (300+ Stocks)",
        ],
    )
    scan_depth = u_col2.selectbox(
        "Analysis Mode",
        [
            "Fast Vectorized Market & Risk Scan Only (~5 sec)",
            "Full Multi-Factor Scan (Market + Fundamentals)",
        ],
    )

    if st.button("Execute Universe-Wide Quantitative Scan"):
        universe_tickers = GlobalUniverseScreener.get_universe_tickers(selected_universe)
        st.info(f"Loaded {len(universe_tickers)} constituents from **{selected_universe}**.")

        with st.spinner("Stage 1: Computing vectorized 1Y returns, volatility, Sharpe, Sortino & drawdowns..."):
            mkt_df = GlobalUniverseScreener.compute_vectorized_market_screen(universe_tickers, risk_free_rate=risk_free_rate)

        if mkt_df.empty:
            st.error("Unable to retrieve market data for the selected universe.")
        else:
            if "Fast Vectorized" in scan_depth:
                st.session_state["screener_results"] = mkt_df.sort_values(by="Sharpe Ratio", ascending=False).reset_index(drop=True)
                st.session_state["screener_mode"] = "fast"
            else:
                prog_bar = st.progress(0.0, text="Stage 2: Initializing multi-threaded fundamental ingestion...")
                full_df = GlobalUniverseScreener.enrich_with_fundamentals_parallel(
                    mkt_df,
                    max_workers=14,
                    progress_callback=lambda p, txt: prog_bar.progress(p, text=txt),
                )
                prog_bar.empty()
                st.session_state["screener_results"] = full_df
                st.session_state["screener_mode"] = "full"

    if "screener_results" in st.session_state:
        res_df = st.session_state["screener_results"].copy()
        mode = st.session_state.get("screener_mode", "fast")

        f1, f2, f3 = st.columns(3)
        min_sharpe = f1.slider("Minimum Sharpe Ratio", -2.0, 3.0, 0.0, 0.1)
        max_vol = f2.slider("Maximum Annual Volatility (%)", 10.0, 120.0, 60.0, 5.0) / 100.0
        filtered_df = res_df[(res_df["Sharpe Ratio"] >= min_sharpe) & (res_df["Annual Volatility"] <= max_vol)]

        if mode == "full" and "Sector" in filtered_df.columns:
            sectors = ["All Sectors"] + sorted(filtered_df["Sector"].dropna().unique().tolist())
            chosen_sector = f3.selectbox("Filter by Sector", sectors)
            if chosen_sector != "All Sectors":
                filtered_df = filtered_df[filtered_df["Sector"] == chosen_sector]

        st.write(f"**Matched Companies:** {len(filtered_df)} / {len(res_df)}")

        if mode == "full":
            fig_scatter = px.scatter(
                filtered_df, x="Annual Volatility", y="1Y Return", size="Market Cap ($B)",
                color="Quant Factor Score", hover_name="Company",
                hover_data=["Ticker", "Sector", "Sharpe Ratio", "ROE", "Forward P/E"],
                color_continuous_scale="Turbo",
            )
            st.plotly_chart(style_quant_figure(fig_scatter, "Cross-Sectional Risk-Return & Quant Factor Map"), use_container_width=True)
            st.dataframe(filtered_df, hide_index=True, use_container_width=True, height=460)
        else:
            st.dataframe(filtered_df, hide_index=True, use_container_width=True, height=460)

        st.download_button(
            label="Export Screened Universe to CSV",
            data=filtered_df.to_csv(index=False).encode("utf-8"),
            file_name="quant_universe_screen.csv",
            mime="text/csv",
        )

# ==============================================================================
# TAB 7: 3D IMPLIED VOLATILITY SURFACE & EXOTIC DERIVATIVES LAB
# ==============================================================================
with tab7:
    st.subheader(f"3D Implied Volatility Surface, Greeks & Exotic Options Lab — {ticker_input}")
    deriv_engine = DerivativesVolatilityEngine(
        ticker=ticker_input, spot_price=spot_price, hist_vol=hist_ann_vol, risk_free_rate=risk_free_rate
    )

    d1, d2, d3, d4 = st.columns(4)
    strike_pct = d1.slider("Option Strike (% of Spot)", 75, 130, 100) / 100.0
    maturity_yr = d2.slider("Maturity T (Years)", 0.10, 2.00, 0.50, 0.05)
    vol_override = d3.slider("Pricing Volatility (%)", 10.0, 120.0, round(hist_ann_vol * 100.0, 1), 1.0) / 100.0
    barrier_pct = d4.slider("Down-and-Out Barrier (% of Spot)", 50, 95, 80) / 100.0

    K_val = spot_price * strike_pct
    B_val = spot_price * barrier_pct

    greeks = deriv_engine.compute_all_greeks(K=K_val, T=maturity_yr, sigma=vol_override)
    exotics = deriv_engine.price_exotic_options_mc(K=K_val, T=maturity_yr, sigma=vol_override, barrier_down=B_val)

    g1, g2, g3, g4, g5, g6 = st.columns(6)
    g1.metric("BS Call Price", f"{greeks['Call Price']:.2f}")
    g2.metric("Delta (Δ)", f"{greeks['Delta (Call)']:.3f}")
    g3.metric("Gamma (Γ)", f"{greeks['Gamma']:.4f}")
    g4.metric("Vega (ν / 1%)", f"{greeks['Vega (1%)']:.3f}")
    g5.metric("Asian Call (MC)", f"{exotics['Arithmetic Asian Call (MC)']:.2f}")
    g6.metric("Barrier Call (MC)", f"{exotics['Down-and-Out Barrier Call (MC)']:.2f}", f"KO: {exotics['Barrier Knockout Probability (%)']:.1f}%")

    strikes_grid, mat_grid, iv_surf, surf_title = deriv_engine.build_volatility_surface()
    fig_surf = go.Figure(data=[
        go.Surface(
            x=strikes_grid,
            y=mat_grid,
            z=iv_surf,
            colorscale="Turbo",
            colorbar=dict(title="IV (%)"),
        )
    ])
    fig_surf.update_layout(
        scene=dict(
            xaxis=dict(title="Strike Price", backgroundcolor="rgba(10,16,32,0.8)", gridcolor="rgba(0,240,255,0.2)"),
            yaxis=dict(title="Maturity (Years)", backgroundcolor="rgba(10,16,32,0.8)", gridcolor="rgba(0,240,255,0.2)"),
            zaxis=dict(title="Implied Vol (%)", backgroundcolor="rgba(10,16,32,0.8)", gridcolor="rgba(0,240,255,0.2)"),
        )
    )
    st.plotly_chart(style_quant_figure(fig_surf, f"{surf_title} — {ticker_input}", height=540), use_container_width=True)

# ==============================================================================
# TAB 8: QUANTUM-INSPIRED QUBO & SYSTEMIC CONTAGION NETWORK
# ==============================================================================
with tab8:
    st.subheader("Systemic Risk Contagion Network & Quantum-Inspired QUBO Portfolio Solver")
    net_tickers_str = st.text_input(
        "Systemic Network & Quantum Universe (8–15 Tickers)",
        "AAPL, MSFT, NVDA, GOOGL, AMZN, JPM, GS, SAP.DE, ALV.DE, SIE.DE, BMW.DE, XOM",
    )

    q1, q2, q3 = st.columns(3)
    shock_origin = q1.text_input("Contagion Shock Origin Ticker", "NVDA").strip().upper()
    shock_mag = q2.slider("Origin Shock Magnitude (%)", -50, -5, -25) / 100.0
    quantum_k = q3.slider("Quantum QUBO Cardinality (K Assets)", 2, 8, 4)

    if st.button("Execute Quantum Annealing & Systemic Contagion Graph"):
        net_tickers = [t.strip().upper() for t in net_tickers_str.split(",") if t.strip()]
        with st.spinner("Solving Spectral Graph Laplacian & Transverse-Field Quantum Annealing..."):
            net_prices = MarketDataLoader.fetch_multi_asset_prices(net_tickers, period="2y")
            if net_prices.shape[1] < 4:
                st.error("Please provide at least 4 valid tickers with overlapping history.")
            else:
                nq_engine = NetworkAndQuantumEngine(net_prices, risk_free_rate=risk_free_rate)
                net_out = nq_engine.build_systemic_contagion_network(shock_ticker=shock_origin, shock_pct=shock_mag)
                qubo_out = nq_engine.solve_quantum_qubo_portfolio(target_k=quantum_k)

                m_q1, m_q2, m_q3, m_q4 = st.columns(4)
                m_q1.metric("Quantum Selected Subset", ", ".join(qubo_out["selected_tickers"]))
                m_q2.metric("Quantum Portfolio Sharpe", f"{qubo_out['quantum_subset_sharpe']:.2f}", f"{qubo_out['quantum_subset_sharpe'] - qubo_out['benchmark_all_sharpe']:+.2f} vs Equal-Wt")
                m_q3.metric("Ising Ground Energy", f"{qubo_out['hamiltonian_energy']:.4f}")
                m_q4.metric("Systemic Contagion Loss", f"{net_out['avg_portfolio_loss']*100:+.2f}%")

                g_col1, g_col2 = st.columns([3, 2])
                with g_col1:
                    coords = net_out["coords"]
                    fig_net = go.Figure()
                    for u, v, c_val, is_mst in net_out["edges"]:
                        fig_net.add_trace(go.Scatter(
                            x=[coords[u, 0], coords[v, 0]],
                            y=[coords[u, 1], coords[v, 1]],
                            mode="lines",
                            line=dict(
                                color="#00F0FF" if is_mst else "rgba(168, 85, 247, 0.35)",
                                width=2.2 if is_mst else 1.0,
                            ),
                            hoverinfo="none",
                            showlegend=False,
                        ))

                    ndf = net_out["node_df"]
                    fig_net.add_trace(go.Scatter(
                        x=ndf["X"],
                        y=ndf["Y"],
                        mode="markers+text",
                        text=ndf["Ticker"],
                        textposition="top center",
                        marker=dict(
                            size=16 + ndf["Systemic Centrality"] * 90,
                            color=ndf["Contagion Shock Impact"] * 100.0,
                            colorscale="RdYlGn",
                            cmin=-40,
                            cmax=5,
                            showscale=True,
                            colorbar=dict(title="Shock %"),
                            line=dict(color="#FFFFFF", width=1.5),
                        ),
                        hovertemplate="<b>%{text}</b><br>Centrality: %{marker.size:.1f}<br>Shock Impact: %{marker.color:.2f}%<extra></extra>",
                        showlegend=False,
                    ))
                    fig_net.update_xaxes(showticklabels=False, title_text="Spectral Dimension 1")
                    fig_net.update_yaxes(showticklabels=False, title_text="Spectral Dimension 2")
                    st.plotly_chart(style_quant_figure(fig_net, "Minimum Spanning Tree & Contagion Shock Topology"), use_container_width=True)

                with g_col2:
                    fig_anneal = go.Figure()
                    fig_anneal.add_trace(go.Scatter(
                        y=qubo_out["energy_trace"], mode="lines",
                        line=dict(color="#00FF9D", width=2.2), name="Ising Hamiltonian E(x)"
                    ))
                    fig_anneal.update_xaxes(title_text="Quantum Annealing Step")
                    fig_anneal.update_yaxes(title_text="Hamiltonian Energy")
                    st.plotly_chart(style_quant_figure(fig_anneal, "Quantum Tunneling Energy Convergence"), use_container_width=True)

                st.dataframe(
                    ndf[["Ticker", "Systemic Centrality", "Annual Volatility", "Contagion Shock Impact"]].style.format({
                        "Systemic Centrality": "{:.2%}",
                        "Annual Volatility": "{:.2%}",
                        "Contagion Shock Impact": "{:+.2%}",
                    }),
                    hide_index=True,
                    use_container_width=True,
                )

# ==============================================================================
# TAB 9: AI MARKET REGIME DETECTION & LIVE NEWS NLP SENTIMENT
# ==============================================================================
with tab9:
    st.subheader(f"Gaussian EM Market Regime Detection & Live News NLP Sentiment — {ticker_input}")
    ai_engine = AIRegimeAndSentimentEngine(ticker=ticker_input, close_series=bundle["history"]["Close"])

    reg_out = ai_engine.detect_market_regimes_em()
    news_out = ai_engine.analyze_live_news_sentiment()

    a1, a2, a3, a4 = st.columns(4)
    if reg_out:
        a1.metric("Detected Live Regime", reg_out["current_regime"].split(":")[0], reg_out["current_regime"].split(":")[1].strip())
        a2.metric("Crisis Regime Probability", f"{reg_out['current_probs'][2]*100:.1f}%")
    a3.metric("Live News Sentiment Alpha", f"{news_out['aggregate_score']:+.2f}", f"Bullish: {news_out['bullish_pct']:.0f}%")
    a4.metric("Headlines Analyzed", f"{len(news_out['articles'])}")

    if reg_out:
        df_r = reg_out["df_regimes"].tail(504)
        regime_colors = {0: "#00FF9D", 1: "#00F0FF", 2: "#FF2A85"}
        regime_names = {0: "Bull Low-Vol", 1: "Transitional", 2: "Crisis High-Vol"}

        fig_reg = go.Figure()
        fig_reg.add_trace(go.Scatter(
            x=df_r["Date"], y=df_r["Price"], mode="lines",
            line=dict(color="rgba(148, 163, 184, 0.35)", width=1.5), name="Price Path"
        ))
        for st_id in [0, 1, 2]:
            sub = df_r[df_r["State"] == st_id]
            fig_reg.add_trace(go.Scatter(
                x=sub["Date"], y=sub["Price"], mode="markers",
                marker=dict(color=regime_colors[st_id], size=5),
                name=regime_names[st_id],
            ))
        fig_reg.update_xaxes(title_text="Date")
        fig_reg.update_yaxes(title_text="Price")
        st.plotly_chart(style_quant_figure(fig_reg, "Unsupervised EM Gaussian Regime Classification (2-Year Window)"), use_container_width=True)

        st.dataframe(
            reg_out["summary_df"].style.format({
                "Stationary Weight": "{:.1%}",
                "Annualized Drift": "{:+.2%}",
                "Annualized Volatility": "{:.2%}",
            }),
            hide_index=True,
            use_container_width=True,
        )

    st.divider()
    st.markdown(f"### Live Institutional News Feed & Lexicon Sentiment Scoring ({ticker_input})")
    if news_out["articles"]:
        for art in news_out["articles"][:10]:
            sig = art["Signal"]
            badge_color = "#00FF9D" if sig == "BULLISH" else ("#FF2A85" if sig == "BEARISH" else "#94A3B8")
            st.markdown(
                f"""
                <div class="news-card" style="border-left-color: {badge_color};">
                    <span style="color:{badge_color}; font-weight:700; font-size:0.76rem; font-family:'JetBrains Mono', monospace;">
                        [{sig} | SCORE: {art['Sentiment Score']:+.2f}]
                    </span>
                    <span style="color:#64748B; font-size:0.78rem;"> &bull; {art['Publisher']}</span><br/>
                    <a href="{art['Link']}" target="_blank" style="color:#F1F5F9; text-decoration:none; font-weight:600; font-size:0.92rem;">
                        {art['Title']}
                    </a>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info(f"No live news articles returned by feed for {ticker_input}.")