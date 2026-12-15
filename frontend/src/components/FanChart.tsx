import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Line,
} from "recharts"
import { Target } from "lucide-react"

export interface FanChartProps {
  months: number[]
  p10: number[]
  p25: number[]
  p50: number[]
  p75: number[]
  p90: number[]
  target?: number
  realValues?: boolean
}

/** Grafico a ventaglio Monte Carlo: fasce percentile P10/P25/P50/P75/P90. */
export function FanChart({
  months,
  p10,
  p25,
  p50,
  p75,
  p90,
  target,
  realValues = false,
}: FanChartProps) {
  const data = months.map((m, i) => ({
    month: `M${m}`,
    p10: p10[i] ?? 0,
    p25: p25[i] ?? 0,
    p50: p50[i] ?? 0,
    p75: p75[i] ?? 0,
    p90: p90[i] ?? 0,
  }))

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 h-[340px]">
      <div className="flex items-center gap-2 mb-3">
        <Target className="w-5 h-5 text-indigo-600" />
        <h3 className="text-sm font-medium text-gray-800">
          Fan chart Monte Carlo {realValues ? "(valori reali)" : "(valori nominali)"}
        </h3>
      </div>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="fanBand1" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#2563eb" stopOpacity={0.16} />
              <stop offset="100%" stopColor="#2563eb" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="fanBand2" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6366f1" stopOpacity={0.12} />
              <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
          <XAxis dataKey="month" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
          <YAxis tick={{ fontSize: 10 }} />
          <Tooltip
            contentStyle={{ backgroundColor: "#fff", border: "1px solid #e2e8f0" }}
            formatter={(v: number) => `€${Math.round(v).toLocaleString("it-IT")}`}
          />
          <Legend verticalAlign="top" align="center" />

          {/* Bande esterne P10-P90 e interne P25-P75 */}
          <Area type="monotone" dataKey="p90" stroke="#ef4444" fillOpacity={0} />
          <Area type="monotone" dataKey="p10" stroke="#ef4444" fillOpacity={0} />
          <Area type="monotone" dataKey="p90" stroke="#ef4444" fill="#ef4444" fillOpacity={0.06} />
          <Area type="monotone" dataKey="p10" stroke="#ef4444" fill="#ef4444" fillOpacity={0.06} />

          <Area type="monotone" dataKey="p75" stroke="#6366f1" fillOpacity={0} />
          <Area type="monotone" dataKey="p25" stroke="#6366f1" fillOpacity={0} />
          <Area type="monotone" dataKey="p75" stroke="#6366f1" fill="#6366f1" fillOpacity={0.12} />
          <Area type="monotone" dataKey="p25" stroke="#6366f1" fill="#6366f1" fillOpacity={0.12} />

          {/* Mediana P50 */}
          <Line type="monotone" dataKey="p50" stroke="#2563eb" strokeWidth={2.5} dot={false} />

          {target && (
            <Line type="monotone" dataKey="p50" stroke="#10b981" strokeWidth={2} strokeDasharray="4 4" />
          )}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}