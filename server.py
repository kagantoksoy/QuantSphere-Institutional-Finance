import os
import math
import time
import numpy as np
import pandas as pd
import yfinance as yf
from typing import Any, List, Dict
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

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
from core.orderflow_engine import OrderFlowAndPositioningEngine
from core.technical_engine import TechnicalConfluenceEngine
from core.macro_engine import GlobalMacroAndBulletinEngine
from core.verdict_engine import ModuleVerdictEngine

app = FastAPI(title="Quant Risk Platform Institutional Engine", version="7.0.0")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UI_DIR = os.path.join(BASE_DIR, "ui")

app.mount("/static", StaticFiles(directory=UI_DIR), name="static")

_WATCHLIST_CACHE: Dict[str, tuple[float, list]] = {}

DEFAULT_WATCHLIST = [
    {"symbol": "AAPL", "name": "Apple Inc.", "country": "United States", "sector": "Consumer Technology", "currency": "USD"},
    {"symbol": "NVDA", "name": "NVIDIA Corporation", "country": "United States", "sector": "AI & Semiconductors", "currency": "USD"},
    {"symbol": "MSFT", "name": "Microsoft Corporation", "country": "United States", "sector": "Cloud & Enterprise AI", "currency": "USD"},
    {"symbol": "SAP.DE", "name": "SAP SE", "country": "Germany", "sector": "Enterprise Software", "currency": "EUR"},
    {"symbol": "SIE.DE", "name": "Siemens AG", "country": "Germany", "sector": "Industrial Automation", "currency": "EUR"},
    {"symbol": "RHM.DE", "name": "Rheinmetall AG", "country": "Germany", "sector": "Defense & Mobility", "currency": "EUR"},
    {"symbol": "ALV.DE", "name": "Allianz SE", "country": "Germany", "sector": "Insurance & Asset Mgmt", "currency": "EUR"},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "country": "United States", "sector": "Cloud & E-Commerce", "currency": "USD"},
]


def sanitize(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return [sanitize(v) for v in obj.tolist()]
    if isinstance(obj, pd.Timestamp):
        return obj.strftime("%Y-%m-%d")
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        return None if (math.isnan(val) or math.isinf(val)) else val
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    return obj


class PortfolioRequest(BaseModel):
    tickers: List[str]
    risk_free_rate: float = 0.042
    benchmark: str = "^GSPC"


class QuantumRequest(BaseModel):
    tickers: List[str]
    shock_origin: str = "NVDA"
    shock_pct: float = -0.25
    target_k: int = 4
    risk_free_rate: float = 0.042


class ScreenerRequest(BaseModel):
    universe: str = "DAX 40 (Germany Blue-Chip)"
    include_fundamentals: bool = True
    risk_free_rate: float = 0.042


@app.get("/", response_class=HTMLResponse)
def serve_ui():
    html_path = os.path.join(UI_DIR, "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/health")
def health_check():
    return {"status": "OK", "version": "7.0.0"}


@app.get("/api/bootstrap")
def get_bootstrap_telemetry():
    rf = MarketDataLoader.fetch_live_risk_free_rate()
    tape = GlobalMacroAndBulletinEngine.get_live_ticker_tape()
    return sanitize({"risk_free_rate": rf, "ticker_tape": tape, "status": "ONLINE", "version": "7.0.0"})


@app.get("/api/watchlist")
def get_watchlist_quotes():
    cached = _WATCHLIST_CACHE.get("default_v7")
    if cached and (time.time() - cached[0]) < 300:
        return sanitize({"quotes": cached[1]})

    syms = [i["symbol"] for i in DEFAULT_WATCHLIST]
    quotes = []
    try:
        raw = yf.download(syms, period="5d", auto_adjust=True, progress=False)
        close_df = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw
        for it in DEFAULT_WATCHLIST:
            sym = it["symbol"]
            if sym in close_df.columns:
                s = close_df[sym].dropna()
                if len(s) >= 2:
                    last_p = float(s.iloc[-1])
                    prev_p = float(s.iloc[-2])
                    chg = ((last_p / prev_p) - 1.0) * 100.0 if prev_p > 0 else 0.0
                    quotes.append({
                        "symbol": sym,
                        "name": it["name"],
                        "country": it["country"],
                        "sector": it["sector"],
                        "currency": it["currency"],
                        "price": round(last_p, 2),
                        "change_pct": round(chg, 2),
                    })
    except Exception:
        pass

    if quotes:
        _WATCHLIST_CACHE["default_v7"] = (time.time(), quotes)
    return sanitize({"quotes": quotes})


@app.get("/api/search")
def search_tickers(q: str = Query("", max_length=40)):
    results = MarketDataLoader.search_tickers(q)
    meta_map = {item["symbol"]: item for item in DEFAULT_WATCHLIST}
    for r in results:
        sym = r.get("symbol", "")
        if sym in meta_map:
            r["country"] = meta_map[sym]["country"]
            r["sector"] = meta_map[sym]["sector"]
        elif sym.endswith(".DE"):
            r["country"] = "Germany"
            r["sector"] = "European Equity"
        else:
            r["country"] = "United States"
            r["sector"] = "Global Equity"
    return sanitize({"results": results})


@app.get("/api/fundamental/{ticker}")
def get_fundamental_analysis(
    ticker: str,
    rf: float = 0.042,
    fcf_growth: float = 0.08,
    term_growth: float = 0.025,
    erp: float = 0.055,
):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="5y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail=f"Ticker '{ticker}' not found.")

    info = bundle["info"]
    hist = bundle["history"]
    close_s = hist["Close"]
    spot = float(close_s.iloc[-1])
    prev = float(close_s.iloc[-2]) if len(close_s) >= 2 else spot
    chg_pct = ((spot / prev) - 1.0) * 100.0 if prev > 0 else 0.0
    day_high = float(hist["High"].iloc[-1])
    day_low = float(hist["Low"].iloc[-1])
    day_vol = float(hist["Volume"].iloc[-1])

    w52_low = info.get("fiftyTwoWeekLow") or float(close_s.tail(252).min())
    w52_high = info.get("fiftyTwoWeekHigh") or float(close_s.tail(252).max())
    raw_summary = info.get("longBusinessSummary") or ""
    short_summary = (raw_summary[:340].rsplit(" ", 1)[0] + "...") if len(raw_summary) > 340 else raw_summary

    fe = FundamentalEngine(bundle, risk_free_rate=rf)
    z_val, z_zone, z_df = fe.compute_altman_z_score()
    f_val, f_df = fe.compute_piotroski_f_score()
    m_val, m_status = fe.compute_beneish_m_score()
    dupont = fe.compute_dupont_analysis()
    dcf = fe.compute_dcf_valuation(fcf_growth=fcf_growth, terminal_growth=term_growth, erp=erp)

    sens_payload = None
    if dcf and "sensitivity_matrix" in dcf:
        sm = dcf["sensitivity_matrix"]
        sens_payload = {
            "rows": list(sm.index),
            "cols": list(sm.columns),
            "values": sm.values.tolist(),
        }

    tail_hist = close_s.tail(252)
    payload = {
        "overview": {
            "ticker": ticker.upper(),
            "name": info.get("longName") or info.get("shortName") or ticker.upper(),
            "sector": info.get("sector") or "Equities",
            "industry": info.get("industry") or "Global Markets",
            "country": info.get("country") or ("Germany" if ticker.upper().endswith(".DE") else "United States"),
            "city": info.get("city") or "",
            "exchange": info.get("exchange") or ("XETRA" if ticker.upper().endswith(".DE") else "NASDAQ / NYSE"),
            "currency": info.get("currency") or ("EUR" if ticker.upper().endswith(".DE") else "USD"),
            "market_cap": info.get("marketCap") or 0,
            "spot_price": spot,
            "daily_change_pct": chg_pct,
            "day_high": day_high,
            "day_low": day_low,
            "day_volume": day_vol,
            "w52_low": float(w52_low),
            "w52_high": float(w52_high),
            "beta": info.get("beta"),
            "dividend_yield": info.get("dividendYield"),
            "business_summary": short_summary,
            "current_ratio": info.get("currentRatio"),
            "roe": info.get("returnOnEquity"),
            "roa": info.get("returnOnAssets"),
            "debt_equity": info.get("debtToEquity"),
            "trailing_pe": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
        },
        "price_history": {
            "dates": [d.strftime("%Y-%m-%d") for d in tail_hist.index],
            "close": tail_hist.values.tolist(),
        },
        "altman": {
            "z_score": z_val,
            "zone": z_zone,
            "breakdown": z_df.to_dict(orient="records") if not z_df.empty else [],
        },
        "piotroski": {
            "f_score": f_val,
            "checks": f_df.to_dict(orient="records") if not f_df.empty else [],
        },
        "beneish": {"m_score": m_val, "status": m_status},
        "dupont": dupont,
        "dcf": {
            "base_fcf": dcf.get("base_fcf"),
            "wacc": dcf.get("wacc"),
            "cost_of_equity": dcf.get("cost_of_equity"),
            "fair_value": dcf.get("fair_value"),
            "current_price": dcf.get("current_price"),
            "upside_pct": dcf.get("upside_pct"),
            "sensitivity": sens_payload,
        }
        if dcf
        else None,
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("fundamental", ticker, payload)
    return sanitize(payload)


@app.get("/api/credit/{ticker}")
def get_merton_credit(ticker: str, rf: float = 0.042, horizon: float = 1.0):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="5y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")
    engine = MertonCreditRiskEngine(bundle, risk_free_rate=rf, horizon_years=horizon)
    res = engine.solve_merton_model() or {}
    res["verdict"] = ModuleVerdictEngine.build_verdict("credit", ticker, res)
    return sanitize(res)


@app.get("/api/stochastic/{ticker}")
def get_stochastic_risk(
    ticker: str,
    model_type: str = "Merton Jump-Diffusion",
    horizon_days: int = 252,
    n_sims: int = 1500,
    conf_level: int = 99,
):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="5y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")
    engine = StochasticRiskEngine(bundle["history"]["Close"])
    mc = engine.run_monte_carlo(horizon_days=horizon_days, n_sims=n_sims, model_type=model_type)
    tail = engine.compute_tail_risk_metrics(mc["terminal_returns"], confidence_pct=conf_level)
    stress_df = engine.run_stress_tests(notional_exposure=100000.0)

    payload = {
        "S0": mc["S0"],
        "mean_terminal": mc["mean_terminal"],
        "median_terminal": mc["median_terminal"],
        "ann_vol": mc["ann_vol"],
        "ewma_vol": mc["ewma_vol"],
        "sample_paths": mc["paths"][:, :60].T.tolist(),
        "mean_path": np.mean(mc["paths"], axis=1).tolist(),
        "p05_path": np.percentile(mc["paths"], 5, axis=1).tolist(),
        "p95_path": np.percentile(mc["paths"], 95, axis=1).tolist(),
        "terminal_returns_pct": (mc["terminal_returns"] * 100.0).tolist(),
        "tail_risk": tail,
        "stress_tests": stress_df.to_dict(orient="records"),
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("stochastic", ticker, payload)
    return sanitize(payload)


@app.get("/api/derivatives/{ticker}")
def get_derivatives_surface(
    ticker: str,
    rf: float = 0.042,
    strike_pct: float = 1.0,
    maturity: float = 0.5,
    barrier_pct: float = 0.80,
):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="2y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")
    close_s = bundle["history"]["Close"]
    spot = float(close_s.iloc[-1])
    hist_vol = float(close_s.pct_change().dropna().tail(252).std() * np.sqrt(252))

    engine = DerivativesVolatilityEngine(ticker=ticker, spot_price=spot, hist_vol=hist_vol, risk_free_rate=rf)
    K = spot * strike_pct
    B = spot * barrier_pct
    greeks = engine.compute_all_greeks(K=K, T=maturity, sigma=max(hist_vol, 0.10))
    exotics = engine.price_exotic_options_mc(K=K, T=maturity, sigma=max(hist_vol, 0.10), barrier_down=B)
    strikes, mats, iv_surf, surf_title = engine.build_volatility_surface()

    payload = {
        "spot": spot,
        "strike": K,
        "barrier": B,
        "hist_vol": hist_vol,
        "greeks": greeks,
        "exotics": exotics,
        "surface": {
            "title": surf_title,
            "strikes": strikes.tolist(),
            "maturities": mats.tolist(),
            "iv_matrix": iv_surf.tolist(),
        },
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("derivatives", ticker, payload)
    return sanitize(payload)


@app.post("/api/portfolio")
def solve_portfolio(req: PortfolioRequest):
    prices = MarketDataLoader.fetch_multi_asset_prices(req.tickers, period="3y")
    if prices.shape[1] < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 valid tickers with overlapping history.")
    bench = MarketDataLoader.fetch_multi_asset_prices([req.benchmark], period="3y")

    engine = PortfolioOptimizationEngine(prices, risk_free_rate=req.risk_free_rate)
    opt = engine.optimize_all_portfolios(n_frontier_sims=2500)
    capm_df = engine.compute_capm_metrics(bench.iloc[:, 0]) if not bench.empty else pd.DataFrame()

    sim_m = opt["sim_metrics"]
    payload = {
        "sharpe_stats": opt["sharpe_stats"],
        "gmv_stats": opt["gmv_stats"],
        "erc_stats": opt["erc_stats"],
        "frontier_cloud": {
            "vol": (sim_m[:, 1] * 100.0).tolist(),
            "ret": (sim_m[:, 0] * 100.0).tolist(),
            "sharpe": sim_m[:, 2].tolist(),
        },
        "corr_matrix": {
            "labels": list(opt["corr_matrix"].columns),
            "values": opt["corr_matrix"].values.tolist(),
        },
        "weights": opt["weights_df"].to_dict(orient="records"),
        "capm": capm_df.to_dict(orient="records") if not capm_df.empty else [],
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("portfolio", ",".join(req.tickers[:3]), payload)
    return sanitize(payload)


@app.get("/api/backtest/{ticker}")
def run_algo_backtest(
    ticker: str,
    strategy: str = "Dual SMA Trend Following",
    fast: int = 50,
    slow: int = 200,
    tx_bps: float = 10.0,
    forecast_days: int = 30,
    rf: float = 0.042,
):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="5y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")

    engine = QuantStrategyEngine(bundle["history"], risk_free_rate=rf)
    bt = engine.run_backtest(strategy_name=strategy, fast_param=fast, slow_param=slow, tx_cost_bps=tx_bps)
    fc = engine.forecast_ridge_regression(forecast_days=forecast_days, alpha_reg=5.0)

    df_bt = bt["df"]
    tail_hist = bundle["history"]["Close"].tail(120)

    payload = {
        "metrics": {
            "total_market_ret": bt["total_market_ret"],
            "total_strategy_ret": bt["total_strategy_ret"],
            "cagr": bt["cagr"],
            "sharpe": bt["sharpe"],
            "sortino": bt["sortino"],
            "calmar": bt["calmar"],
            "max_drawdown": bt["max_drawdown"],
            "win_rate": bt["win_rate"],
            "total_trades": bt["total_trades"],
        },
        "equity_curve": {
            "dates": [d.strftime("%Y-%m-%d") for d in df_bt.index],
            "market": df_bt["Cum_Market"].tolist(),
            "strategy": df_bt["Cum_Strategy"].tolist(),
        },
        "ridge_forecast": {
            "hist_dates": [d.strftime("%Y-%m-%d") for d in tail_hist.index],
            "hist_close": tail_hist.values.tolist(),
            "fc_dates": [d.strftime("%Y-%m-%d") for d in fc["dates"]],
            "forecast": fc["forecast"].tolist(),
            "upper_95": fc["upper_95"].tolist(),
            "lower_95": fc["lower_95"].tolist(),
        },
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("backtest", ticker, payload)
    return sanitize(payload)


@app.post("/api/screener")
def run_universe_screener(req: ScreenerRequest):
    tickers = GlobalUniverseScreener.get_universe_tickers(req.universe)
    mkt_df = GlobalUniverseScreener.compute_vectorized_market_screen(tickers, risk_free_rate=req.risk_free_rate)
    if mkt_df.empty:
        raise HTTPException(status_code=400, detail="No market data retrieved for selected universe.")

    if req.include_fundamentals:
        full_df = GlobalUniverseScreener.enrich_with_fundamentals_parallel(mkt_df, max_workers=14)
        payload = {"mode": "full", "count": len(full_df), "rows": full_df.to_dict(orient="records")}
    else:
        sorted_mkt = mkt_df.sort_values(by="Sharpe Ratio", ascending=False).reset_index(drop=True)
        payload = {"mode": "fast", "count": len(sorted_mkt), "rows": sorted_mkt.to_dict(orient="records")}
    payload["verdict"] = ModuleVerdictEngine.build_verdict("screener", req.universe, payload)
    return sanitize(payload)


@app.post("/api/quantum_network")
def run_quantum_and_network(req: QuantumRequest):
    prices = MarketDataLoader.fetch_multi_asset_prices(req.tickers, period="2y")
    if prices.shape[1] < 4:
        raise HTTPException(status_code=400, detail="Provide at least 4 valid tickers.")

    engine = NetworkAndQuantumEngine(prices, risk_free_rate=req.risk_free_rate)
    net = engine.build_systemic_contagion_network(shock_ticker=req.shock_origin.upper(), shock_pct=req.shock_pct)
    qubo = engine.solve_quantum_qubo_portfolio(target_k=req.target_k)

    edges_payload = [
        {
            "x0": float(net["coords"][u, 0]),
            "y0": float(net["coords"][u, 1]),
            "x1": float(net["coords"][v, 0]),
            "y1": float(net["coords"][v, 1]),
            "corr": float(c_val),
            "is_mst": bool(is_mst),
        }
        for u, v, c_val, is_mst in net["edges"]
    ]

    payload = {
        "network": {
            "nodes": net["node_df"].to_dict(orient="records"),
            "edges": edges_payload,
            "avg_portfolio_loss": net["avg_portfolio_loss"],
        },
        "quantum": {
            "selected_tickers": qubo["selected_tickers"],
            "hamiltonian_energy": qubo["hamiltonian_energy"],
            "energy_trace": qubo["energy_trace"].tolist(),
            "quantum_subset_ret": qubo["quantum_subset_ret"],
            "quantum_subset_vol": qubo["quantum_subset_vol"],
            "quantum_subset_sharpe": qubo["quantum_subset_sharpe"],
            "benchmark_all_sharpe": qubo["benchmark_all_sharpe"],
        },
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("quantum", req.shock_origin, payload)
    return sanitize(payload)


@app.get("/api/ai_regime/{ticker}")
def get_ai_regime_and_nlp(ticker: str):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="5y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")

    engine = AIRegimeAndSentimentEngine(ticker=ticker, close_series=bundle["history"]["Close"])
    reg = engine.detect_market_regimes_em()
    news = engine.analyze_live_news_sentiment()

    reg_payload = None
    if reg:
        df_r = reg["df_regimes"].tail(504)
        reg_payload = {
            "current_regime": reg["current_regime"],
            "current_probs": reg["current_probs"].tolist(),
            "summary": reg["summary_df"].to_dict(orient="records"),
            "dates": [d.strftime("%Y-%m-%d") for d in df_r["Date"]],
            "prices": df_r["Price"].tolist(),
            "states": df_r["State"].tolist(),
        }

    payload = {
        "regimes": reg_payload,
        "news": {
            "aggregate_score": news["aggregate_score"],
            "bullish_pct": news["bullish_pct"],
            "bearish_pct": news["bearish_pct"],
            "articles": news["articles"][:12],
        },
    }
    payload["verdict"] = ModuleVerdictEngine.build_verdict("ai", ticker, payload)
    return sanitize(payload)


@app.get("/api/orderflow/{ticker}")
def get_orderflow_positioning(ticker: str):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="1y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")
    engine = OrderFlowAndPositioningEngine(bundle)
    res = engine.analyze_order_flow()
    res["verdict"] = ModuleVerdictEngine.build_verdict("orderflow", ticker, res)
    return sanitize(res)


@app.get("/api/technical/{ticker}")
def get_technical_confluence(ticker: str):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="2y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")
    engine = TechnicalConfluenceEngine(bundle["history"])
    res = engine.analyze_technicals()
    res["verdict"] = ModuleVerdictEngine.build_verdict("technical", ticker, res)
    return sanitize(res)


@app.get("/api/macro/{ticker}")
def get_macro_radar(ticker: str):
    bundle = MarketDataLoader.fetch_company_bundle(ticker, period="2y")
    if bundle["history"].empty:
        raise HTTPException(status_code=404, detail="Ticker not found.")
    res = GlobalMacroAndBulletinEngine.compute_asset_macro_sensitivity(bundle["history"]["Close"])
    res["verdict"] = ModuleVerdictEngine.build_verdict("macro", ticker, res)
    return sanitize(res)