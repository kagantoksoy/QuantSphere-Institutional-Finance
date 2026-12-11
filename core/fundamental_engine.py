import numpy as np
import pandas as pd
from typing import Dict, Tuple, List
from core.data_loader import MarketDataLoader


class FundamentalEngine:
    """Institutional corporate accounting, forensic quality, and intrinsic DCF engine."""

    def __init__(self, bundle: Dict, risk_free_rate: float = 0.042):
        self.info = bundle["info"]
        self.bs = bundle["balance_sheet"]
        self.inc = bundle["income_stmt"]
        self.cf = bundle["cashflow"]
        self.rf = risk_free_rate
        self.loader = MarketDataLoader

    def compute_dupont_analysis(self) -> Dict[str, float]:
        net_income = self.loader.get_statement_value(self.inc, ["Net Income", "Net Income Common Stockholders"], 0)
        ebt = self.loader.get_statement_value(self.inc, ["Pretax Income", "EBT"], 0)
        ebit = self.loader.get_statement_value(self.inc, ["EBIT", "Operating Income"], 0)
        revenue = self.loader.get_statement_value(self.inc, ["Total Revenue", "Operating Revenue"], 0)
        assets = self.loader.get_statement_value(self.bs, ["Total Assets"], 0)
        equity = self.loader.get_statement_value(
            self.bs, ["Stockholders Equity", "Total Stockholder Equity", "Common Stock Equity"], 0
        )

        if any(x == 0 for x in [ebt, ebit, revenue, assets, equity]):
            return {}

        tax_burden = net_income / ebt
        interest_burden = ebt / ebit
        operating_margin = ebit / revenue
        asset_turnover = revenue / assets
        equity_multiplier = assets / equity
        roe_dupont = tax_burden * interest_burden * operating_margin * asset_turnover * equity_multiplier

        return {
            "Tax Burden (NI / EBT)": tax_burden,
            "Interest Burden (EBT / EBIT)": interest_burden,
            "Operating Margin (EBIT / Rev)": operating_margin,
            "Asset Turnover (Rev / Assets)": asset_turnover,
            "Equity Multiplier (Assets / Eq)": equity_multiplier,
            "DuPont Implied ROE": roe_dupont,
        }

    def compute_altman_z_score(self) -> Tuple[float, str, pd.DataFrame]:
        assets = self.loader.get_statement_value(self.bs, ["Total Assets"], 0)
        liab = self.loader.get_statement_value(
            self.bs, ["Total Liabilities Net Minority Interest", "Total Liab"], 0
        )
        curr_assets = self.loader.get_statement_value(self.bs, ["Current Assets", "Total Current Assets"], 0)
        curr_liab = self.loader.get_statement_value(self.bs, ["Current Liabilities", "Total Current Liabilities"], 0)
        wc = self.loader.get_statement_value(self.bs, ["Working Capital"], 0, default=(curr_assets - curr_liab))
        retained = self.loader.get_statement_value(self.bs, ["Retained Earnings"], 0)
        ebit = self.loader.get_statement_value(self.inc, ["EBIT", "Operating Income"], 0)
        revenue = self.loader.get_statement_value(self.inc, ["Total Revenue"], 0)
        mkt_cap = float(self.info.get("marketCap", 0) or 0)

        if assets <= 0 or liab <= 0:
            return np.nan, "Insufficient Data", pd.DataFrame()

        x1 = wc / assets
        x2 = retained / assets
        x3 = ebit / assets
        x4 = mkt_cap / liab
        x5 = revenue / assets

        z_score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5

        if z_score >= 2.99:
            zone = "Safe Zone (> 2.99)"
        elif z_score >= 1.81:
            zone = "Grey Zone (1.81 - 2.99)"
        else:
            zone = "Distress Zone (< 1.81)"

        breakdown = pd.DataFrame({
            "Component": [
                "X1: Working Capital / Total Assets",
                "X2: Retained Earnings / Total Assets",
                "X3: EBIT / Total Assets",
                "X4: Market Cap / Total Liabilities",
                "X5: Revenue / Total Assets",
            ],
            "Raw Ratio": [x1, x2, x3, x4, x5],
            "Weight": [1.2, 1.4, 3.3, 0.6, 1.0],
            "Weighted Contribution": [1.2 * x1, 1.4 * x2, 3.3 * x3, 0.6 * x4, 1.0 * x5],
        })

        return z_score, zone, breakdown

    def compute_piotroski_f_score(self) -> Tuple[int, pd.DataFrame]:
        if self.bs.shape[1] < 2 or self.inc.shape[1] < 2 or self.cf.shape[1] < 1:
            return -1, pd.DataFrame()

        ni_0 = self.loader.get_statement_value(self.inc, ["Net Income"], 0)
        ni_1 = self.loader.get_statement_value(self.inc, ["Net Income"], 1)
        ta_0 = self.loader.get_statement_value(self.bs, ["Total Assets"], 0, 1.0)
        ta_1 = self.loader.get_statement_value(self.bs, ["Total Assets"], 1, 1.0)
        ocf_0 = self.loader.get_statement_value(
            self.cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], 0
        )

        roa_0, roa_1 = ni_0 / ta_0, ni_1 / ta_1

        ltd_0 = self.loader.get_statement_value(self.bs, ["Long Term Debt"], 0) / ta_0
        ltd_1 = self.loader.get_statement_value(self.bs, ["Long Term Debt"], 1) / ta_1

        ca_0 = self.loader.get_statement_value(self.bs, ["Current Assets"], 0)
        cl_0 = self.loader.get_statement_value(self.bs, ["Current Liabilities"], 0, 1.0)
        ca_1 = self.loader.get_statement_value(self.bs, ["Current Assets"], 1)
        cl_1 = self.loader.get_statement_value(self.bs, ["Current Liabilities"], 1, 1.0)
        cr_0, cr_1 = ca_0 / cl_0, ca_1 / cl_1

        sh_0 = self.loader.get_statement_value(self.bs, ["Share Issued", "Ordinary Shares Number"], 0)
        sh_1 = self.loader.get_statement_value(self.bs, ["Share Issued", "Ordinary Shares Number"], 1)

        rev_0 = self.loader.get_statement_value(self.inc, ["Total Revenue"], 0, 1.0)
        rev_1 = self.loader.get_statement_value(self.inc, ["Total Revenue"], 1, 1.0)
        gp_0 = self.loader.get_statement_value(self.inc, ["Gross Profit"], 0)
        gp_1 = self.loader.get_statement_value(self.inc, ["Gross Profit"], 1)
        gm_0, gm_1 = gp_0 / rev_0, gp_1 / rev_1

        at_0, at_1 = rev_0 / ta_0, rev_1 / ta_1

        checks = [
            ("Profitability", "Positive Return on Assets (ROA > 0)", roa_0 > 0),
            ("Profitability", "Positive Operating Cash Flow (OCF > 0)", ocf_0 > 0),
            ("Profitability", "Improving ROA (ROA_t > ROA_{t-1})", roa_0 > roa_1),
            ("Profitability", "Accruals Quality (OCF > Net Income)", ocf_0 > ni_0),
            ("Leverage/Liquidity", "Lower Long-Term Debt Ratio", ltd_0 <= ltd_1),
            ("Leverage/Liquidity", "Higher Current Ratio", cr_0 > cr_1),
            ("Leverage/Liquidity", "No Share Dilution", sh_0 <= sh_1),
            ("Operating Efficiency", "Higher Gross Margin", gm_0 > gm_1),
            ("Operating Efficiency", "Higher Asset Turnover", at_0 > at_1),
        ]

        df_checks = pd.DataFrame(checks, columns=["Category", "Accounting Signal", "Passed"])
        df_checks["Points"] = df_checks["Passed"].astype(int)
        return int(df_checks["Points"].sum()), df_checks

    def compute_beneish_m_score(self) -> Tuple[float, str]:
        """Forensic accounting model to detect potential earnings manipulation (M > -1.78 indicates risk)."""
        if self.bs.shape[1] < 2 or self.inc.shape[1] < 2 or self.cf.shape[1] < 1:
            return np.nan, "Insufficient Multi-Year Data"

        rec_0 = self.loader.get_statement_value(self.bs, ["Accounts Receivable", "Receivables"], 0)
        rec_1 = self.loader.get_statement_value(self.bs, ["Accounts Receivable", "Receivables"], 1, 1.0)
        rev_0 = self.loader.get_statement_value(self.inc, ["Total Revenue"], 0, 1.0)
        rev_1 = self.loader.get_statement_value(self.inc, ["Total Revenue"], 1, 1.0)

        gp_0 = self.loader.get_statement_value(self.inc, ["Gross Profit"], 0)
        gp_1 = self.loader.get_statement_value(self.inc, ["Gross Profit"], 1)

        ca_0 = self.loader.get_statement_value(self.bs, ["Current Assets"], 0)
        ca_1 = self.loader.get_statement_value(self.bs, ["Current Assets"], 1)
        ppe_0 = self.loader.get_statement_value(self.bs, ["Net PPE", "Property Plant Equipment Net"], 0)
        ppe_1 = self.loader.get_statement_value(self.bs, ["Net PPE", "Property Plant Equipment Net"], 1)
        ta_0 = self.loader.get_statement_value(self.bs, ["Total Assets"], 0, 1.0)
        ta_1 = self.loader.get_statement_value(self.bs, ["Total Assets"], 1, 1.0)

        dep_0 = self.loader.get_statement_value(self.cf, ["Depreciation And Amortization", "Depreciation"], 0)
        dep_1 = self.loader.get_statement_value(self.cf, ["Depreciation And Amortization", "Depreciation"], 1)

        sga_0 = self.loader.get_statement_value(self.inc, ["Selling General And Administration"], 0)
        sga_1 = self.loader.get_statement_value(self.inc, ["Selling General And Administration"], 1)

        ni_0 = self.loader.get_statement_value(self.inc, ["Net Income"], 0)
        ocf_0 = self.loader.get_statement_value(self.cf, ["Operating Cash Flow"], 0)

        tl_0 = self.loader.get_statement_value(self.bs, ["Total Liabilities Net Minority Interest"], 0)
        tl_1 = self.loader.get_statement_value(self.bs, ["Total Liabilities Net Minority Interest"], 1, 1.0)

        dsri = (rec_0 / rev_0) / max((rec_1 / rev_1), 1e-6)
        gmi = (gp_1 / rev_1) / max((gp_0 / rev_0), 1e-6) if gp_0 > 0 else 1.0
        aq_0 = 1.0 - ((ca_0 + ppe_0) / ta_0)
        aq_1 = 1.0 - ((ca_1 + ppe_1) / ta_1)
        aqi = aq_0 / aq_1 if abs(aq_1) > 1e-6 else 1.0
        sgi = rev_0 / rev_1
        depi = (dep_1 / max(dep_1 + ppe_1, 1.0)) / max((dep_0 / max(dep_0 + ppe_0, 1.0)), 1e-6) if dep_0 > 0 else 1.0
        sgai = (sga_0 / rev_0) / max((sga_1 / rev_1), 1e-6) if sga_1 > 0 else 1.0
        lvgi = (tl_0 / ta_0) / max((tl_1 / ta_1), 1e-6)
        tata = (ni_0 - ocf_0) / ta_0

        m_score = (
            -4.84
            + 0.920 * dsri
            + 0.528 * gmi
            + 0.404 * aqi
            + 0.892 * sgi
            + 0.115 * depi
            - 0.172 * sgai
            + 4.679 * tata
            - 0.327 * lvgi
        )

        status = "Low Manipulation Risk (M <= -1.78)" if m_score <= -1.78 else "Elevated Manipulation Flag (M > -1.78)"
        return m_score, status

    def compute_dcf_valuation(
        self,
        fcf_growth: float = 0.08,
        terminal_growth: float = 0.025,
        erp: float = 0.055
    ) -> Dict:
        fcf = self.loader.get_statement_value(self.cf, ["Free Cash Flow"], 0)
        if fcf == 0:
            ocf = self.loader.get_statement_value(self.cf, ["Operating Cash Flow"], 0)
            capex = abs(self.loader.get_statement_value(self.cf, ["Capital Expenditure"], 0))
            fcf = ocf - capex

        mkt_cap = float(self.info.get("marketCap", 0) or 0)
        total_debt = self.loader.get_statement_value(self.bs, ["Total Debt"], 0)
        cash = self.loader.get_statement_value(
            self.bs, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"], 0
        )
        shares = float(self.info.get("sharesOutstanding", 0) or 0)
        current_price = float(self.info.get("currentPrice", self.info.get("regularMarketPrice", 0)) or 0)
        beta = float(self.info.get("beta", 1.0) or 1.0)

        if fcf <= 0 or shares <= 0 or mkt_cap <= 0:
            return {}

        cost_of_equity = self.rf + beta * erp
        int_exp = abs(self.loader.get_statement_value(self.inc, ["Interest Expense"], 0))
        cost_of_debt = np.clip(int_exp / total_debt, 0.02, 0.12) if total_debt > 0 else 0.045
        tax_rate = 0.25

        total_cap = mkt_cap + total_debt
        wacc = (mkt_cap / total_cap) * cost_of_equity + (total_debt / total_cap) * cost_of_debt * (1 - tax_rate)
        wacc = max(wacc, terminal_growth + 0.015)

        def intrinsic_price(disc_rate: float, term_g: float) -> float:
            proj_fcfs = [fcf * ((1 + fcf_growth) ** t) for t in range(1, 6)]
            pv_fcfs = sum(cf_t / ((1 + disc_rate) ** t) for t, cf_t in enumerate(proj_fcfs, start=1))
            term_val = (proj_fcfs[-1] * (1 + term_g)) / (disc_rate - term_g)
            pv_term = term_val / ((1 + disc_rate) ** 5)
            enterprise_val = pv_fcfs + pv_term
            equity_val = enterprise_val + cash - total_debt
            return max(equity_val / shares, 0.0)

        fair_value = intrinsic_price(wacc, terminal_growth)
        upside = ((fair_value - current_price) / current_price) * 100 if current_price > 0 else 0.0

        wacc_grid = [round(wacc + d, 4) for d in [-0.015, -0.0075, 0.0, 0.0075, 0.015] if (wacc + d) > (terminal_growth + 0.02)]
        tg_grid = [round(terminal_growth + d, 4) for d in [-0.01, -0.005, 0.0, 0.005, 0.01] if (terminal_growth + d) >= 0.0]

        sens_matrix = pd.DataFrame(
            [[intrinsic_price(w, g) for g in tg_grid] for w in wacc_grid],
            index=[f"WACC {w*100:.2f}%" for w in wacc_grid],
            columns=[f"g {g*100:.2f}%" for g in tg_grid]
        )

        return {
            "base_fcf": fcf,
            "wacc": wacc,
            "cost_of_equity": cost_of_equity,
            "fair_value": fair_value,
            "current_price": current_price,
            "upside_pct": upside,
            "sensitivity_matrix": sens_matrix,
        }