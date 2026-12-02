import {
    Bar, BarChart, CartesianGrid, Legend, PolarAngleAxis, PolarGrid, PolarRadiusAxis,
    Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
  } from 'recharts'
  const SERIES = [
    { id: 'bm25', label: 'BM25 Custom', color: '#0c5655' },
    { id: 'lm_dirichlet', label: 'LM Dirichlet', color: '#59736e' },
    { id: 'baseline', label: 'Baseline', color: '#965b3e' },
  ]
  const METRICS = [
    ['Precision@10', 'precision_at_10'],
    ['Recall', 'recall'],
    ['F1-Score', 'f1'],
    ['MAP', 'map'],
  ]
  export default function EvaluationCharts({ models }) {
    const chartData = METRICS.map(([metric, key]) => ({
      metric,
      ...Object.fromEntries(SERIES.map(({ id }) => [id, models.find((row) => row.id === id)?.[key] ?? null])),
    }))
    return (
      <div className="charts-grid">
        <section className="panel chart-panel">
          <h2>Grouped Bar Chart</h2>
          <p>P@10 · Recall · F1 · MAP across model configurations</p>
          <div className="chart-area" role="img" aria-label="Grouped bar chart of retrieval evaluation metrics">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 12, right: 8, left: -25, bottom: 12 }} barGap={3}>
                <CartesianGrid strokeDasharray="3 4" vertical={false} stroke="#e1e3e2" />
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(value) => typeof value === 'number' ? value.toFixed(4) : 'N/A'} />
                <Legend iconType="circle" wrapperStyle={{ fontSize: 11, paddingTop: 10 }} />
                {SERIES.map((series) => <Bar key={series.id} dataKey={series.id} name={series.label} fill={series.color} radius={[3, 3, 0, 0]} maxBarSize={26} />)}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
        <section className="panel chart-panel">
          <h2>Radar Chart</h2>
          <p>Multi-metric balance profile</p>
          <div className="chart-area" role="img" aria-label="Radar chart of model evaluation metrics">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={chartData} outerRadius="67%">
                <PolarGrid stroke="#d6dddd" />
                <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                {SERIES.map((series) => <Radar key={series.id} name={series.label} dataKey={series.id} stroke={series.color} fill={series.color} fillOpacity={0.08} strokeWidth={2} />)}
                <Legend iconType="circle" wrapperStyle={{ fontSize: 11 }} />
                <Tooltip formatter={(value) => typeof value === 'number' ? value.toFixed(4) : 'N/A'} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>
    )
  }