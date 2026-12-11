from typing import Dict


LEGAL_DISCLAIMER = {
    "en": (
        "REGULATORY & LEGAL NOTICE (SEC / BaFin / MiFID II): All quantitative scores, Pros & Cons assessments, "
        "and Buyer (Long) / Seller (Short) market perspectives displayed herein are generated strictly from statistical "
        "models applied to public market data. Nothing on this platform constitutes investment advice, a solicitation, "
        "or a recommendation to buy or sell any financial instrument."
    ),
    "de": (
        "RECHTLICHER HINWEIS (BaFin / MiFID II / SEC): Alle dargestellten quantitativen Kennzahlen, Vor- und Nachteile "
        "(Pros & Cons) sowie Käufer- (Long) und Verkäufer-Perspektiven (Short) basieren ausschließlich auf statistischen "
        "Modellen öffentlich zugänglicher Marktdaten. Diese Informationen stellen keine Anlageberatung, Empfehlung oder "
        "Aufforderung zum Kauf oder Verkauf von Finanzinstrumenten dar."
    ),
}


class ModuleVerdictEngine:
    """Generates bilingual (EN/DE) module descriptions, stock-specific Pros/Cons & Buyer/Seller perspectives."""

    @staticmethod
    def build_verdict(module_key: str, ticker: str, data: Dict) -> Dict:
        t = ticker.upper()

        if module_key == "fundamental":
            ov = data.get("overview", {})
            z = data.get("altman", {}).get("z_score")
            f = data.get("piotroski", {}).get("f_score", -1)
            dcf = data.get("dcf") or {}
            upside = dcf.get("upside_pct")
            roe = ov.get("roe")

            pros_en, cons_en = [], []
            pros_de, cons_de = [], []

            if isinstance(upside, (int, float)):
                if upside > 10:
                    pros_en.append(f"DCF intrinsic valuation indicates a +{upside:.1f}% upside margin of safety relative to spot price.")
                    pros_de.append(f"Die DCF-Unternehmensbewertung zeigt ein Aufwärtspotenzial von +{upside:.1f}% gegenüber dem aktuellen Kurs.")
                elif upside < -10:
                    cons_en.append(f"Current market price trades at a {abs(upside):.1f}% premium above DCF intrinsic fair value.")
                    cons_de.append(f"Der aktuelle Marktpreis notiert {abs(upside):.1f}% über dem inneren DCF-Wert (Bewertungsaufschlag).")

            if isinstance(z, (int, float)):
                if z >= 2.99:
                    pros_en.append(f"Altman Z-Score ({z:.2f}) sits firmly in the Safe Zone, indicating strong balance-sheet solvency.")
                    pros_de.append(f"Der Altman Z-Score ({z:.2f}) liegt in der sicheren Zone und bestätigt eine solide Bilanzstabilität.")
                elif z < 1.81:
                    cons_en.append(f"Altman Z-Score ({z:.2f}) falls below the distress threshold, signaling elevated leverage risk.")
                    cons_de.append(f"Der Altman Z-Score ({z:.2f}) liegt unter der kritischen Schwelle und weist auf erhöhte Verschuldungsrisiken hin.")

            if isinstance(f, int) and f >= 0:
                if f >= 7:
                    pros_en.append(f"Piotroski F-Score ({f}/9) confirms robust profitability and cash-flow conversion quality.")
                    pros_de.append(f"Der Piotroski F-Score ({f}/9) bestätigt hohe Ertragskraft und Cashflow-Qualität.")
                elif f <= 3:
                    cons_en.append(f"Piotroski F-Score ({f}/9) reflects weak operating momentum and margin pressure.")
                    cons_de.append(f"Der Piotroski F-Score ({f}/9) deutet auf schwache operative Dynamik und Margendruck hin.")

            if isinstance(roe, (int, float)):
                if roe > 0.15:
                    pros_en.append(f"Return on Equity (ROE: {roe*100:.1f}%) exceeds institutional cost of capital benchmarks.")
                    pros_de.append(f"Die Eigenkapitalrendite (ROE: {roe*100:.1f}%) übertrifft institutionelle Kapitalkosten-Benchmarks.")
                elif roe < 0.05:
                    cons_en.append(f"Return on Equity (ROE: {roe*100:.1f}%) remains subdued relative to equity risk.")
                    cons_de.append(f"Die Eigenkapitalrendite (ROE: {roe*100:.1f}%) bleibt im Verhältnis zum Eigenkapitalrisiko niedrig.")

            if not pros_en:
                pros_en.append("Core balance-sheet multiples remain broadly aligned with sector medians.")
                pros_de.append("Die zentralen Bilanzkennzahlen bewegen sich weitgehend im Rahmen des Branchendurchschnitts.")
            if not cons_en:
                cons_en.append("Valuation sensitivity remains exposed to WACC discount rate shifts and terminal growth assumptions.")
                cons_de.append("Die Bewertung reagiert empfindlich auf Veränderungen des WACC-Diskontierungszinssatzes.")

            tone = "bullish" if len(pros_en) > len(cons_en) and (upside is None or upside > 0) else ("bearish" if len(cons_en) > len(pros_en) else "neutral")
            status = {
                "en": "FUNDAMENTALLY STRONG / UNDERVALUED" if tone == "bullish" else ("PREMIUM VALUATION / BALANCE-SHEET PRESSURE" if tone == "bearish" else "BALANCED VALUATION"),
                "de": "FUNDAMENTAL STARK / UNTERBEWERTET" if tone == "bullish" else ("AMBITIONIERT BEWERTET / BILANZDRUCK" if tone == "bearish" else "AUSGEWOGENE BEWERTUNG"),
            }

            return {
                "what_it_does": {
                    "en": "Evaluates balance-sheet solvency, accounting integrity (Altman Z, Piotroski F, Beneish M, DuPont ROE), and 5-Year Discounted Cash Flow (DCF) intrinsic fair value.",
                    "de": "Analysiert Bilanzstabilität, Rechnungslegungsqualität (Altman Z, Piotroski F, Beneish M, DuPont ROE) sowie den inneren Unternehmenswert mittels 5-Jahres-DCF-Modell.",
                },
                "status": status,
                "tone": tone,
                "pros": {"en": pros_en, "de": pros_de},
                "cons": {"en": cons_en, "de": cons_de},
                "buyer_view": {
                    "en": f"Buyers (Long) focus on {t}'s free cash flow compounding and DCF margin of safety for multi-quarter value accumulation.",
                    "de": f"Käufer (Long) fokussieren sich bei {t} auf das Free-Cashflow-Wachstum und die DCF-Sicherheitsmarge für den mittel- bis langfristigen Vermögensaufbau.",
                },
                "seller_view": {
                    "en": f"Sellers (Short) monitor potential multiple compression if rising discount rates (WACC) or slower FCF growth challenge current pricing.",
                    "de": f"Verkäufer (Short) beobachten eine mögliche Bewertungskontraktion, falls steigende Kapitalkosten (WACC) oder geringeres FCF-Wachstum den Kurs belasten.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "credit":
            dd = data.get("distance_to_default")
            pd_pct = data.get("physical_pd_pct")
            rating = data.get("synthetic_rating", "N/A")
            pros_en, cons_en, pros_de, cons_de = [], [], [], []
            if isinstance(dd, (int, float)):
                if dd >= 4.0:
                    pros_en.append(f"Distance-to-Default ({dd:.2f}σ) provides a wide structural equity cushion above debt liabilities.")
                    pros_de.append(f"Die Distance-to-Default ({dd:.2f}σ) bietet einen breiten strukturellen Eigenkapitalpuffer über den Verbindlichkeiten.")
                elif dd < 2.0:
                    cons_en.append(f"Narrow Distance-to-Default ({dd:.2f}σ) indicates heightened sensitivity to asset volatility spikes.")
                    cons_de.append(f"Eine geringe Distance-to-Default ({dd:.2f}σ) signalisiert erhöhte Anfälligkeit gegenüber Volatilitätsschocks.")
            if isinstance(pd_pct, (int, float)):
                if pd_pct < 0.5:
                    pros_en.append(f"1-Year Theoretical Default Probability ({pd_pct:.4f}%) aligns with investment-grade credit quality ({rating}).")
                    pros_de.append(f"Die 1-jährige theoretische Ausfallwahrscheinlichkeit ({pd_pct:.4f}%) entspricht Investment-Grade-Bonität ({rating}).")
                else:
                    cons_en.append(f"Elevated 1-Year Default Probability ({pd_pct:.2f}%) implies wider implied credit spreads.")
                    cons_de.append(f"Die erhöhte 1-jährige Ausfallwahrscheinlichkeit ({pd_pct:.2f}%) impliziert breitere Kredit-Spreads.")
            if not pros_en:
                pros_en.append("Debt maturity profile and market equity buffer remain manageable under current rate conditions.")
                pros_de.append("Fälligkeitsprofil und Eigenkapitalpuffer bleiben im aktuellen Zinsumfeld gut beherrschbar.")
            if not cons_en:
                cons_en.append("Sharp equity drawdowns can rapidly increase implied asset volatility and credit risk.")
                cons_de.append("Starke Kursrückgänge können die implizite Asset-Volatilität und das Kreditrisiko rasch erhöhen.")

            tone = "bullish" if (dd or 0) >= 3.5 else ("bearish" if (dd or 0) < 2.0 else "neutral")
            return {
                "what_it_does": {
                    "en": "Applies the Merton (1974) Structural Credit Risk framework, modeling corporate equity as a European call option on firm assets to estimate Distance-to-Default (DD) and 1-Year Default Probability (PD).",
                    "de": "Nutzt das strukturelle Kreditrisikomodell nach Merton (1974), um Eigenkapital als Kaufoption auf das Unternehmensvermögen zu modellieren und Distance-to-Default (DD) sowie Ausfallwahrscheinlichkeit (PD) zu berechnen.",
                },
                "status": {"en": f"IMPLIED CREDIT: {rating}", "de": f"IMPLIZITE BONITÄT: {rating}"},
                "tone": tone,
                "pros": {"en": pros_en, "de": pros_de},
                "cons": {"en": cons_en, "de": cons_de},
                "buyer_view": {
                    "en": f"Buyers view {t}'s low default probability and strong asset coverage as structural support against refinancing stress.",
                    "de": f"Käufer werten die niedrige Ausfallwahrscheinlichkeit und hohe Vermögensdeckung von {t} als strukturellen Schutz vor Refinanzierungsrisiken.",
                },
                "seller_view": {
                    "en": f"Sellers track rising asset volatility and leverage ratios as early warning indicators of credit spread widening.",
                    "de": f"Verkäufer beobachten steigende Asset-Volatilität und Verschuldungsgrade als Frühindikatoren für sich ausweitende Kredit-Spreads.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "stochastic":
            tail = data.get("tail_risk", {})
            var_pct = abs(tail.get("mc_var", 0)) * 100
            cvar_pct = abs(tail.get("mc_cvar", 0)) * 100
            kurt = tail.get("excess_kurtosis", 0)
            pros_en, cons_en, pros_de, cons_de = [], [], [], []
            if var_pct < 30:
                pros_en.append(f"Monte Carlo Value-at-Risk (VaR: -{var_pct:.1f}%) reflects a contained annual downside dispersion.")
                pros_de.append(f"Der Monte-Carlo-Value-at-Risk (VaR: -{var_pct:.1f}%) zeigt eine begrenzte jährliche Verluststreuung.")
            else:
                cons_en.append(f"Elevated tail risk: VaR (-{var_pct:.1f}%) and Expected Shortfall CVaR (-{cvar_pct:.1f}%) indicate wide drawdown tails.")
                cons_de.append(f"Erhöhtes Tail-Risiko: VaR (-{var_pct:.1f}%) und Expected Shortfall CVaR (-{cvar_pct:.1f}%) deuten auf starke Verlustausreißer hin.")
            if kurt > 3.0:
                cons_en.append(f"High Excess Kurtosis ({kurt:.2f}) confirms fat-tailed return behavior prone to sudden price jumps.")
                cons_de.append(f"Hohe Excess Kurtosis ({kurt:.2f}) bestätigt Fat-Tail-Verteilungen mit erhöhtem Risiko plötzlicher Kurssprünge.")
            else:
                pros_en.append(f"Return kurtosis ({kurt:.2f}) indicates relatively orderly volatility clustering.")
                pros_de.append(f"Die Rendite-Kurtosis ({kurt:.2f}) weist auf eine vergleichsweise geordnete Volatilitätsstruktur hin.")
            if not pros_en:
                pros_en.append("EWMA volatility dynamically captures recent shifts in market variance.")
                pros_de.append("Die EWMA-Volatilität erfasst aktuelle Veränderungen der Marktvarianz dynamisch.")
            if not cons_en:
                cons_en.append("During systemic liquidity shocks, cross-asset correlations tend to spike toward 1.0.")
                cons_de.append("In systemischen Liquiditätskrisen steigen Korrelationen zwischen Anlageklassen oft sprunghaft an.")

            tone = "bearish" if var_pct > 45 or kurt > 5 else "neutral"
            return {
                "what_it_does": {
                    "en": "Simulates thousands of stochastic price trajectories via Merton Jump-Diffusion and GBM to quantify Value-at-Risk (VaR), Expected Shortfall (CVaR), and historical macro crisis stress impacts.",
                    "de": "Simuliert tausende stochastische Preispfade mittels Merton Jump-Diffusion und GBM zur Berechnung von Value-at-Risk (VaR), Expected Shortfall (CVaR) und historischen Krisen-Stresstests.",
                },
                "status": {"en": f"TAIL RISK (CVaR): -{cvar_pct:.1f}%", "de": f"TAIL-RISIKO (CVaR): -{cvar_pct:.1f}%"},
                "tone": tone,
                "pros": {"en": pros_en, "de": pros_de},
                "cons": {"en": cons_en, "de": cons_de},
                "buyer_view": {
                    "en": f"Buyers size position exposure using CVaR loss budgets to withstand extreme fat-tail drawdowns.",
                    "de": f"Käufer steuern ihre Positionsgröße anhand der CVaR-Risikobudgets, um extreme Fat-Tail-Rückschläge abzufedern.",
                },
                "seller_view": {
                    "en": f"Sellers monitor elevated kurtosis and negative jump intensity for downside volatility breakouts.",
                    "de": f"Verkäufer achten auf erhöhte Kurtosis und negative Sprungintensität als Signal für Abwärts-Volatilitätsausbrüche.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "derivatives":
            greeks = data.get("greeks", {})
            exotics = data.get("exotics", {})
            ko = exotics.get("Barrier Knockout Probability (%)", 0)
            iv = data.get("hist_vol", 0) * 100
            return {
                "what_it_does": {
                    "en": "Constructs a 3D Implied Volatility Surface from live option chains or SVI calibration, computes Black-Scholes Greeks, and prices path-dependent Asian and Barrier options via Monte Carlo.",
                    "de": "Erstellt eine 3D-Implizite-Volatilitätsfläche aus Live-Optionsketten oder SVI-Kalibrierung, berechnet Black-Scholes-Greeks und bewertet pfadabhängige Asiatische sowie Barrier-Optionen.",
                },
                "status": {"en": f"IMPLIED VOLATILITY: {iv:.1f}%", "de": f"IMPLIZITE VOLATILITÄT: {iv:.1f}%"},
                "tone": "neutral",
                "pros": {
                    "en": [f"Option Delta ({greeks.get('Delta (Call)', 0):.2f}) and Vega ({greeks.get('Vega (1%)', 0):.3f}) provide exact institutional hedging ratios."],
                    "de": [f"Options-Delta ({greeks.get('Delta (Call)', 0):.2f}) und Vega ({greeks.get('Vega (1%)', 0):.3f}) liefern präzise institutionelle Absicherungskennzahlen."],
                },
                "cons": {
                    "en": [f"Under annualized volatility ({iv:.1f}%), the Down-and-Out barrier option carries a {ko:.1f}% knockout probability."],
                    "de": [f"Bei einer annualisierten Volatilität von {iv:.1f}% weist die Down-and-Out-Barrier-Option eine Knockout-Wahrscheinlichkeit von {ko:.1f}% auf."],
                },
                "buyer_view": {
                    "en": "Buyers utilize call structures during low implied volatility regimes to gain asymmetric upside exposure with defined downside.",
                    "de": "Käufer nutzen Call-Strukturen in Phasen niedriger impliziter Volatilität für asymmetrische Aufwärtschancen bei begrenztem Risiko.",
                },
                "seller_view": {
                    "en": "Sellers harvest elevated volatility skew premiums through covered calls or short-vega spread structures.",
                    "de": "Verkäufer vereinnahmen erhöhte Volatilitätsprämien (Skew) über Covered-Call- oder Short-Vega-Strategien.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "portfolio":
            sr = data.get("sharpe_stats", {}).get("sr", 0)
            erc_sr = data.get("erc_stats", {}).get("sr", 0)
            return {
                "what_it_does": {
                    "en": "Computes the Markowitz Efficient Frontier, Maximum Sharpe (Tangency), Global Minimum Variance (GMV), and Equal Risk Contribution (Risk Parity) allocations.",
                    "de": "Berechnet die Markowitz-Effizienzgrenze sowie die optimalen Gewichtungen für Maximum Sharpe, Minimum Varianz (GMV) und Risk Parity (ERC).",
                },
                "status": {"en": f"MAX SHARPE: {sr:.2f}", "de": f"MAX SHARPE: {sr:.2f}"},
                "tone": "bullish" if sr > 1.0 else "neutral",
                "pros": {
                    "en": [f"Risk Parity (ERC) weighting (Sharpe: {erc_sr:.2f}) prevents single-stock concentration from dominating total portfolio variance."],
                    "de": [f"Die Risk-Parity-Allokation (Sharpe: {erc_sr:.2f}) verhindert, dass Einzelaktien die gesamte Portfoliovarianz dominieren."],
                },
                "cons": {
                    "en": ["Historical covariance matrices shift during macro regime transitions, requiring periodic rebalancing."],
                    "de": ["Historische Kovarianzmatrizen verändern sich in Marktumbruchphasen und erfordern regelmäßiges Rebalancing."],
                },
                "buyer_view": {
                    "en": "Buyers combine low-correlation assets to maximize risk-adjusted return per unit of volatility.",
                    "de": "Käufer kombinieren gering korrelierte Titel, um die risikoadjustierte Rendite pro Volatilitätseinheit zu maximieren.",
                },
                "seller_view": {
                    "en": "Sellers trim weights in high-beta holdings whose marginal risk contribution exceeds target thresholds.",
                    "de": "Verkäufer reduzieren Positionen mit hohem Beta, deren marginaler Risikobeitrag die Zielvorgaben übersteigt.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "backtest":
            m = data.get("metrics", {})
            sr = m.get("sharpe", 0)
            dd = abs(m.get("max_drawdown", 0)) * 100
            return {
                "what_it_does": {
                    "en": "Backtests systematic trading rules net of 10 bps transaction costs and generates a 30-day L2 Ridge Regression machine-learning price projection.",
                    "de": "Testet systematische Handelsstrategien abzüglich 10 bps Transaktionskosten auf historischen Daten und erstellt eine 30-Tage-Ridge-Regression-Prognose.",
                },
                "status": {"en": f"STRATEGY SHARPE: {sr:.2f}", "de": f"STRATEGIE SHARPE: {sr:.2f}"},
                "tone": "bullish" if sr > 0.8 else "neutral",
                "pros": {
                    "en": [f"Strategy Sharpe ({sr:.2f}) and Sortino ({m.get('sortino', 0):.2f}) quantify net risk-adjusted edge after friction."],
                    "de": [f"Strategie-Sharpe ({sr:.2f}) und Sortino ({m.get('sortino', 0):.2f}) messen die risikoadjustierte Performance nach Handelskosten."],
                },
                "cons": {
                    "en": [f"Historical Maximum Drawdown (-{dd:.1f}%) highlights potential capital swings during choppy range-bound markets."],
                    "de": [f"Der historische Maximum Drawdown (-{dd:.1f}%) zeigt potenzielle Kapitalrückgänge in trendlosen Seitwärtsphasen."],
                },
                "buyer_view": {
                    "en": "Buyers follow systematic trend breakouts when moving-average and momentum filters align positively.",
                    "de": "Käufer folgen systematischen Trendausbrüchen, sobald gleitende Durchschnitte und Momentum-Filter positiv ausgerichtet sind.",
                },
                "seller_view": {
                    "en": "Sellers step to the sidelines or hedge when trend momentum rolls over and drawdown thresholds trigger.",
                    "de": "Verkäufer wechseln in die Defensive oder sichern ab, sobald das Trendmomentum nachlässt.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "screener":
            return {
                "what_it_does": {
                    "en": "Scans 500+ equities across DAX 40, MDAX, EURO STOXX 50, NASDAQ 100, and S&P 500 in seconds, ranking stocks by Sharpe Ratio, Volatility, and Multi-Factor Quant Score.",
                    "de": "Durchsucht in Sekunden über 500 Aktien aus DAX 40, MDAX, EURO STOXX 50, NASDAQ 100 und S&P 500 nach Sharpe Ratio, Volatilität und Quant-Faktor-Score.",
                },
                "status": {"en": "GLOBAL UNIVERSE SCAN", "de": "GLOBALER MARKT-SCAN"},
                "tone": "bullish",
                "pros": {
                    "en": ["Ranks hundreds of equities under a unified quantitative scoring framework to eliminate screening bias."],
                    "de": ["Bewertet hunderte Aktien nach einem einheitlichen quantitativen Modell und reduziert subjektive Auswahlfehler."],
                },
                "cons": {
                    "en": ["Cross-sectional rankings rely on trailing returns and current multiples; validate top picks in Module 01."],
                    "de": ["Querschnitts-Rankings basieren auf historischen Renditen und aktuellen Multiplikatoren; Detailprüfung in Modul 01 empfohlen."],
                },
                "buyer_view": {
                    "en": "Buyers filter for top-decile Quant Factor Scores combining momentum, low volatility, and profitability.",
                    "de": "Käufer filtern nach Top-Quant-Scores, die Momentum, geringe Volatilität und Profitabilität kombinieren.",
                },
                "seller_view": {
                    "en": "Sellers identify high-volatility laggards with deteriorating Sharpe ratios as relative underperformers.",
                    "de": "Verkäufer identifizieren hochvolatile Nachzügler mit schwacher Sharpe Ratio als relative Underperformer.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "quantum":
            q_sr = data.get("quantum", {}).get("quantum_subset_sharpe", 0)
            loss = data.get("network", {}).get("avg_portfolio_loss", 0) * 100
            return {
                "what_it_does": {
                    "en": "Solves discrete combinatorial asset selection via Quantum-Inspired QUBO (Ising Hamiltonian) annealing and models systemic crisis contagion across a Minimum Spanning Tree (MST).",
                    "de": "Löst kombinatorische Portfolioauswahl mittels Quantum-Inspired QUBO (Ising-Hamiltonian) und simuliert systemische Ansteckungseffekte über einen Minimum Spanning Tree (MST).",
                },
                "status": {"en": f"QUANTUM SHARPE: {q_sr:.2f}", "de": f"QUANTUM SHARPE: {q_sr:.2f}"},
                "tone": "bullish",
                "pros": {
                    "en": [f"Quantum Hamiltonian optimization achieves a {q_sr:.2f} Sharpe ratio across the selected K-asset subset."],
                    "de": [f"Die Quantum-Hamiltonian-Optimierung erzielt eine Sharpe Ratio von {q_sr:.2f} für die ausgewählte Teilmenge."],
                },
                "cons": {
                    "en": [f"A severe shock at the central hub propagates an estimated -{loss:.1f}% systemic contagion loss across connected nodes."],
                    "de": [f"Ein Schock am zentralen Knotenpunkt verursacht einen geschätzten systemischen Verlust von -{loss:.1f}% im Netzwerk."],
                },
                "buyer_view": {
                    "en": "Buyers favor peripheral network nodes with low systemic centrality to insulate portfolios from hub shocks.",
                    "de": "Käufer bevorzugen periphere Netzwerkknoten mit geringer systemischer Zentralität zur Abschirmung gegen Schocks.",
                },
                "seller_view": {
                    "en": "Sellers monitor central hub stocks for early contagion spillovers into correlated sector peers.",
                    "de": "Verkäufer beobachten zentrale Knotenpunkt-Aktien auf frühe Ansteckungseffekte in korrelierte Sektoren.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "ai":
            reg = data.get("regimes", {}).get("current_regime", "N/A")
            sent = data.get("news", {}).get("aggregate_score", 0)
            return {
                "what_it_does": {
                    "en": "Classifies hidden market volatility states (Low-Vol Bull, Transitional, High-Vol Crisis) via Gaussian Expectation-Maximization ML and scores live financial news headlines using NLP.",
                    "de": "Klassifiziert Marktvolatilitäts-Regime (Low-Vol Bull, Übergang, High-Vol Krise) mittels Gaussian-EM-Machine-Learning und bewertet Live-Finanznachrichten per NLP.",
                },
                "status": {"en": f"REGIME: {reg.split(':')[-1].strip()}", "de": f"REGIME: {reg.split(':')[-1].strip()}"},
                "tone": "bullish" if sent > 0.1 else ("bearish" if sent < -0.1 else "neutral"),
                "pros": {
                    "en": [f"Live NLP headline sentiment score ({sent:+.2f}) quantifies real-time media tone toward the asset."],
                    "de": [f"Der Live-NLP-Nachrichten-Score ({sent:+.2f}) quantifiziert die aktuelle Medienstimmung gegenüber dem Titel."],
                },
                "cons": {
                    "en": ["Sudden macro surprises can shift posterior regime probabilities into crisis territory within days."],
                    "de": ["Unerwartete Makro-Ereignisse können die Regime-Wahrscheinlichkeiten innerhalb weniger Tage in den Krisenmodus verschieben."],
                },
                "buyer_view": {
                    "en": "Buyers scale into positions when Low-Volatility Bull regimes align with positive NLP news momentum.",
                    "de": "Käufer bauen Positionen aus, wenn ein Low-Volatility-Bull-Regime mit positivem Nachrichten-Sentiment zusammentrifft.",
                },
                "seller_view": {
                    "en": "Sellers reduce exposure when Crisis Regime probability rises above 50% alongside negative headline flow.",
                    "de": "Verkäufer reduzieren ihr Engagement, sobald die Krisenregime-Wahrscheinlichkeit über 50 % steigt.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "orderflow":
            long_p = data.get("long_pct", 50.0)
            short_p = data.get("short_pct", 50.0)
            rvol = data.get("rvol", 1.0)
            mfi = data.get("mfi_14", 50.0)
            poc = data.get("poc_price", 0)
            spot = data.get("spot_price", 0)

            pros_en, cons_en, pros_de, cons_de = [], [], [], []
            if long_p >= 55:
                pros_en.append(f"Order flow and money inflow favor Buyers (Long: {long_p}% vs Short: {short_p}%, MFI: {mfi:.1f}).")
                pros_de.append(f"Orderflow und Kapitalzufluss begünstigen Käufer (Long: {long_p} % vs. Short: {short_p} %, MFI: {mfi:.1f}).")
            else:
                cons_en.append(f"Seller pressure (Short: {short_p}% vs Long: {long_p}%) dominates 20-day net volume delta.")
                cons_de.append(f"Verkäuferdruck (Short: {short_p} % vs. Long: {long_p} %) dominiert das 20-Tage-Volumendelta.")

            if rvol >= 1.25:
                pros_en.append(f"Relative Volume (RVOL: {rvol:.2f}x) confirms above-average institutional participation.")
                pros_de.append(f"Das Relative Volumen (RVOL: {rvol:.2f}x) bestätigt eine überdurchschnittliche institutionelle Marktteilnahme.")
            else:
                cons_en.append(f"Subdued Relative Volume (RVOL: {rvol:.2f}x) indicates lighter liquidity conviction behind recent moves.")
                cons_de.append(f"Ein niedriges Relatives Volumen (RVOL: {rvol:.2f}x) deutet auf geringere Liquiditätsüberzeugung hin.")

            if spot >= poc:
                pros_en.append(f"Spot price ({spot:.2f}) holds above the Volume Point of Control (POC: {poc:.2f}), turning high-volume node into support.")
                pros_de.append(f"Der Kurs ({spot:.2f}) hält sich über dem Volume Point of Control (POC: {poc:.2f}), der als Unterstützung wirkt.")
            else:
                cons_en.append(f"Spot price ({spot:.2f}) trades below Volume POC ({poc:.2f}), creating overhead volume supply resistance.")
                cons_de.append(f"Der Kurs ({spot:.2f}) notiert unter dem Volume POC ({poc:.2f}), was oberhalb als Volumenswiderstand wirkt.")

            tone = "bullish" if long_p >= 55 and spot >= poc else ("bearish" if short_p >= 55 else "neutral")
            bias_obj = data.get("tape_bias", {"en": "BALANCED", "de": "AUSGEGLICHEN"})
            return {
                "what_it_does": {
                    "en": "Measures aggressive buy vs. sell volume delta, Relative Volume (RVOL), Money Flow Index (MFI 14), Volume Profile Point of Control (POC), and Long/Short positioning balance.",
                    "de": "Misst aggressives Kauf-/Verkaufsvolumen-Delta, Relatives Volumen (RVOL), Money Flow Index (MFI 14), Volume Profile Point of Control (POC) sowie das Long/Short-Verhältnis.",
                },
                "status": {
                    "en": f"{bias_obj['en']} ({long_p}% LONG / {short_p}% SHORT)",
                    "de": f"{bias_obj['de']} ({long_p}% LONG / {short_p}% SHORT)",
                },
                "tone": tone,
                "pros": {"en": pros_en, "de": pros_de},
                "cons": {"en": cons_en, "de": cons_de},
                "buyer_view": {
                    "en": f"Buyers (Long) look for sustained price acceptance above POC ({poc:.2f}) backed by positive cumulative volume delta.",
                    "de": f"Käufer (Long) achten auf eine nachhaltige Preisbehauptung über dem POC ({poc:.2f}) bei positivem kumulativem Volumendelta.",
                },
                "seller_view": {
                    "en": f"Sellers (Short) watch for high-RVOL rejections below POC ({poc:.2f}) and declining MFI money flow.",
                    "de": f"Verkäufer (Short) beobachten Abweisungen unterhalb des POC ({poc:.2f}) bei hohem RVOL und fallendem MFI-Kapitalfluss.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        if module_key == "technical":
            sc = data.get("technical_score", 0)
            rsi = data.get("rsi14", 50)
            spot = data.get("spot", 0)
            e200 = data.get("ema200", 0)
            pros_en, cons_en, pros_de, cons_de = [], [], [], []
            if spot > e200:
                pros_en.append(f"Price ({spot:.2f}) trades above its 200-day EMA ({e200:.2f}), preserving the primary structural uptrend.")
                pros_de.append(f"Der Kurs ({spot:.2f}) notiert über dem 200-Tage-EMA ({e200:.2f}) und wahrt den übergeordneten Aufwärtstrend.")
            else:
                cons_en.append(f"Price ({spot:.2f}) remains below its 200-day EMA ({e200:.2f}), keeping long-term trend structure defensive.")
                cons_de.append(f"Der Kurs ({spot:.2f}) liegt unter dem 200-Tage-EMA ({e200:.2f}), was die langfristige Trendstruktur belastet.")

            if rsi > 70:
                cons_en.append(f"RSI ({rsi:.1f}) sits in overbought territory (>70), raising near-term mean-reversion pullback risk.")
                cons_de.append(f"Der RSI ({rsi:.1f}) befindet sich im überkauften Bereich (>70), was das Risiko kurzfristiger Rücksetzer erhöht.")
            elif rsi < 30:
                pros_en.append(f"RSI ({rsi:.1f}) signals oversold exhaustion (<30), increasing technical rebound potential.")
                pros_de.append(f"Der RSI ({rsi:.1f}) signalisiert eine überverkaufte Marktlage (<30) mit technischem Erholungspotenzial.")
            else:
                pros_en.append(f"RSI ({rsi:.1f}) remains in a healthy, non-extended momentum zone.")
                pros_de.append(f"Der RSI ({rsi:.1f}) bewegt sich in einer gesunden, nicht überdehnten Momentum-Zone.")

            tone = "bullish" if sc >= 35 else ("bearish" if sc <= -35 else "neutral")
            tl = data.get("trend_label", {"en": "SIDEWAYS", "de": "SEITWÄRTS"})
            return {
                "what_it_does": {
                    "en": "Synthesizes Candlestick OHLC structure, Bollinger Bands, EMA Ribbon (20/50/200), Fibonacci retracements, and ATR volatility into a unified Technical Confluence Score (-100 to +100).",
                    "de": "Kombiniert Candlestick-Struktur, Bollinger-Bänder, EMA-Bänder (20/50/200), Fibonacci-Retracements und ATR-Volatilität zu einem technischen Konfluenz-Score (-100 bis +100).",
                },
                "status": {
                    "en": f"{tl['en']} (SCORE: {sc:+d})",
                    "de": f"{tl['de']} (SCORE: {sc:+d})",
                },
                "tone": tone,
                "pros": {"en": pros_en, "de": pros_de},
                "cons": {"en": cons_en, "de": cons_de},
                "buyer_view": {
                    "en": f"Buyers monitor Fibonacci support ({data.get('support_1', 0):.2f}) and EMA 20/50 trend alignment for continuation entries.",
                    "de": f"Käufer beobachten die Fibonacci-Unterstützung ({data.get('support_1', 0):.2f}) und den EMA-20/50-Trendverlauf für Trendfolge-Einstiege.",
                },
                "seller_view": {
                    "en": f"Sellers watch overhead resistance ({data.get('resistance_1', 0):.2f}) and overbought RSI divergences for profit-taking or short setups.",
                    "de": f"Verkäufer achten auf den Widerstand bei {data.get('resistance_1', 0):.2f} sowie überkaufte RSI-Divergenzen.",
                },
                "disclaimer": LEGAL_DISCLAIMER,
            }

        # Macro Radar (Module 12)
        return {
            "what_it_does": {
                "en": "Tracks live global and European indices (S&P 500, NASDAQ 100, DAX 40, EURO STOXX 50), central bank policy bulletins (Fed & ECB), and the asset's rolling Macro Factor Betas.",
                "de": "Überwacht globale und europäische Leitindizes (S&P 500, NASDAQ 100, DAX 40, EURO STOXX 50), Zentralbank-Bulletins (Fed & EZB) sowie die Makro-Faktor-Betas der Aktie.",
            },
            "status": {"en": "GLOBAL & EUROPEAN MACRO RADAR", "de": "GLOBALES & EUROPÄISCHES MAKRO-RADAR"},
            "tone": "neutral",
            "pros": {
                "en": ["Quantifies exact stock sensitivity (Beta & Correlation) to global equities, VIX volatility, crude oil, and 10Y yields."],
                "de": ["Quantifiziert die genaue Sensitivität (Beta & Korrelation) der Aktie gegenüber Weltbörsen, VIX, Rohöl und 10J-Anleiherenditen."],
            },
            "cons": {
                "en": ["Central bank rate surprises and geopolitical shocks can rapidly alter historical macro factor correlations."],
                "de": ["Unerwartete Zinsentscheidungen der Zentralbanken und geopolitische Schocks können historische Makro-Korrelationen rasch verändern."],
            },
            "buyer_view": {
                "en": "Buyers favor high-beta equities during disinflationary Risk-On regimes characterized by falling yields and low VIX.",
                "de": "Käufer bevorzugen High-Beta-Aktien in disinflationären Risk-On-Phasen mit sinkenden Anleiherenditen und niedrigem VIX.",
            },
            "seller_view": {
                "en": "Sellers hedge macro exposure when sovereign bond yields surge and VIX breaks above institutional risk thresholds.",
                "de": "Verkäufer sichern Makro-Risiken ab, wenn Staatsanleiherenditen steigen und der VIX institutionelle Schwellenwerte überschreitet.",
            },
            "disclaimer": LEGAL_DISCLAIMER,
        }