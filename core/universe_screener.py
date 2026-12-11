import pandas as pd
import numpy as np
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Callable, Optional
from core.data_loader import MarketDataLoader


class GlobalUniverseScreener:
    """Multi-Exchange Institutional Equity Screener & Cross-Sectional Factor Ranking Engine."""

    EXCHANGE_UNIVERSES: Dict[str, List[str]] = {
        "DAX 40 (Germany Blue-Chip)": [
            "SAP.DE", "SIE.DE", "ALV.DE", "DTE.DE", "AIR.DE", "MBG.DE", "BMW.DE", "VOW3.DE",
            "BAS.DE", "BAYN.DE", "MUV2.DE", "DB1.DE", "DBK.DE", "CBK.DE", "RHM.DE", "IFX.DE",
            "ADS.DE", "DHL.DE", "HEN3.DE", "MRK.DE", "FRE.DE", "FME.DE", "BEI.DE", "HEI.DE",
            "MTX.DE", "ENR.DE", "EOAN.DE", "RWE.DE", "VNA.DE", "SY1.DE", "SHL.DE", "ZAL.DE",
            "PAH3.DE", "P911.DE", "DTG.DE", "CON.DE", "HNR1.DE", "BNR.DE", "QIA.DE", "SRT3.DE"
        ],
        "MDAX (Germany Mid-Cap)": [
            "BOSS.DE", "LHA.DE", "TKA.DE", "KGX.DE", "LEG.DE", "EVK.DE", "LXS.DE", "FPE3.DE",
            "G1A.DE", "FRA.DE", "WAF.DE", "NEM.DE", "RAA.DE", "HAG.DE", "BC8.DE", "JEN.DE",
            "AIXA.DE", "AFX.DE", "HFG.DE", "EVD.DE", "GXI.DE", "TEG.DE", "AT1.DE", "DHER.DE",
            "KRN.DE", "NDX1.DE", "S92.DE", "SMHN.DE", "VBK.DE", "WCH.DE"
        ],
        "EURO STOXX 50 (Eurozone)": [
            "MC.PA", "OR.PA", "RMS.PA", "TTE.PA", "SAN.PA", "BNP.PA", "AI.PA", "SU.PA",
            "CS.PA", "DG.PA", "ASML.AS", "INGA.AS", "AD.AS", "PHIA.AS", "PRX.AS", "ITX.MC",
            "SAN.MC", "BBVA.MC", "IBE.MC", "ENEL.MI", "ISP.MI", "UCG.MI", "ENI.MI", "RACE.MI",
            "ABI.BR", "NOKIA.HE", "KNEBV.HE", "SAP.DE", "SIE.DE", "ALV.DE", "DTE.DE", "AIR.DE",
            "MBG.DE", "BMW.DE", "BAS.DE", "MUV2.DE", "IFX.DE", "ADS.DE", "DHL.DE", "DB1.DE"
        ],
        "NASDAQ 100 (US Tech & Growth)": [
            "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "GOOG", "AVGO", "TSLA", "COST",
            "NFLX", "AMD", "PEP", "ADBE", "LIN", "CSCO", "TMUS", "INTU", "QCOM", "TXN",
            "AMGN", "AMAT", "ISRG", "CMCSA", "HON", "BKNG", "VRTX", "LRCX", "SBUX", "PANW",
            "MU", "ADI", "KLAC", "MELI", "INTC", "GILD", "MDLZ", "ADP", "SNPS", "CDNS",
            "CRWD", "MAR", "REGN", "PYPL", "CTAS", "ORLY", "CSX", "NXPI", "ASML", "MRVL",
            "FTNT", "ADSK", "PCAR", "ABNB", "ROP", "MNST", "AEP", "CPRT", "PAYX", "CHTR",
            "ROST", "KDP", "MCHP", "FAST", "ODFL", "KHC", "DDOG", "EXC", "GEHC", "EA",
            "VRSK", "IDXX", "CSGP", "LULU", "BKR", "CTSH", "CCEP", "XEL", "ON", "FANG",
            "ANSS", "DXCM", "TTWO", "CDW", "ZS", "GFS", "ILMN", "MDB", "WBD", "MRNA"
        ],
        "S&P 500 Core (US Large-Cap)": [
            "AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "BRK-B", "LLY", "AVGO", "JPM",
            "TSLA", "WMT", "UNH", "XOM", "V", "MA", "PG", "JNJ", "COST", "HD",
            "ORCL", "MRK", "ABBV", "CVX", "BAC", "CRM", "NFLX", "KO", "AMD", "PEP",
            "TMO", "ACN", "LIN", "MCD", "CSCO", "ABT", "ADBE", "WFC", "DHR", "GE",
            "QCOM", "TXN", "PM", "INTU", "VZ", "AMGN", "IBM", "CAT", "ISRG", "NOW",
            "SPGI", "GS", "UBER", "PFE", "RTX", "UNP", "HON", "LOW", "AMAT", "NEE",
            "T", "BLK", "SYK", "ELV", "BKNG", "LMT", "C", "TJX", "SCHW", "DE",
            "VRTX", "MDT", "CB", "ADP", "MMC", "PLD", "GILD", "SBUX", "ADI", "LRCX",
            "CI", "BMY", "FI", "SO", "BSX", "MU", "REGN", "ZTS", "DUK", "ICE",
            "MO", "CME", "CL", "EQIX", "SHW", "KLAC", "WM", "ITW", "SNPS", "CDNS",
            "AON", "FCX", "MCK", "APH", "PNC", "USB", "MCO", "EMR", "ORLY", "MAR",
            "EOG", "SLB", "CSX", "GD", "NOC", "TDG", "APD", "ECL", "FDX", "TGT"
        ]
    }

    @classmethod
    def get_universe_tickers(cls, universe_name: str) -> List[str]:
        if universe_name == "S&P 500 Full Live (500+ Stocks)":
            try:
                tables = pd.read_html("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies")
                sp_tickers = tables[0]["Symbol"].str.replace(".", "-", regex=False).tolist()
                if len(sp_tickers) >= 400:
                    return sp_tickers
            except Exception:
                pass
            return cls.EXCHANGE_UNIVERSES["S&P 500 Core (US Large-Cap)"]

        if universe_name == "All Global Exchanges Combined (300+ Stocks)":
            combined = []
            for tickers in cls.EXCHANGE_UNIVERSES.values():
                combined.extend(tickers)
            return list(dict.fromkeys(combined))

        return cls.EXCHANGE_UNIVERSES.get(universe_name, cls.EXCHANGE_UNIVERSES["DAX 40 (Germany Blue-Chip)"])

    @staticmethod
    def compute_vectorized_market_screen(tickers: List[str], risk_free_rate: float = 0.042) -> pd.DataFrame:
        """Stage 1: Vectorized 1-Year Return, Volatility, Sharpe, Sortino, Drawdown & RSI across hundreds of stocks."""
        prices = MarketDataLoader.fetch_multi_asset_prices(tickers, period="1y")
        if prices.empty:
            return pd.DataFrame()

        log_ret = np.log(prices / prices.shift(1)).dropna(how="all")
        simple_ret = prices.pct_change().dropna(how="all")

        rows = []
        for col in prices.columns:
            s_price = prices[col].dropna()
            s_ret = simple_ret[col].dropna()
            if len(s_price) < 60:
                continue

            curr_p = float(s_price.iloc[-1])
            tot_ret = float((curr_p / s_price.iloc[0]) - 1.0)
            mom_3m = float((curr_p / s_price.iloc[-63]) - 1.0) if len(s_price) >= 63 else tot_ret
            mom_1m = float((curr_p / s_price.iloc[-21]) - 1.0) if len(s_price) >= 21 else tot_ret

            ann_vol = float(s_ret.std() * np.sqrt(252.0))
            downside = s_ret[s_ret < 0]
            down_vol = float(downside.std() * np.sqrt(252.0)) if len(downside) > 2 else ann_vol

            sharpe = (tot_ret - risk_free_rate) / ann_vol if ann_vol > 1e-6 else 0.0
            sortino = (tot_ret - risk_free_rate) / down_vol if down_vol > 1e-6 else 0.0

            roll_max = s_price.cummax()
            max_dd = float(((s_price - roll_max) / roll_max).min())
            dist_52w_high = float((curr_p / s_price.max()) - 1.0)

            # 14-day RSI
            delta = s_price.diff().tail(30)
            gain = delta.clip(lower=0).rolling(14).mean().iloc[-1]
            loss = (-delta.clip(upper=0)).rolling(14).mean().iloc[-1]
            rsi = float(100.0 - (100.0 / (1.0 + (gain / loss)))) if pd.notna(loss) and loss > 0 else 50.0

            rows.append({
                "Ticker": col,
                "Last Price": curr_p,
                "1Y Return": tot_ret,
                "3M Momentum": mom_3m,
                "1M Momentum": mom_1m,
                "Annual Volatility": ann_vol,
                "Sharpe Ratio": sharpe,
                "Sortino Ratio": sortino,
                "Max Drawdown": max_dd,
                "From 52W High": dist_52w_high,
                "RSI (14D)": rsi,
            })

        return pd.DataFrame(rows)

    @staticmethod
    def _fetch_single_fundamental_snapshot(ticker: str) -> Dict:
        try:
            info = yf.Ticker(ticker).info or {}
            return {
                "Ticker": ticker,
                "Company": info.get("shortName", ticker),
                "Sector": info.get("sector", "Unknown"),
                "Market Cap ($B)": (info.get("marketCap", 0) or 0) / 1e9,
                "Trailing P/E": info.get("trailingPE", np.nan),
                "Forward P/E": info.get("forwardPE", np.nan),
                "ROE": info.get("returnOnEquity", np.nan),
                "ROA": info.get("returnOnAssets", np.nan),
                "Operating Margin": info.get("operatingMargins", np.nan),
                "Current Ratio": info.get("currentRatio", np.nan),
                "Debt / Equity": info.get("debtToEquity", np.nan),
                "Revenue Growth": info.get("revenueGrowth", np.nan),
            }
        except Exception:
            return {"Ticker": ticker, "Company": ticker, "Sector": "Unknown"}

    @classmethod
    def enrich_with_fundamentals_parallel(
        cls,
        market_df: pd.DataFrame,
        max_workers: int = 12,
        progress_callback: Optional[Callable[[float, str], None]] = None
    ) -> pd.DataFrame:
        """Stage 2: Multi-threaded fundamental ingestion & Cross-Sectional Quant Factor Scoring."""
        tickers = market_df["Ticker"].tolist()
        total = len(tickers)
        fund_records = []

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {executor.submit(cls._fetch_single_fundamental_snapshot, t): t for t in tickers}
            completed = 0
            for future in as_completed(future_map):
                fund_records.append(future.result())
                completed += 1
                if progress_callback and (completed % 5 == 0 or completed == total):
                    progress_callback(completed / total, f"Analyzing fundamentals: {completed} / {total} companies")

        fund_df = pd.DataFrame(fund_records)
        merged = pd.merge(fund_df, market_df, on="Ticker", how="inner")

        # Cross-Sectional Multi-Factor Quant Score (0 to 100)
        # 1. Quality Factor (ROE + Operating Margin)
        q_roe = merged["ROE"].fillna(merged["ROE"].median()).rank(pct=True)
        q_margin = merged["Operating Margin"].fillna(merged["Operating Margin"].median()).rank(pct=True)
        quality_score = 0.5 * q_roe + 0.5 * q_margin

        # 2. Value Factor (Earnings Yield = 1 / Forward P/E)
        valid_pe = merged["Forward P/E"].where(merged["Forward P/E"] > 0, np.nan)
        earnings_yield = (1.0 / valid_pe).fillna(0.0)
        value_score = earnings_yield.rank(pct=True)

        # 3. Momentum & Risk-Adjusted Return Factor (Sharpe + 3M Momentum)
        mom_score = 0.6 * merged["Sharpe Ratio"].rank(pct=True) + 0.4 * merged["3M Momentum"].rank(pct=True)

        # 4. Low Volatility / Safety Factor
        low_vol_score = (1.0 - merged["Annual Volatility"].rank(pct=True))

        merged["Quant Factor Score"] = (
            0.30 * quality_score + 0.25 * value_score + 0.30 * mom_score + 0.15 * low_vol_score
        ) * 100.0

        return merged.sort_values(by="Quant Factor Score", ascending=False).reset_index(drop=True)