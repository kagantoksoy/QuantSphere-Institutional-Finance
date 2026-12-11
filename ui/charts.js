window.PLOT_BASE = {
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(6, 8, 13, 0.55)",
  font: { family: "IBM Plex Mono, monospace", color: "#8B95A5", size: 11 },
  margin: { l: 48, r: 18, t: 30, b: 34 },
  xaxis: { gridcolor: "rgba(255,255,255,0.05)", zerolinecolor: "rgba(255,255,255,0.09)" },
  yaxis: { gridcolor: "rgba(255,255,255,0.05)", zerolinecolor: "rgba(255,255,255,0.09)" },
};

window.TerminalCharts = {
  renderPrice1Y(elId, dates, close) {
    Plotly.newPlot(
      elId,
      [
        {
          x: dates,
          y: close,
          type: "scatter",
          mode: "lines",
          fill: "tozeroy",
          line: { color: "#10B981", width: 2.2 },
          fillcolor: "rgba(16, 185, 129, 0.10)",
          name: "Close",
        },
      ],
      { ...PLOT_BASE },
      { responsive: true, displayModeBar: false }
    );
  },

  renderMertonPDF(elId, vGrid, pdfVals, barrier) {
    Plotly.newPlot(
      elId,
      [
        {
          x: vGrid,
          y: pdfVals,
          type: "scatter",
          mode: "lines",
          fill: "tozeroy",
          line: { color: "#38BDF8", width: 2.2 },
          fillcolor: "rgba(56, 189, 248, 0.14)",
          name: "Terminal Asset Distribution",
        },
      ],
      {
        ...PLOT_BASE,
        title: "Merton Structural Terminal Asset Density vs. Default Barrier",
        shapes: [
          {
            type: "line",
            x0: barrier,
            x1: barrier,
            y0: 0,
            y1: Math.max(...pdfVals),
            line: { color: "#EF4444", width: 2.2, dash: "dash" },
          },
        ],
      },
      { responsive: true, displayModeBar: false }
    );
  },

  renderMonteCarlo(pathsId, histId, d) {
    const traces = d.sample_paths.map((p) => ({
      y: p,
      type: "scatter",
      mode: "lines",
      line: { color: "rgba(56, 189, 248, 0.13)", width: 1 },
      showlegend: false,
      hoverinfo: "none",
    }));
    traces.push({
      y: d.mean_path,
      type: "scatter",
      mode: "lines",
      name: "Expected Path",
      line: { color: "#10B981", width: 2.4 },
    });
    traces.push({
      y: d.p95_path,
      type: "scatter",
      mode: "lines",
      name: "95th Percentile",
      line: { color: "#F59E0B", width: 1.6, dash: "dot" },
    });
    traces.push({
      y: d.p05_path,
      type: "scatter",
      mode: "lines",
      name: "5% Tail",
      line: { color: "#EF4444", width: 1.8, dash: "dot" },
    });

    Plotly.newPlot(
      pathsId,
      traces,
      { ...PLOT_BASE, title: "Stochastic Monte Carlo Price Trajectories" },
      { responsive: true, displayModeBar: false }
    );

    Plotly.newPlot(
      histId,
      [{ x: d.terminal_returns_pct, type: "histogram", marker: { color: "#38BDF8" }, nbinsx: 40 }],
      { ...PLOT_BASE, title: "Terminal Return Distribution (%)" },
      { responsive: true, displayModeBar: false }
    );
  },

  renderVolSurface(elId, surface) {
    Plotly.newPlot(
      elId,
      [
        {
          x: surface.strikes,
          y: surface.maturities,
          z: surface.iv_matrix,
          type: "surface",
          colorscale: "Viridis",
        },
      ],
      {
        ...PLOT_BASE,
        title: surface.title,
        scene: {
          xaxis: { title: "Strike", gridcolor: "rgba(255,255,255,0.08)" },
          yaxis: { title: "Maturity (Y)", gridcolor: "rgba(255,255,255,0.08)" },
          zaxis: { title: "Implied Vol", gridcolor: "rgba(255,255,255,0.08)" },
        },
      },
      { responsive: true }
    );
  },

  renderPortfolio(frontierId, corrId, d) {
    Plotly.newPlot(
      frontierId,
      [
        {
          x: d.frontier_cloud.vol,
          y: d.frontier_cloud.ret,
          mode: "markers",
          type: "scatter",
          marker: { color: d.frontier_cloud.sharpe, colorscale: "Viridis", size: 5, opacity: 0.78 },
          name: "Simulated Portfolios",
        },
        {
          x: [d.sharpe_stats.vol * 100],
          y: [d.sharpe_stats.ret * 100],
          mode: "markers",
          type: "scatter",
          marker: { color: "#10B981", size: 14, symbol: "star" },
          name: "Max Sharpe",
        },
        {
          x: [d.gmv_stats.vol * 100],
          y: [d.gmv_stats.ret * 100],
          mode: "markers",
          type: "scatter",
          marker: { color: "#F59E0B", size: 12, symbol: "diamond" },
          name: "Min Variance",
        },
      ],
      { ...PLOT_BASE, title: "Markowitz Efficient Frontier (Vol % vs Return %)" },
      { responsive: true, displayModeBar: false }
    );

    Plotly.newPlot(
      corrId,
      [
        {
          z: d.corr_matrix.values,
          x: d.corr_matrix.labels,
          y: d.corr_matrix.labels,
          type: "heatmap",
          colorscale: "RdBu",
          zmin: -1,
          zmax: 1,
        },
      ],
      { ...PLOT_BASE, title: "Asset Return Correlation Matrix" },
      { responsive: true, displayModeBar: false }
    );
  },

  renderBacktest(equityId, ridgeId, d, stratName) {
    Plotly.newPlot(
      equityId,
      [
        {
          x: d.equity_curve.dates,
          y: d.equity_curve.market,
          type: "scatter",
          mode: "lines",
          name: "Buy & Hold",
          line: { color: "#8B95A5", width: 1.6 },
        },
        {
          x: d.equity_curve.dates,
          y: d.equity_curve.strategy,
          type: "scatter",
          mode: "lines",
          name: stratName,
          line: { color: "#10B981", width: 2.3 },
        },
      ],
      { ...PLOT_BASE, title: "Cumulative Equity Growth (Net of 10 bps Friction)" },
      { responsive: true, displayModeBar: false }
    );

    const fc = d.ridge_forecast;
    Plotly.newPlot(
      ridgeId,
      [
        {
          x: fc.hist_dates,
          y: fc.hist_close,
          type: "scatter",
          mode: "lines",
          name: "Historical Close",
          line: { color: "#38BDF8", width: 2 },
        },
        {
          x: fc.fc_dates,
          y: fc.forecast,
          type: "scatter",
          mode: "lines",
          name: "Ridge ML Projection",
          line: { color: "#F59E0B", width: 2.4 },
        },
        {
          x: fc.fc_dates,
          y: fc.upper_95,
          type: "scatter",
          mode: "lines",
          name: "95% Upper Band",
          line: { color: "rgba(245,158,11,0.3)", dash: "dot" },
        },
        {
          x: fc.fc_dates,
          y: fc.lower_95,
          type: "scatter",
          mode: "lines",
          name: "95% Lower Band",
          line: { color: "rgba(245,158,11,0.3)", dash: "dot" },
        },
      ],
      { ...PLOT_BASE, title: "30-Day L2 Ridge Regression Forecast" },
      { responsive: true, displayModeBar: false }
    );
  },

  renderQuantumNetwork(netId, annealId, d) {
    const edgeTraces = d.network.edges.map((e) => ({
      x: [e.x0, e.x1],
      y: [e.y0, e.y1],
      mode: "lines",
      type: "scatter",
      line: { color: e.is_mst ? "#38BDF8" : "rgba(148,163,184,0.18)", width: e.is_mst ? 2.2 : 1 },
      showlegend: false,
      hoverinfo: "none",
    }));

    const nodes = d.network.nodes;
    edgeTraces.push({
      x: nodes.map((n) => n.X),
      y: nodes.map((n) => n.Y),
      text: nodes.map((n) => `${n.Ticker} (${(n["Contagion Shock Impact"] * 100).toFixed(1)}%)`),
      mode: "markers+text",
      type: "scatter",
      textposition: "top center",
      marker: { size: nodes.map((n) => 14 + n["Systemic Centrality"] * 75), color: "#10B981" },
      showlegend: false,
    });

    Plotly.newPlot(
      netId,
      edgeTraces,
      { ...PLOT_BASE, title: "Minimum Spanning Tree (MST) Systemic Contagion Graph" },
      { responsive: true, displayModeBar: false }
    );

    Plotly.newPlot(
      annealId,
      [{ y: d.quantum.energy_trace, type: "scatter", mode: "lines", line: { color: "#F59E0B", width: 2.2 } }],
      { ...PLOT_BASE, title: "Ising Hamiltonian Simulated Annealing Convergence" },
      { responsive: true, displayModeBar: false }
    );
  },

  renderOrderFlow(deltaId, vpvrId, d) {
    Plotly.newPlot(
      deltaId,
      [
        {
          x: d.delta_series.dates,
          y: d.delta_series.buy_vol,
          type: "bar",
          name: "Buy (Long) Volume",
          marker: { color: "#10B981" },
        },
        {
          x: d.delta_series.dates,
          y: d.delta_series.sell_vol,
          type: "bar",
          name: "Sell (Short) Volume",
          marker: { color: "#EF4444" },
        },
      ],
      { ...PLOT_BASE, barmode: "relative", title: "20-Day Aggressive Buyer vs. Seller Volume Delta" },
      { responsive: true, displayModeBar: false }
    );

    Plotly.newPlot(
      vpvrId,
      [
        {
          y: d.vpvr.price_levels,
          x: d.vpvr.buy_vol,
          type: "bar",
          orientation: "h",
          name: "Buy Volume",
          marker: { color: "rgba(16,185,129,0.78)" },
        },
        {
          y: d.vpvr.price_levels,
          x: d.vpvr.sell_vol,
          type: "bar",
          orientation: "h",
          name: "Sell Volume",
          marker: { color: "rgba(239,68,68,0.78)" },
        },
      ],
      {
        ...PLOT_BASE,
        barmode: "stack",
        title: `Volume-by-Price Profile (VPVR) • POC: ${d.poc_price.toFixed(2)}`,
        shapes: [
          {
            type: "line",
            x0: 0,
            x1: 1,
            xref: "paper",
            y0: d.poc_price,
            y1: d.poc_price,
            line: { color: "#F59E0B", width: 1.8, dash: "dash" },
          },
        ],
      },
      { responsive: true, displayModeBar: false }
    );
  },

  renderCandlestickPro(elId, ticker, d) {
    const o = d.ohlc;
    const volColors = o.close.map((c, i) => (i > 0 && c >= o.close[i - 1] ? "rgba(16,185,129,0.55)" : "rgba(239,68,68,0.55)"));

    Plotly.newPlot(
      elId,
      [
        {
          x: o.dates,
          open: o.open,
          high: o.high,
          low: o.low,
          close: o.close,
          type: "candlestick",
          name: ticker,
          xaxis: "x",
          yaxis: "y",
          increasing: { line: { color: "#10B981" } },
          decreasing: { line: { color: "#EF4444" } },
        },
        {
          x: o.dates,
          y: o.ema20,
          type: "scatter",
          mode: "lines",
          name: "EMA 20",
          xaxis: "x",
          yaxis: "y",
          line: { color: "#F59E0B", width: 1.5 },
        },
        {
          x: o.dates,
          y: o.ema50,
          type: "scatter",
          mode: "lines",
          name: "EMA 50",
          xaxis: "x",
          yaxis: "y",
          line: { color: "#38BDF8", width: 1.5 },
        },
        {
          x: o.dates,
          y: o.bb_upper,
          type: "scatter",
          mode: "lines",
          name: "BB Upper",
          xaxis: "x",
          yaxis: "y",
          line: { color: "rgba(255,255,255,0.22)", dash: "dot" },
        },
        {
          x: o.dates,
          y: o.bb_lower,
          type: "scatter",
          mode: "lines",
          name: "BB Lower",
          xaxis: "x",
          yaxis: "y",
          line: { color: "rgba(255,255,255,0.22)", dash: "dot" },
        },
        {
          x: o.dates,
          y: o.volume,
          type: "bar",
          name: "Volume",
          xaxis: "x",
          yaxis: "y2",
          marker: { color: volColors },
        },
      ],
      {
        ...PLOT_BASE,
        title: `${ticker} — Multi-Pane Candlestick, EMA Ribbon, Bollinger Bands & Volume`,
        xaxis: { ...PLOT_BASE.xaxis, rangeslider: { visible: false } },
        yaxis: { ...PLOT_BASE.yaxis, domain: [0.26, 1.0], title: "Price" },
        yaxis2: { ...PLOT_BASE.yaxis, domain: [0.0, 0.21], title: "Vol" },
      },
      { responsive: true, displayModeBar: false }
    );
  },
};