import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts"
import { CreditCard } from "lucide-react"

type Stat = { label: string; value: string; delta?: string }

export interface NetWorthChartProps {
  months: number[]
  p10: number[]
  p50: number[]
  p90: number[]
  stats: Stat[]
}

const COLORS = {
  p10: "#ef4444",
  p50: "#2563eb",
  p90: "#10b981",
  band: "rgba(37, 99, 235, 0.12)",
}

/** Grafico andamento patrimonio netto con fascia di confidenza P10-P90 e mediana P50. */
export function NetWorthChart({
  months,
  p10,
  p50,
  p90,
  stats,
}: NetWorthChartProps) {
  const data = months.map((m, i) => ({
    month: `M${m}`,
    p10: p10[i] ?? 0,
    p50: p50[i] ?? 0,
    p90: p90[i] ?? 0,
  }))

  return (
    <div className="space-y-4">
      {/* KPI strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {stats.map((s) => (
          <div
            key={s.label}
            className="bg-white/50 border border-gray-200 rounded-xl p-4"
          >
            <div className="text-xs text-gray-500 uppercase tracking-wider">{s.label}</div>
            <div className="text-2xl font-semibold">{s.value}</div>
            {s.delta && (
              <div className="text-xs text-green-600 mt-1">{s.delta}</div>
            )}
          </div>
        ))}
      </div>

      <div className="bg-white border border-gray-200 rounded-xl p-5 h-[320px]">
        <div className="flex items-center gap-2 mb-3">
          <CreditCard className="w-5 h-5 text-blue-600" />
          <h3 className="text-sm font-medium text-gray-800">Patrimonio netto - proiezioni</h3>
        </div>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data}>
            <defs>
              <linearGradient id="colorP10" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={COLORS.p10} stopOpacity={0.35} />
                <stop offset="95%" stopColor={COLORS.p10} stopOpacity={0} />
              </linearGradient>
              <linearGradient id="colorP50" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={COLORS.p50} stopOpacity={0.35} />
                <stop offset="95%" stopColor={COLORS.p50} stopOpacity={0} />
              </linearGradient>
              <linearGradient id="colorP90" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={COLORS.p90} stopOpacity={0.35} />
                <stop offset="95%" stopColor={COLORS.p90} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
            <XAxis dataKey="month" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
            <YAxis tickFormatter={(v) => `€${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
            <Tooltip
              contentStyle={{ backgroundColor: "#fff", border: "1px solid #e2e8f0" }}
              labelStyle={{ color: "#64748b", fontSize: 12 }}
              itemStyle={{ color: "#0f172a", fontWeight: 600, fontSize: 12 }}
              formatter={(v: number) => `€${v.toLocaleString("it-IT", { minimumFractionDigits: 0 })}`}
            />
            <Legend verticalAlign="top" align="right" height={36} />
            <Area type="monotone" dataKey="p90" stroke={COLORS.p90} fillOpacity={0} />
            <Area type="monotone" dataKey="p50" stroke={COLORS.p50} fillOpacity={0} />
            <Area type="monotone" dataKey="p10" stroke={COLORS.p10} fillOpacity={0} />
            <Area type="monotone" dataKey="p90" stroke={COLORS.p90} fill="url(#colorP90)" />
            <Area type="monotone" dataKey="p50" stroke={COLORS.p50} fill="url(#colorP50)" />
            <Area type="monotone" dataKey="p10" stroke={COLORS.p10} fill="url(#colorP10)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}