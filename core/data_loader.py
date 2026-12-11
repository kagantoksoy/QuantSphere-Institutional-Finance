import time
import urllib.request
import urllib.parse
import json
import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, List, Any


_CACHE_STORE: Dict[str, tuple[float, Any]] = {}


def _cache_get(key: str, ttl: int = 3600):
    entry = _CACHE_STORE.get(key)
    if entry and (time.time() - entry[0]) < ttl:
        return entry[1]
    return None


def _cache_set(key: str, value: Any):
    _CACHE_STORE[key] = (time.time(), value)


class MarketDataLoader:
    """Centralized market data, live autocomplete search, and financial statement ingestion layer."""

    POPULAR_TICKERS: List[Dict[str, str]] = [
        {"symbol": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "sector": "Technology"},
        {"symbol": "MSFT", "name": "Microsoft Corporation", "exchange": "NASDAQ", "sector": "Technology"},
        {"symbol": "NVDA", "name": "NVIDIA Corporation", "exchange": "NASDAQ", "sector": "Semiconductors"},
        {"symbol": "TSLA", "name": "Tesla, Inc.", "exchange": "NASDAQ", "sector": "Automotive & Energy"},
        {"symbol": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "sector": "Technology"},
        {"symbol": "AMZN", "name": "Amazon.com, Inc.", "exchange": "NASDAQ", "sector": "Consumer & Cloud"},
        {"symbol": "META", "name": "Meta Platforms, Inc.", "exchange": "NASDAQ", "sector": "Technology"},
        {"symbol": "JPM", "name": "JPMorgan Chase & Co.", "exchange": "NYSE", "sector": "Investment Banking"},
        {"symbol": "GS", "name": "Goldman Sachs Group, Inc.", "exchange": "NYSE", "sector": "Investment Banking"},
        {"symbol": "SAP.DE", "name": "SAP SE", "exchange": "XETRA", "sector": "Enterprise Software"},
        {"symbol": "SIE.DE", "name": "Siemens AG", "exchange": "XETRA", "sector": "Industrial Automation"},
        {"symbol": "ALV.DE", "name": "Allianz SE", "exchange": "XETRA", "sector": "Insurance & Asset Mgmt"},
        {"symbol": "DTE.DE", "name": "Deutsche Telekom AG", "exchange": "XETRA", "sector": "Telecommunications"},
        {"symbol": "MBG.DE", "name": "Mercedes-Benz Group AG", "exchange": "XETRA", "sector": "Automotive"},
        {"symbol": "BMW.DE", "name": "Bayerische Motoren Werke AG", "exchange": "XETRA", "sector": "Automotive"},
        {"symbol": "VOW3.DE", "name": "Volkswagen AG", "exchange": "XETRA", "sector": "Automotive"},
        {"symbol": "RHM.DE", "name": "Rheinmetall AG", "exchange": "XETRA", "sector": "Defense & Automotive"},
        {"symbol": "IFX.DE", "name": "Infineon Technologies AG", "exchange": "XETRA", "sector": "Semiconductors"},
        {"symbol": "BAS.DE", "name": "BASF SE", "exchange": "XETRA", "sector": "Chemicals"},
        {"symbol": "DBK.DE", "name": "Deutsche Bank AG", "exchange": "XETRA", "sector": "Banking"},
        {"symbol": "ADS.DE", "name": "adidas AG", "exchange": "XETRA", "sector": "Consumer Goods"},
        {"symbol": "AIR.DE", "name": "Airbus SE", "exchange": "XETRA", "sector": "Aerospace"},
        {"symbol": "ASML.AS", "name": "ASML Holding N.V.", "exchange": "EURONEXT", "sector": "Semiconductors"},
        {"symbol": "MC.PA", "name": "LVMH Moet Hennessy Louis Vuitton", "exchange": "EURONEXT", "sector": "Luxury Goods"},
    ]

    @classmethod
    def search_tickers(cls, query: str) -> List[Dict[str, str]]:
        q = query.strip()
        if not q:
            return cls.POPULAR_TICKERS[:10]

        q_low = q.lower()
        local_matches = [
            item for item in cls.POPULAR_TICKERS
            if q_low in item["symbol"].lower() or q_low in item["name"].lower()
        ]

        cache_key = f"search:{q_low}"
        cached = _cache_get(cache_key, ttl=86400)
        if cached is not None:
            return cached

        remote_matches: List[Dict[str, str]] = []
        try:
            encoded_q = urllib.parse.quote(q)
            url = f"https://query2.finance.yahoo.com/v1/finance/search?q={encoded_q}&quotesCount=8&newsCount=0"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for quote in data.get("quotes", []):
                    sym = quote.get("symbol", "")
                    if not sym or quote.get("quoteType") not in ("EQUITY", "ETF", "INDEX"):
                        continue
                    remote_matches.append({
                        "symbol": sym,
                        "name": quote.get("shortname") or quote.get("longname") or sym,
                        "exchange": quote.get("exchDisp") or quote.get("exchange") or "GLOBAL",
                        "sector": quote.get("sectorDisp") or quote.get("quoteType") or "Equity",
                    })
        except Exception:
            pass

        seen = set()
        merged = []
        for item in local_matches + remote_matches:
            if item["symbol"] not in seen:
                seen.add(item["symbol"])
                merged.append(item)
            if len(merged) >= 10:
                break

        _cache_set(cache_key, merged)
        return merged

    @staticmethod
    def fetch_company_bundle(ticker: str, period: str = "5y") -> Dict:
        ticker = ticker.strip().upper()
        cache_key = f"bundle:{ticker}:{period}"
        cached = _cache_get(cache_key, ttl=1800)
        if cached is not None:
            return cached

        company = yf.Ticker(ticker)
        info = company.info or {}
        bs = company.balance_sheet if company.balance_sheet is not None else pd.DataFrame()
        inc = company.income_stmt if company.income_stmt is not None else pd.DataFrame()
        cf = company.cashflow if company.cashflow is not None else pd.DataFrame()
        hist = company.history(period=period, auto_adjust=True)

        if not hist.empty and hist.index.tz is not None:
            hist.index = hist.index.tz_localize(None)

        bundle = {
            "ticker": ticker,
            "info": info,
            "balance_sheet": bs,
            "income_stmt": inc,
            "cashflow": cf,
            "history": hist,
        }
        if not hist.empty:
            _cache_set(cache_key, bundle)
        return bundle

    @staticmethod
    def fetch_multi_asset_prices(tickers: List[str], period: str = "3y") -> pd.DataFrame:
        clean_tickers = list(dict.fromkeys([t.strip().upper() for t in tickers if t.strip()]))
        if not clean_tickers:
            return pd.DataFrame()

        cache_key = f"multi:{','.join(sorted(clean_tickers))}:{period}"
        cached = _cache_get(cache_key, ttl=1800)
        if cached is not None:
            return cached

        raw = yf.download(clean_tickers, period=period, auto_adjust=True, progress=False)
        if raw.empty:
            return pd.DataFrame()

        if isinstance(raw.columns, pd.MultiIndex):
            if "Close" in raw.columns.get_level_values(0):
                close_df = raw["Close"].copy()
            else:
                close_df = raw.xs(raw.columns.levels[0][0], axis=1, level=0).copy()
        else:
            if "Close" in raw.columns:
                close_df = raw[["Close"]].copy()
                close_df.columns = [clean_tickers[0]]
            else:
                close_df = raw.copy()

        if close_df.index.tz is not None:
            close_df.index = close_df.index.tz_localize(None)

        result = close_df.dropna(how="all").ffill().dropna()
        if not result.empty:
            _cache_set(cache_key, result)
        return result

    @staticmethod
    def fetch_live_risk_free_rate(default_rate: float = 0.042) -> float:
        cached = _cache_get("rf_rate", ttl=3600)
        if cached is not None:
            return cached
        try:
            tnx = yf.Ticker("^TNX").history(period="5d")
            if not tnx.empty:
                latest_yield = float(tnx["Close"].dropna().iloc[-1]) / 100.0
                if 0.0 <= latest_yield <= 0.20:
                    val = round(latest_yield, 4)
                    _cache_set("rf_rate", val)
                    return val
        except Exception:
            pass
        return default_rate

    @staticmethod
    def get_statement_value(
        df: pd.DataFrame,
        aliases: List[str],
        col_idx: int = 0,
        default: float = 0.0
    ) -> float:
        if df is None or df.empty or df.shape[1] <= col_idx:
            return default

        col_data = df.iloc[:, col_idx]
        index_lower = {str(idx).lower().strip(): idx for idx in df.index}

        for alias in aliases:
            key = alias.lower().strip()
            if key in index_lower:
                val = col_data.loc[index_lower[key]]
                if pd.notna(val):
                    return float(val)
        return default