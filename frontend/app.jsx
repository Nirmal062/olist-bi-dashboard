const { useState, useEffect, useRef, useMemo } = React;

// ── Reusable Plotly wrapper ────────────────────────────────────────────────────
function PlotlyChart({ data, layout, height = 360 }) {
  const ref = useRef(null);

  useEffect(() => {
    if (!ref.current || !window.Plotly || !data) return;
    const mergedLayout = {
      template: "plotly_white",
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: "Inter, system-ui, sans-serif", color: "#1e293b", size: 12 },
      margin: { t: 44, r: 20, b: 48, l: 56 },
      height,
      ...layout,
    };
    window.Plotly.react(ref.current, data, mergedLayout, {
      responsive: true,
      displayModeBar: false,
    });
  }, [data, layout, height]);

  return <div ref={ref} className="w-full" />;
}

// ── Formatters ─────────────────────────────────────────────────────────────────
const fmtBRL = (v) =>
  `R$ ${Number(v || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const fmtInt = (v) => Number(v || 0).toLocaleString("en-US");
const fmtPct = (v) => `${(Number(v || 0) * 100).toFixed(1)}%`;

function formatAssistantText(text) {
  return text.split("\n").map((line, i) => {
    const parts = line.split(/(\*\*[^*]+\*\*)/g);
    return (
      <div key={i} className={line.trim() === "" ? "h-2" : "leading-relaxed"}>
        {parts.map((part, j) => {
          if (part.startsWith("**") && part.endsWith("**")) {
            return <strong key={j} className="font-semibold text-slate-900">{part.slice(2, -2)}</strong>;
          }
          return <span key={j}>{part}</span>;
        })}
      </div>
    );
  });
}

// ── API helper ─────────────────────────────────────────────────────────────────
async function apiFetch(path, options = {}) {
  const res = await fetch(path, options);
  const payload = await res.json();
  if (!res.ok) {
    throw new Error(payload.detail || `Request failed (${res.status})`);
  }
  return payload;
}

// ── Main Application ───────────────────────────────────────────────────────────
function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [health, setHealth] = useState(null);
  const [filterOpts, setFilterOpts] = useState(null);

  // Filter state
  const [yearMin, setYearMin] = useState(2016);
  const [yearMax, setYearMax] = useState(2018);
  const [selectedStatuses, setSelectedStatuses] = useState([]);
  const [selectedStates, setSelectedStates] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState("");

  // Dataset loader UI
  const [csvDirInput, setCsvDirInput] = useState("");
  const [dataLoading, setDataLoading] = useState(false);
  const [dataBanner, setDataBanner] = useState(null);

  // Tab payloads
  const [overview, setOverview] = useState(null);
  const [delivery, setDelivery] = useState(null);
  const [segments, setSegments] = useState(null);
  const [modelMetrics, setModelMetrics] = useState(null);
  const [showMonthlyTable, setShowMonthlyTable] = useState(false);
  const [rfmView, setRfmView] = useState("2d");

  // What-If predictor form state
  const [predForm, setPredForm] = useState({
    product_category_name: "cama_mesa_banho",
    seller_state: "SP",
    customer_state: "RJ",
    freight_value: 28,
    item_revenue: 180,
    total_payment: 208,
    total_items: 1,
    estimated_days: 15,
    avg_product_weight_g: 1200,
    avg_volume_cm3: 4500,
  });
  const [prediction, setPrediction] = useState(null);
  const [predicting, setPredicting] = useState(false);

  // Chat state
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hello! I am your **Olist BI Assistant** backed by DuckDB & scikit-learn.\nAsk me about **monthly sales**, **delivery delays by state**, **top categories**, or **K-Means customer segments**!",
      intent: "greeting",
      entities: null,
      chart: null,
    },
  ]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef(null);

  // Build query string for filtered analytical endpoints
  const filterQueryString = useMemo(() => {
    const p = new URLSearchParams();
    p.set("year_min", yearMin);
    p.set("year_max", yearMax);
    if (selectedStatuses.length > 0) p.set("statuses", selectedStatuses.join(","));
    if (selectedStates.length > 0) p.set("states", selectedStates.join(","));
    if (selectedCategory) p.set("categories", selectedCategory);
    return p.toString();
  }, [yearMin, yearMax, selectedStatuses, selectedStates, selectedCategory]);

  // Initial metadata & static ML/RFM endpoints
  const bootstrapAll = async () => {
    const [h, f, seg, mod] = await Promise.all([
      apiFetch("/api/health"),
      apiFetch("/api/filters"),
      apiFetch("/api/segments"),
      apiFetch("/api/models/metrics"),
    ]);
    setHealth(h);
    setFilterOpts(f);
    setYearMin(f.min_year);
    setYearMax(f.max_year);
    setSelectedStatuses(f.statuses || []);
    setSelectedStates([]);
    setSelectedCategory("");
    setSegments(seg);
    setModelMetrics(mod);
  };

  useEffect(() => {
    bootstrapAll().catch((err) => setDataBanner({ type: "error", text: err.message }));
  }, []);

  // Re-query DuckDB overview & delivery whenever filters change
  useEffect(() => {
    if (!filterOpts) return;
    apiFetch(`/api/overview?${filterQueryString}`).then(setOverview).catch(console.error);
    apiFetch(`/api/delivery?${filterQueryString}`).then(setDelivery).catch(console.error);
  }, [filterQueryString, filterOpts]);

  // Run initial prediction once models are ready
  useEffect(() => {
    if (!modelMetrics || prediction) return;
    handlePredict();
  }, [modelMetrics]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleLoadDataset = async (dirPath) => {
    setDataLoading(true);
    setDataBanner(null);
    try {
      const res = await apiFetch("/api/data/load", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ data_dir: dirPath || null }),
      });
      await bootstrapAll();
      setDataBanner({
        type: "success",
        text: `Loaded ${fmtInt(res.total_orders)} orders (${res.data_source}). Best models: ${res.reg_best_model} & ${res.clf_best_model}.`,
      });
    } catch (err) {
      setDataBanner({ type: "error", text: err.message });
    } finally {
      setDataLoading(false);
    }
  };

  const handlePredict = async () => {
    setPredicting(true);
    try {
      const res = await apiFetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(predForm),
      });
      setPrediction(res);
    } catch (err) {
      setDataBanner({ type: "error", text: err.message });
    } finally {
      setPredicting(false);
    }
  };

  const handleSendChat = async (customQuery) => {
    const q = (customQuery ?? chatInput).trim();
    if (!q || chatLoading) return;
    setChatInput("");
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setChatLoading(true);
    try {
      const res = await apiFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          intent: res.intent,
          entities: res.entities,
          chart: res.chart,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${err.message}`, intent: "error" },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  const toggleMulti = (list, setter, item) => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const tabs = [
    { id: "overview", label: "Executive Overview" },
    { id: "delivery", label: "Delivery & Operations" },
    { id: "segments", label: "Customer Segments (RFM)" },
    { id: "predict", label: "What-If Predictions" },
    { id: "chat", label: "BI Assistant" },
  ];

  const kpis = overview?.kpis;

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* ── Sidebar ── */}
      <aside className="w-full lg:w-80 bg-slate-900 text-slate-100 flex-shrink-0 p-6 flex flex-col gap-5">
        <div>
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-extrabold tracking-tight text-white">Olist BI Platform</h1>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-300 border border-blue-400/30">
              v2.0
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            FastAPI + DuckDB + scikit-learn + React
          </p>
          <div className="mt-3 flex items-center justify-between text-xs bg-slate-800/80 border border-slate-700/80 rounded-lg px-3 py-2">
            <span className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${health ? "bg-emerald-400" : "bg-amber-400"}`} />
              {health ? "API Connected" : "Connecting..."}
            </span>
            <a
              href="/docs"
              target="_blank"
              rel="noreferrer"
              className="text-blue-400 hover:text-blue-300 font-medium underline"
            >
              Swagger /docs
            </a>
          </div>
        </div>

        {/* Data Source Loader */}
        <div className="bg-slate-800/60 border border-slate-700/70 rounded-xl p-3.5 space-y-2.5">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Data Source
          </div>
          <div className="text-xs text-emerald-300 font-medium break-all">
            {filterOpts?.data_source || "Loading..."}
          </div>
          <input
            type="text"
            value={csvDirInput}
            onChange={(e) => setCsvDirInput(e.target.value)}
            placeholder="Optional CSV folder path..."
            className="w-full text-xs bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
          <div className="flex gap-2">
            <button
              onClick={() => handleLoadDataset(csvDirInput.trim())}
              disabled={dataLoading || !csvDirInput.trim()}
              className="flex-1 text-xs font-semibold bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white py-1.5 rounded-lg transition"
            >
              {dataLoading ? "Loading..." : "Load CSVs"}
            </button>
            <button
              onClick={() => { setCsvDirInput(""); handleLoadDataset(null); }}
              disabled={dataLoading}
              className="text-xs font-semibold bg-slate-700 hover:bg-slate-600 text-slate-200 px-2.5 py-1.5 rounded-lg transition"
            >
              Synthetic
            </button>
          </div>
        </div>

        {/* Filters */}
        {filterOpts && (
          <div className="space-y-4 flex-1 overflow-y-auto custom-scrollbar pr-1">
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Year Range
                </span>
                <button
                  onClick={() => {
                    setYearMin(filterOpts.min_year);
                    setYearMax(filterOpts.max_year);
                    setSelectedStatuses(filterOpts.statuses);
                    setSelectedStates([]);
                    setSelectedCategory("");
                  }}
                  className="text-[11px] text-blue-400 hover:text-blue-300"
                >
                  Reset all
                </button>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={yearMin}
                  onChange={(e) => setYearMin(Math.min(Number(e.target.value), yearMax))}
                  className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                >
                  {[2016, 2017, 2018].map((y) => (
                    <option key={y} value={y}>From {y}</option>
                  ))}
                </select>
                <select
                  value={yearMax}
                  onChange={(e) => setYearMax(Math.max(Number(e.target.value), yearMin))}
                  className="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                >
                  {[2016, 2017, 2018].map((y) => (
                    <option key={y} value={y}>To {y}</option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Order Status
              </div>
              <div className="flex flex-wrap gap-1.5">
                {filterOpts.statuses.map((st) => {
                  const active = selectedStatuses.includes(st);
                  return (
                    <button
                      key={st}
                      onClick={() => toggleMulti(selectedStatuses, setSelectedStatuses, st)}
                      className={`text-xs px-2.5 py-1 rounded-full border transition ${
                        active
                          ? "bg-blue-600 border-blue-500 text-white"
                          : "bg-slate-800 border-slate-700 text-slate-400 hover:text-white"
                      }`}
                    >
                      {st}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Customer States {selectedStates.length > 0 ? `(${selectedStates.length})` : "(All)"}
              </div>
              <div className="flex flex-wrap gap-1">
                {filterOpts.states.slice(0, 12).map((st) => {
                  const active = selectedStates.includes(st);
                  return (
                    <button
                      key={st}
                      onClick={() => toggleMulti(selectedStates, setSelectedStates, st)}
                      className={`text-[11px] font-medium px-2 py-0.5 rounded border transition ${
                        active
                          ? "bg-teal-600 border-teal-500 text-white"
                          : "bg-slate-800 border-slate-700 text-slate-400 hover:text-white"
                      }`}
                    >
                      {st}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
                Category Filter
              </div>
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
              >
                <option value="">All Categories</option>
                {filterOpts.categories.map((cat) => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </div>
          </div>
        )}

        <div className="pt-3 border-t border-slate-800 text-[11px] text-slate-400 flex justify-between">
          <span>Filtered Orders:</span>
          <strong className="text-slate-200">{kpis ? fmtInt(kpis.total_orders) : "—"}</strong>
        </div>
      </aside>

      {/* ── Main Content ── */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Top Nav Tabs */}
        <header className="bg-white border-b border-slate-200 px-6 pt-4 sticky top-0 z-20">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                Brazilian E-Commerce Analytics &amp; ML Intelligence
              </h2>
              <p className="text-xs text-slate-500">
                Anti-grain-inflation DuckDB warehouse • Multi-model scikit-learn pipeline • Centroid-aligned RFM
              </p>
            </div>
            {modelMetrics && (
              <div className="flex items-center gap-2 text-xs">
                <span className="px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 font-medium border border-indigo-200">
                  Reg: {modelMetrics.regression.best_model} (R² {modelMetrics.regression.r2})
                </span>
                <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 font-medium border border-emerald-200">
                  Clf: {modelMetrics.classification.best_model} (F1 {fmtPct(modelMetrics.classification.f1)})
                </span>
              </div>
            )}
          </div>

          <nav className="flex gap-1 overflow-x-auto">
            {tabs.map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`px-4 py-2.5 text-sm font-semibold whitespace-nowrap border-b-2 transition ${
                  activeTab === t.id
                    ? "border-blue-600 text-blue-600"
                    : "border-transparent text-slate-500 hover:text-slate-800"
                }`}
              >
                {t.label}
              </button>
            ))}
          </nav>
        </header>

        <div className="p-6 space-y-6 max-w-[1440px] w-full mx-auto">
          {dataBanner && (
            <div
              className={`rounded-xl px-4 py-3 text-sm border flex items-center justify-between ${
                dataBanner.type === "error"
                  ? "bg-rose-50 border-rose-200 text-rose-800"
                  : "bg-emerald-50 border-emerald-200 text-emerald-800"
              }`}
            >
              <span>{dataBanner.text}</span>
              <button onClick={() => setDataBanner(null)} className="font-bold ml-4">×</button>
            </div>
          )}

          {/* ═══════════════ TAB 1: EXECUTIVE OVERVIEW ═══════════════ */}
          {activeTab === "overview" && overview && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
                {[
                  { label: "Total Orders", val: fmtInt(kpis.total_orders), sub: "Unique orders" },
                  { label: "Total Revenue", val: fmtBRL(kpis.total_revenue), sub: "Order-grain sum" },
                  { label: "Avg Order Value", val: fmtBRL(kpis.avg_order_value), sub: `Avg freight ${fmtBRL(kpis.avg_freight)}` },
                  { label: "On-Time Delivery", val: fmtPct(kpis.on_time_delivery_rate), sub: `${fmtInt(kpis.late_orders)} late orders` },
                  { label: "Avg Review Score", val: `${kpis.avg_review_score.toFixed(2)} / 5`, sub: "Customer satisfaction" },
                ].map((card, i) => (
                  <div key={i} className="kpi-card bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      {card.label}
                    </div>
                    <div className="text-2xl font-extrabold text-slate-900 mt-1.5">{card.val}</div>
                    <div className="text-xs text-slate-500 mt-1">{card.sub}</div>
                  </div>
                ))}
              </div>

              <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                <PlotlyChart
                  height={350}
                  data={[
                    {
                      x: overview.monthly_sales.map((m) => m.order_year_month),
                      y: overview.monthly_sales.map((m) => m.total_revenue),
                      type: "scatter",
                      mode: "lines+markers",
                      fill: "tozeroy",
                      name: "Revenue (R$)",
                      line: { color: "#2563eb", width: 2.5 },
                      fillcolor: "rgba(37, 99, 235, 0.12)",
                    },
                    {
                      x: overview.monthly_sales.map((m) => m.order_year_month),
                      y: overview.monthly_sales.map((m) => m.total_orders),
                      type: "bar",
                      yaxis: "y2",
                      name: "Orders",
                      marker: { color: "rgba(13, 148, 136, 0.35)" },
                    },
                  ]}
                  layout={{
                    title: "Monthly Revenue & Order Volume Trend",
                    yaxis: { title: "Revenue (R$)" },
                    yaxis2: { title: "Orders", overlaying: "y", side: "right", showgrid: false },
                    legend: { orientation: "h", y: 1.12 },
                  }}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={380}
                    data={[
                      {
                        x: overview.category_performance.slice(0, 12).map((c) => c.total_revenue).reverse(),
                        y: overview.category_performance.slice(0, 12).map((c) => c.product_category_name).reverse(),
                        type: "bar",
                        orientation: "h",
                        marker: { color: "#0d9488" },
                      },
                    ]}
                    layout={{
                      title: "Top 12 Product Categories by Revenue",
                      margin: { l: 165, r: 20, t: 44, b: 44 },
                      xaxis: { title: "Revenue (R$)" },
                    }}
                  />
                </div>

                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={380}
                    data={[
                      {
                        labels: overview.payment_breakdown.map((p) => p.payment_type),
                        values: overview.payment_breakdown.map((p) => p.total_orders),
                        type: "pie",
                        hole: 0.48,
                        marker: { colors: ["#2563eb", "#0d9488", "#f59e0b", "#6366f1"] },
                      },
                    ]}
                    layout={{ title: "Orders by Payment Method" }}
                  />
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                <button
                  onClick={() => setShowMonthlyTable(!showMonthlyTable)}
                  className="text-sm font-semibold text-blue-600 hover:text-blue-700"
                >
                  {showMonthlyTable ? "Hide" : "Show"} Monthly Performance Table ({overview.monthly_sales.length} months)
                </button>
                {showMonthlyTable && (
                  <div className="mt-4 overflow-x-auto">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-50 text-slate-500 uppercase">
                        <tr>
                          <th className="px-3 py-2">Month</th>
                          <th className="px-3 py-2">Orders</th>
                          <th className="px-3 py-2">Revenue</th>
                          <th className="px-3 py-2">AOV</th>
                          <th className="px-3 py-2">MoM Growth</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {overview.monthly_sales.map((m) => (
                          <tr key={m.order_year_month}>
                            <td className="px-3 py-2 font-medium">{m.order_year_month}</td>
                            <td className="px-3 py-2">{fmtInt(m.total_orders)}</td>
                            <td className="px-3 py-2">{fmtBRL(m.total_revenue)}</td>
                            <td className="px-3 py-2">{fmtBRL(m.avg_order_value)}</td>
                            <td className={`px-3 py-2 font-semibold ${m.mom_growth_pct >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                              {m.mom_growth_pct >= 0 ? "+" : ""}{m.mom_growth_pct}%
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ═══════════════ TAB 2: DELIVERY & OPERATIONS ═══════════════ */}
          {activeTab === "delivery" && delivery && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {[
                  { label: "Avg Delivery Time", val: `${delivery.summary.avg_delivery_days} days` },
                  { label: "Avg Delay vs Estimate", val: `${delivery.summary.avg_delay_days >= 0 ? "+" : ""}${delivery.summary.avg_delay_days} days` },
                  { label: "On-Time Rate", val: fmtPct(delivery.summary.on_time_rate) },
                  { label: "Avg Route Distance", val: `${delivery.summary.avg_distance_km} km` },
                ].map((c, i) => (
                  <div key={i} className="kpi-card bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">{c.label}</div>
                    <div className="text-2xl font-extrabold text-slate-900 mt-1.5">{c.val}</div>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={350}
                    data={[
                      {
                        x: delivery.review_distribution.map((r) => `${r.score} ★`),
                        y: delivery.review_distribution.map((r) => r.count),
                        type: "bar",
                        marker: { color: ["#dc2626", "#f97316", "#eab308", "#84cc16", "#16a34a"] },
                      },
                    ]}
                    layout={{ title: "Customer Review Score Distribution", yaxis: { title: "Orders" } }}
                  />
                </div>

                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={350}
                    data={[
                      {
                        x: delivery.delay_values,
                        type: "histogram",
                        nbinsx: 35,
                        marker: { color: "#4f46e5" },
                      },
                    ]}
                    layout={{
                      title: "Delivery Delay Distribution (Actual − Estimated Days)",
                      xaxis: { title: "Delay (days)" },
                      yaxis: { title: "Orders" },
                      shapes: [
                        { type: "line", x0: 0, x1: 0, y0: 0, y1: 1, yref: "paper", line: { color: "#dc2626", dash: "dash", width: 2 } },
                      ],
                    }}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={430}
                    data={[
                      {
                        x: delivery.state_delivery.slice(0, 15).map((s) => s.avg_delay_days).reverse(),
                        y: delivery.state_delivery.slice(0, 15).map((s) => s.customer_state).reverse(),
                        type: "bar",
                        orientation: "h",
                        marker: {
                          color: delivery.state_delivery
                            .slice(0, 15)
                            .map((s) => (s.avg_delay_days > 0 ? "#dc2626" : "#0d9488"))
                            .reverse(),
                        },
                      },
                    ]}
                    layout={{
                      title: "Top 15 States by Average Delivery Delay",
                      xaxis: { title: "Avg Delay (days)" },
                      margin: { l: 60, r: 20, t: 44, b: 44 },
                    }}
                  />
                </div>

                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={430}
                    data={[
                      {
                        x: delivery.freight_scatter.filter((p) => p.is_late === 0).map((p) => p.freight_value),
                        y: delivery.freight_scatter.filter((p) => p.is_late === 0).map((p) => p.delivery_days),
                        mode: "markers",
                        type: "scatter",
                        name: "On-Time",
                        marker: { color: "#0d9488", opacity: 0.6, size: 7 },
                      },
                      {
                        x: delivery.freight_scatter.filter((p) => p.is_late === 1).map((p) => p.freight_value),
                        y: delivery.freight_scatter.filter((p) => p.is_late === 1).map((p) => p.delivery_days),
                        mode: "markers",
                        type: "scatter",
                        name: "Late",
                        marker: { color: "#dc2626", opacity: 0.65, size: 7 },
                      },
                    ]}
                    layout={{
                      title: "Freight Cost vs Actual Delivery Days",
                      xaxis: { title: "Freight Value (R$)" },
                      yaxis: { title: "Delivery Days" },
                      legend: { orientation: "h", y: 1.1 },
                    }}
                  />
                </div>
              </div>
            </div>
          )}

          {/* ═══════════════ TAB 3: CUSTOMER SEGMENTS (RFM) ═══════════════ */}
          {activeTab === "segments" && segments && (
            <div className="space-y-6">
              <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm overflow-x-auto">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">
                      K-Means Customer Segments (Optimal k = {segments.optimal_k})
                    </h3>
                    <p className="text-xs text-slate-500">
                      Cluster labels are mapped directly from K-Means centroids using standardized Recency, log-Frequency, and log-Monetary.
                    </p>
                  </div>
                  <div className="inline-flex rounded-lg bg-slate-100 p-1 text-xs font-semibold">
                    <button
                      onClick={() => setRfmView("2d")}
                      className={`px-3 py-1 rounded-md ${rfmView === "2d" ? "bg-white shadow text-blue-600" : "text-slate-600"}`}
                    >
                      2D Bubble
                    </button>
                    <button
                      onClick={() => setRfmView("3d")}
                      className={`px-3 py-1 rounded-md ${rfmView === "3d" ? "bg-white shadow text-blue-600" : "text-slate-600"}`}
                    >
                      3D Scatter
                    </button>
                  </div>
                </div>

                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-500 uppercase">
                    <tr>
                      <th className="px-3 py-2">Cluster</th>
                      <th className="px-3 py-2">Segment</th>
                      <th className="px-3 py-2">Customers</th>
                      <th className="px-3 py-2">Avg Recency (d)</th>
                      <th className="px-3 py-2">Avg Frequency</th>
                      <th className="px-3 py-2">Avg Monetary</th>
                      <th className="px-3 py-2">Total Revenue</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {segments.summary.map((row) => (
                      <tr key={row.cluster}>
                        <td className="px-3 py-2.5 font-mono">#{row.cluster}</td>
                        <td className="px-3 py-2.5 font-bold text-slate-900">{row.segment}</td>
                        <td className="px-3 py-2.5">{fmtInt(row.customers)}</td>
                        <td className="px-3 py-2.5">{row.avg_recency}</td>
                        <td className="px-3 py-2.5">{row.avg_frequency}</td>
                        <td className="px-3 py-2.5">{fmtBRL(row.avg_monetary)}</td>
                        <td className="px-3 py-2.5 font-semibold">{fmtBRL(row.total_revenue)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  {rfmView === "2d" ? (
                    <PlotlyChart
                      height={410}
                      data={segments.summary.map((s, idx) => {
                        const pts = segments.points.filter((p) => p.segment === s.segment);
                        const palette = ["#2563eb", "#0d9488", "#f59e0b", "#dc2626", "#7c3aed"];
                        return {
                          x: pts.map((p) => p.recency),
                          y: pts.map((p) => p.monetary),
                          mode: "markers",
                          type: "scatter",
                          name: s.segment,
                          marker: {
                            size: pts.map((p) => Math.min(28, 6 + p.frequency * 4)),
                            color: palette[idx % palette.length],
                            opacity: 0.72,
                          },
                        };
                      })}
                      layout={{
                        title: "RFM 2D Segments (Recency vs Monetary, size = Frequency)",
                        xaxis: { title: "Recency (days since last purchase)" },
                        yaxis: { title: "Monetary (R$)" },
                      }}
                    />
                  ) : (
                    <PlotlyChart
                      height={410}
                      data={segments.summary.map((s, idx) => {
                        const pts = segments.points.filter((p) => p.segment === s.segment);
                        const palette = ["#2563eb", "#0d9488", "#f59e0b", "#dc2626", "#7c3aed"];
                        return {
                          x: pts.map((p) => p.recency),
                          y: pts.map((p) => p.frequency),
                          z: pts.map((p) => p.monetary),
                          mode: "markers",
                          type: "scatter3d",
                          name: s.segment,
                          marker: { size: 4, color: palette[idx % palette.length], opacity: 0.75 },
                        };
                      })}
                      layout={{
                        title: "3D RFM Cluster Space",
                        scene: {
                          xaxis: { title: "Recency" },
                          yaxis: { title: "Frequency" },
                          zaxis: { title: "Monetary" },
                        },
                      }}
                    />
                  )}
                </div>

                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
                  <PlotlyChart
                    height={410}
                    data={[
                      {
                        x: segments.inertias.map((d) => d.k),
                        y: segments.inertias.map((d) => d.inertia),
                        type: "scatter",
                        mode: "lines+markers",
                        name: "Inertia",
                        line: { color: "#2563eb" },
                      },
                      {
                        x: segments.silhouettes.map((d) => d.k),
                        y: segments.silhouettes.map((d) => d.score),
                        type: "scatter",
                        mode: "lines+markers",
                        yaxis: "y2",
                        name: "Silhouette",
                        line: { color: "#16a34a", dash: "dot" },
                      },
                    ]}
                    layout={{
                      title: "Elbow & Silhouette Selection",
                      xaxis: { title: "k (clusters)", dtick: 1 },
                      yaxis: { title: "Inertia" },
                      yaxis2: { title: "Silhouette", overlaying: "y", side: "right", showgrid: false },
                      legend: { orientation: "h", y: 1.12 },
                    }}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                {segments.summary.map((row) => (
                  <div key={row.cluster} className="bg-blue-50/70 border border-blue-200/80 rounded-2xl p-4">
                    <div className="text-sm font-bold text-blue-950">{row.segment}</div>
                    <p className="text-xs text-blue-900/80 mt-1.5 leading-relaxed">{row.recommendation}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ═══════════════ TAB 4: PREDICTIVE ANALYTICS ═══════════════ */}
          {activeTab === "predict" && modelMetrics && (
            <div className="space-y-6">
              {/* Benchmarks */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-base font-bold text-slate-900">Regression Benchmark (Delivery Days)</h3>
                    <span className="text-xs font-semibold text-blue-700 bg-blue-50 px-2.5 py-1 rounded-full">
                      Baseline RMSE: {modelMetrics.regression.baseline_rmse}d
                    </span>
                  </div>
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-slate-500 uppercase">
                      <tr>
                        <th className="px-3 py-2">Model</th>
                        <th className="px-3 py-2">RMSE (days)</th>
                        <th className="px-3 py-2">MAE (days)</th>
                        <th className="px-3 py-2">R²</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {modelMetrics.regression.comparison.map((m) => (
                        <tr key={m.model} className={m.model === modelMetrics.regression.best_model ? "bg-blue-50/50 font-semibold" : ""}>
                          <td className="px-3 py-2">{m.model}</td>
                          <td className="px-3 py-2">{m.rmse}</td>
                          <td className="px-3 py-2">{m.mae}</td>
                          <td className="px-3 py-2">{m.r2}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <PlotlyChart
                    height={260}
                    data={[
                      {
                        x: modelMetrics.regression.feature_importance.slice(0, 7).map((f) => f.importance).reverse(),
                        y: modelMetrics.regression.feature_importance.slice(0, 7).map((f) => f.feature).reverse(),
                        type: "bar",
                        orientation: "h",
                        marker: { color: "#2563eb" },
                      },
                    ]}
                    layout={{
                      title: "Top Regression Feature Drivers",
                      margin: { l: 155, r: 16, t: 38, b: 36 },
                    }}
                  />
                </div>

                <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-base font-bold text-slate-900">Classification Benchmark (Late Risk)</h3>
                    <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full">
                      ROC-AUC: {modelMetrics.classification.roc_auc}
                    </span>
                  </div>
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-slate-500 uppercase">
                      <tr>
                        <th className="px-3 py-2">Model</th>
                        <th className="px-3 py-2">Accuracy</th>
                        <th className="px-3 py-2">Precision</th>
                        <th className="px-3 py-2">Recall</th>
                        <th className="px-3 py-2">F1</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {modelMetrics.classification.comparison.map((m) => (
                        <tr key={m.model} className={m.model === modelMetrics.classification.best_model ? "bg-emerald-50/50 font-semibold" : ""}>
                          <td className="px-3 py-2">{m.model}</td>
                          <td className="px-3 py-2">{fmtPct(m.accuracy)}</td>
                          <td className="px-3 py-2">{fmtPct(m.precision)}</td>
                          <td className="px-3 py-2">{fmtPct(m.recall)}</td>
                          <td className="px-3 py-2">{fmtPct(m.f1)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <PlotlyChart
                    height={260}
                    data={[
                      {
                        z: modelMetrics.classification.confusion_matrix,
                        x: ["Pred On-Time", "Pred Late"],
                        y: ["Actual On-Time", "Actual Late"],
                        type: "heatmap",
                        colorscale: "Blues",
                        texttemplate: "%{z}",
                        showscale: false,
                      },
                    ]}
                    layout={{
                      title: `Confusion Matrix (${modelMetrics.classification.best_model})`,
                      margin: { l: 100, r: 20, t: 38, b: 40 },
                    }}
                  />
                </div>
              </div>

              {/* What-If Simulator */}
              <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm space-y-5">
                <div>
                  <h3 className="text-base font-bold text-slate-900">What-If Order Delivery &amp; Risk Simulator</h3>
                  <p className="text-xs text-slate-500">
                    Select category, origin/destination states, and order parameters to run live inference via FastAPI.
                  </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4 text-xs">
                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">Product Category</label>
                    <select
                      value={predForm.product_category_name}
                      onChange={(e) => setPredForm({ ...predForm, product_category_name: e.target.value })}
                      className="w-full border border-slate-300 rounded-lg px-2.5 py-2"
                    >
                      {(filterOpts?.categories || []).map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">Origin State (Seller)</label>
                    <select
                      value={predForm.seller_state}
                      onChange={(e) => setPredForm({ ...predForm, seller_state: e.target.value })}
                      className="w-full border border-slate-300 rounded-lg px-2.5 py-2"
                    >
                      {(filterOpts?.seller_states || ["SP"]).map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">Destination State (Customer)</label>
                    <select
                      value={predForm.customer_state}
                      onChange={(e) => setPredForm({ ...predForm, customer_state: e.target.value })}
                      className="w-full border border-slate-300 rounded-lg px-2.5 py-2"
                    >
                      {(filterOpts?.states || ["SP"]).map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">
                      Freight Cost: R$ {predForm.freight_value}
                    </label>
                    <input
                      type="range" min="5" max="200" step="1"
                      value={predForm.freight_value}
                      onChange={(e) => setPredForm({ ...predForm, freight_value: Number(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">
                      Estimated Window: {predForm.estimated_days} days
                    </label>
                    <input
                      type="range" min="5" max="50" step="1"
                      value={predForm.estimated_days}
                      onChange={(e) => setPredForm({ ...predForm, estimated_days: Number(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">
                      Item Revenue: R$ {predForm.item_revenue}
                    </label>
                    <input
                      type="range" min="15" max="2000" step="10"
                      value={predForm.item_revenue}
                      onChange={(e) => {
                        const rev = Number(e.target.value);
                        setPredForm({ ...predForm, item_revenue: rev, total_payment: rev + predForm.freight_value });
                      }}
                      className="w-full accent-blue-600"
                    />
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">
                      Total Items: {predForm.total_items}
                    </label>
                    <input
                      type="range" min="1" max="15" step="1"
                      value={predForm.total_items}
                      onChange={(e) => setPredForm({ ...predForm, total_items: Number(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">
                      Weight: {predForm.avg_product_weight_g} g
                    </label>
                    <input
                      type="range" min="100" max="20000" step="100"
                      value={predForm.avg_product_weight_g}
                      onChange={(e) => setPredForm({ ...predForm, avg_product_weight_g: Number(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>

                  <div>
                    <label className="font-semibold text-slate-600 block mb-1">
                      Volume: {predForm.avg_volume_cm3} cm³
                    </label>
                    <input
                      type="range" min="200" max="50000" step="200"
                      value={predForm.avg_volume_cm3}
                      onChange={(e) => setPredForm({ ...predForm, avg_volume_cm3: Number(e.target.value) })}
                      className="w-full accent-blue-600"
                    />
                  </div>

                  <div className="flex items-end">
                    <button
                      onClick={handlePredict}
                      disabled={predicting}
                      className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2.5 px-4 rounded-xl transition shadow-sm"
                    >
                      {predicting ? "Predicting..." : "Run Prediction"}
                    </button>
                  </div>
                </div>

                {prediction && (
                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 pt-4 border-t border-slate-100 items-center">
                    <div>
                      <PlotlyChart
                        height={240}
                        data={[
                          {
                            type: "indicator",
                            mode: "gauge+number",
                            value: prediction.predicted_days,
                            title: { text: "Predicted Delivery (Days)" },
                            gauge: {
                              axis: { range: [0, 50] },
                              bar: { color: "#2563eb" },
                              steps: [
                                { range: [0, 12], color: "#dcfce7" },
                                { range: [12, 24], color: "#fef9c3" },
                                { range: [24, 50], color: "#fee2e2" },
                              ],
                            },
                          },
                        ]}
                        layout={{ margin: { t: 40, b: 10, l: 25, r: 25 } }}
                      />
                    </div>

                    <div className="space-y-3">
                      <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Late Delivery Risk
                      </div>
                      <div className="flex items-baseline gap-3">
                        <span className="text-3xl font-extrabold text-slate-900">
                          {fmtPct(prediction.late_probability)}
                        </span>
                        <span
                          className={`text-xs font-bold px-2.5 py-1 rounded-full ${
                            prediction.risk_level === "Low Risk"
                              ? "bg-emerald-100 text-emerald-800"
                              : prediction.risk_level === "Medium Risk"
                              ? "bg-amber-100 text-amber-800"
                              : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {prediction.risk_level}
                        </span>
                      </div>
                      <div className="w-full h-3 bg-slate-200 rounded-full overflow-hidden">
                        <div
                          className={`h-full transition-all ${
                            prediction.late_probability < 0.3
                              ? "bg-emerald-500"
                              : prediction.late_probability < 0.6
                              ? "bg-amber-500"
                              : "bg-rose-600"
                          }`}
                          style={{ width: `${Math.round(prediction.late_probability * 100)}%` }}
                        />
                      </div>
                      <div className="text-xs text-slate-500">
                        Route: <strong>{predForm.seller_state} → {predForm.customer_state}</strong> ({prediction.distance_km} km •{" "}
                        {prediction.is_same_state ? "Intra-state" : "Inter-state"})
                      </div>
                    </div>

                    <div className="bg-slate-50 rounded-xl p-4 border border-slate-200/70 space-y-2">
                      <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Top Local Drivers (vs SP→SP Baseline)
                      </div>
                      {prediction.drivers.length === 0 ? (
                        <div className="text-xs text-slate-500">Close to baseline delivery profile.</div>
                      ) : (
                        prediction.drivers.map((d, idx) => (
                          <div key={idx} className="flex items-center justify-between text-xs">
                            <span className="text-slate-700 font-medium">{d.feature}</span>
                            <span className={`font-semibold ${d.impact_days > 0 ? "text-rose-600" : "text-emerald-600"}`}>
                              {d.impact_days > 0 ? "+" : ""}{d.impact_days} days
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ═══════════════ TAB 5: BI ASSISTANT ═══════════════ */}
          {activeTab === "chat" && (
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm flex flex-col h-[76vh]">
              <div className="p-4 border-b border-slate-100 flex flex-wrap gap-2">
                {[
                  "Give me a KPI summary",
                  "Show monthly sales in SP for 2018",
                  "What are the best selling categories?",
                  "How is delivery performance in RJ?",
                  "Tell me about customer segments",
                  "Which states have the most orders?",
                  "What payment methods do customers use?",
                ].map((q) => (
                  <button
                    key={q}
                    onClick={() => handleSendChat(q)}
                    className="text-xs bg-blue-50 hover:bg-blue-100 text-blue-700 font-medium px-3 py-1.5 rounded-full border border-blue-200/80 transition"
                  >
                    {q}
                  </button>
                ))}
              </div>

              <div className="flex-1 overflow-y-auto custom-scrollbar p-5 space-y-4">
                {messages.map((m, idx) => (
                  <div
                    key={idx}
                    className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={`max-w-3xl rounded-2xl px-4 py-3 text-sm ${
                        m.role === "user"
                          ? "bg-blue-600 text-white"
                          : "bg-slate-100 text-slate-800 border border-slate-200/70"
                      }`}
                    >
                      {m.role === "user" ? (
                        <div>{m.content}</div>
                      ) : (
                        <div className="space-y-2">
                          <div className="flex flex-wrap items-center gap-1.5 mb-1">
                            {m.intent && (
                              <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-white text-slate-600 border border-slate-200">
                                intent: {m.intent}
                              </span>
                            )}
                            {m.entities?.states?.length > 0 && (
                              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200">
                                states: {m.entities.states.join(", ")}
                              </span>
                            )}
                            {m.entities?.years?.length > 0 && (
                              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                                years: {m.entities.years.join(", ")}
                              </span>
                            )}
                          </div>
                          {formatAssistantText(m.content)}
                          {m.chart && (
                            <div className="mt-3 bg-white rounded-xl p-2 border border-slate-200">
                              <PlotlyChart
                                height={280}
                                data={[
                                  {
                                    x: m.chart.x,
                                    y: m.chart.y,
                                    type: "bar",
                                    orientation: m.chart.type === "barh" ? "h" : "v",
                                    marker: { color: "#2563eb" },
                                  },
                                ]}
                                layout={{
                                  title: m.chart.title,
                                  margin: { l: m.chart.type === "barh" ? 155 : 50, r: 16, t: 38, b: 44 },
                                }}
                              />
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                <div ref={chatEndRef} />
              </div>

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  handleSendChat();
                }}
                className="p-4 border-t border-slate-100 flex gap-2"
              >
                <input
                  type="text"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  placeholder="Ask about sales, delivery delays by state (e.g. RJ), segments, reviews..."
                  className="flex-1 border border-slate-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-blue-500"
                />
                <button
                  type="submit"
                  disabled={chatLoading}
                  className="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-5 py-2.5 rounded-xl text-sm transition"
                >
                  {chatLoading ? "..." : "Send"}
                </button>
              </form>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
