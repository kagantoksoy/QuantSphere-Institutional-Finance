import time
import numpy as np
import pandas as pd
import yfinance as yf
from typing import Dict, List


_MACRO_CACHE: Dict[str, tuple[float, object]] = {}


class GlobalMacroAndBulletinEngine:
    """Live Global & European Market Indices, Macro Factor Betas & Bilingual (EN/DE) Policy Bulletins."""

    GLOBAL_BENCHMARKS = [
        {"symbol": "^GSPC", "name": "S&P 500", "region": "US"},
        {"symbol": "^NDX", "name": "NASDAQ 100", "region": "US Tech"},
        {"symbol": "^GDAXI", "name": "DAX 40", "region": "Germany"},
        {"symbol": "^STOXX50E", "name": "EURO STOXX 50", "region": "Eurozone"},
        {"symbol": "^FTSE", "name": "FTSE 100", "region": "UK"},
        {"symbol": "^N225", "name": "NIKKEI 225", "region": "Japan"},
        {"symbol": "^VIX", "name": "VIX Volatility", "region": "Risk"},
        {"symbol": "^TNX", "name": "US 10Y Yield", "region": "Rates %"},
        {"symbol": "GC=F", "name": "Gold Spot", "region": "Commodity"},
        {"symbol": "BZ=F", "name": "Brent Crude", "region": "Energy"},
        {"symbol": "EURUSD=X", "name": "EUR / USD", "region": "FX"},
    ]

    MACRO_BULLETINS = {
        "en": [
            {
                "category": "GLOBAL MONETARY POLICY (FED & ECB)",
                "impact": "HIGH IMPACT",
                "title": "Central Bank Rate Trajectory & Real Yield Discounting",
                "summary": "Movements in US 10-Year Treasury and German Bund yields directly govern equity discount rates (WACC). Falling real yields expand valuation multiples for growth equities, while sticky inflation compresses high-duration assets.",
            },
            {
                "category": "EUROZONE & GERMANY INDUSTRIAL BULLETIN (DAX / XETRA)",
                "impact": "HIGH IMPACT",
                "title": "Eurozone Manufacturing PMI, Energy Costs & Export Competitiveness",
                "summary": "German industrial orders, PMI surveys, and Brent crude prices shape margin expectations across European industrials, chemicals, and automotive leaders (SAP, Siemens, Mercedes-Benz, BASF). EUR/USD fluctuations directly affect exporter earnings translation.",
            },
            {
                "category": "GLOBAL RISK APPETITE (VIX & SYSTEMIC LIQUIDITY)",
                "impact": "CRITICAL SIGNAL",
                "title": "VIX Volatility Regimes & Institutional Risk-On / Risk-Off Flows",
                "summary": "A VIX reading below 18 supports systematic institutional long positioning and tight credit spreads. Spikes above 25 trigger volatility-targeting de-leveraging across quantitative funds.",
            },
            {
                "category": "COMMODITIES & SUPPLY CHAIN DYNAMICS",
                "impact": "MODERATE-HIGH",
                "title": "Energy Input Costs, Precious Metals & Geopolitical Hedging",
                "summary": "Brent crude and industrial metal prices act as leading indicators for global manufacturing demand and input cost inflation across cyclical sectors.",
            },
        ],
        "de": [
            {
                "category": "GLOBALE GELDPOLITIK (FED & EZB)",
                "impact": "HOHER EINFLUSS",
                "title": "Leitzinspfad der Zentralbanken & Realzins-Diskontierung",
                "summary": "Renditebewegungen bei US-Staatsanleihen (10J) und Bundesanleihen bestimmen unmittelbar die Kapitalkosten (WACC). Sinkende Realzinsen stützen Wachstumswerte, während hartnäckige Inflation Bewertungsmultiplikatoren belastet.",
            },
            {
                "category": "EUROZONE & DEUTSCHLAND KONJUNKTURBERICHT (DAX / XETRA)",
                "impact": "HOHER EINFLUSS",
                "title": "Einkaufsmanagerindex (PMI), Energiekosten & Exportwettbewerbsfähigkeit",
                "summary": "Deutsche Industrieaufträge, PMI-Daten und Brent-Ölpreise prägen die Margenerwartungen europäischer Industrie-, Chemie- und Automobilwerte (SAP, Siemens, Mercedes-Benz, BASF). Der EUR/USD-Kurs beeinflusst direkt die Währungsumrechnung der Exporteure.",
            },
            {
                "category": "GLOBALER RISIKOAPPETIT (VIX & LIQUIDITÄT)",
                "impact": "KRITISCHES SIGNAL",
                "title": "VIX-Volatilitätsregime & Institutionelle Kapitalflüsse",
                "summary": "Ein VIX unter 18 signalisiert ein stabiles Risk-On-Umfeld für institutionelle Long-Positionierungen. Anstiege über 25 lösen systematischen Risikoabbau bei quantitativen Fonds aus.",
            },
            {
                "category": "ROHSTOFFE & LIEFERKETTENDYNAMIK",
                "impact": "MITTEL-HOCH",
                "title": "Energiepreise, Edelmetalle & Geopolitische Absicherung",
                "summary": "Brent-Rohöl und Industriemetalle dienen als Frühindikatoren für die globale Industrienachfrage sowie den Kostendruck zyklischer Unternehmen.",
            },
        ],
    }

    @classmethod
    def get_live_ticker_tape(cls) -> List[Dict]:
        cached = _MACRO_CACHE.get("tape_v2")
        if cached and (time.time() - cached[0]) < 600:
            return cached[1]  # type: ignore

        symbols = [item["symbol"] for item in cls.GLOBAL_BENCHMARKS]
        results = []
        try:
            raw = yf.download(symbols, period="5d", auto_adjust=True, progress=False)
            close_df = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw
            for item in cls.GLOBAL_BENCHMARKS:
                sym = item["symbol"]
                if sym in close_df.columns:
                    s = close_df[sym].dropna()
                    if len(s) >= 2:
                        last_val = float(s.iloc[-1])
                        prev_val = float(s.iloc[-2])
                        chg_pct = ((last_val / prev_val) - 1.0) * 100.0 if prev_val != 0 else 0.0
                        results.append({
                            "symbol": sym,
                            "name": item["name"],
                            "region": item["region"],
                            "price": round(last_val, 2),
                            "change_pct": round(chg_pct, 2),
                        })
        except Exception:
            pass

        if results:
            _MACRO_CACHE["tape_v2"] = (time.time(), results)
        return results

    @classmethod
    def compute_asset_macro_sensitivity(cls, asset_close: pd.Series) -> Dict:
        macro_syms = ["^GSPC", "^GDAXI", "^VIX", "BZ=F", "^TNX"]
        labels = {
            "^GSPC": {"en": "US Equities (S&P 500)", "de": "US-Aktienmarkt (S&P 500)"},
            "^GDAXI": {"en": "European Equities (DAX 40)", "de": "Europäischer Markt (DAX 40)"},
            "^VIX": {"en": "Volatility Index (VIX)", "de": "Volatilitätsindex (VIX)"},
            "BZ=F": {"en": "Brent Crude Oil (Energy)", "de": "Brent-Rohöl (Energie)"},
            "^TNX": {"en": "US 10Y Treasury Yield", "de": "US-10J-Staatsanleiherendite"},
        }
        betas = []
        try:
            raw = yf.download(macro_syms, period="1y", auto_adjust=True, progress=False)["Close"]
            asset_ret = np.log(asset_close / asset_close.shift(1)).dropna()
            asset_ret.index = asset_ret.index.tz_localize(None)

            for sym in macro_syms:
                if sym not in raw.columns:
                    continue
                m_s = raw[sym].dropna()
                m_s.index = m_s.index.tz_localize(None)
                m_ret = m_s.pct_change().dropna()
                aligned = pd.concat([asset_ret, m_ret], axis=1, join="inner").dropna()
                if len(aligned) > 30:
                    cov = np.cov(aligned.iloc[:, 0], aligned.iloc[:, 1])[0, 1]
                    var = np.var(aligned.iloc[:, 1])
                    beta_val = float(cov / var) if var > 1e-10 else 0.0
                    corr_val = float(aligned.iloc[:, 0].corr(aligned.iloc[:, 1]))
                    betas.append({
                        "factor": labels[sym],
                        "symbol": sym,
                        "beta": round(beta_val, 3),
                        "correlation": round(corr_val, 2),
                    })
        except Exception:
            pass

        live_headlines = []
        for idx_sym, tag in [("^GSPC", "GLOBAL MARKETS"), ("^GDAXI", "EUROPE / DAX")]:
            try:
                news_items = yf.Ticker(idx_sym).news or []
                for n in news_items[:3]:
                    content = n.get("content", n)
                    title = content.get("title") or n.get("title")
                    canon = content.get("canonicalUrl", {})
                    link = canon.get("url") if isinstance(canon, dict) else n.get("link", "#")
                    if title:
                        live_headlines.append({"tag": tag, "title": title, "link": link})
            except Exception:
                pass

        return {
            "ticker_tape": cls.get_live_ticker_tape(),
            "macro_betas": betas,
            "bulletins": cls.MACRO_BULLETINS,
            "live_headlines": live_headlines,
        }