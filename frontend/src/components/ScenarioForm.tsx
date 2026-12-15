import { useState } from "react"
import { api, SimulationRequest } from "@/api/client"
import { Monitor, TrendingUp, Settings } from "lucide-react"

export interface ScenarioFormProps {
  onRun: (result: any) => void
  defaultParams: any
}

export function ScenarioForm({ onRun, defaultParams }: ScenarioFormProps) {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)

  const [form, setForm] = useState<SimulationRequest>({
    initial_capital: defaultParams?.initial_capital ?? 10000,
    monthly_contribution: defaultParams?.monthly_contribution ?? 500,
    years: defaultParams?.years ?? 20,
    seed: defaultParams?.seed ?? 42,
    n_paths: defaultParams?.n_paths ?? 5000,
    equity_pct: defaultParams?.equity_pct ?? 60,
    bond_pct: defaultParams?.bond_pct ?? 30,
    cash_pct: defaultParams?.cash_pct ?? 10,
    equity_return: defaultParams?.equity_return ?? 7,
    equity_vol: defaultParams?.equity_vol ?? 18,
    bond_return: defaultParams?.bond_return ?? 2.5,
    bond_vol: defaultParams?.bond_vol ?? 5,
    cash_return: defaultParams?.cash_return ?? 1,
    cash_vol: defaultParams?.cash_vol ?? 0.5,
    inflazione: defaultParams?.inflazione ?? 2,
    tax_on_gains: defaultParams?.tax_on_gains ?? 26,
    rebalance: defaultParams?.rebalance ?? "annual",
    prelievo_mensile: defaultParams?.prelievo_mensile ?? 0,
  })

  const allocSum = form.equity_pct + form.bond_pct + form.cash_pct

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault()
    if (Math.abs(allocSum - 100) > 0.5) {
      alert("L'asset allocation deve sommare a 100%")
      return
    }
    setLoading(true)
    setResult(null)
    try {
      const res = await api.runSimulation(form)
      setResult(res)
      onRun(res)
    } catch (err: any) {
      alert("Errore simulazione: " + err.message)
    } finally {
      setLoading(false)
    }
  }

  const field = (label: string, key: keyof SimulationRequest, type: "number" | "text" = "number", step?: string) => (
    <div className="space-y-1.5">
      <label className="text-xs font-medium text-gray-600">{label}</label>
      <input
        type={type}
        step={step}
        name={String(key)}
        className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
        value={form[key] != null ? form[key] : ""}
        onChange={(e) => {
          const v = e.target.value
          const next: any = { ...form }
          if (type === "number") next[key] = parseFloat(v) || 0
          else next[key] = v
          setForm(next)
        }}
      />
    </div>
  )

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-6 space-y-6">
      <div className="flex items-center gap-2">
        <Settings className="w-5 h-5 text-indigo-600" />
        <h2 className="text-lg font-semibold text-gray-800">Parametri simulazione Monte Carlo</h2>
      </div>

      <form onSubmit={handleRun} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {field("Capitale iniziale (€)", "initial_capital")}
        {field("Contributo mensile (€)", "monthly_contribution")}
        {field("Orizzonte (anni)", "years")}
        {field("Seed (riproducibilità)", "seed")}
        <div className="col-span-4 space-y-1.5">
          <label className="flex items-center justify-between text-xs font-medium text-gray-600">
            <span>Allocazione azionaria</span>
            <span className="text-indigo-600">{form.equity_pct}%</span>
          </label>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={form.equity_pct}
            className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
            onChange={(e) => setForm({ ...form, equity_pct: parseInt(e.target.value) })}
          />
        </div>
        <div className="col-span-4 space-y-1.5">
          <label className="flex items-center justify-between text-xs font-medium text-gray-600">
            <span>Allocazione obbligazionaria</span>
            <span className="text-indigo-600">{form.bond_pct}%</span>
          </label>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={form.bond_pct}
            className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
            onChange={(e) => setForm({ ...form, bond_pct: parseInt(e.target.value) })}
          />
        </div>
        <div className="col-span-4 space-y-1.5">
          <label className="flex items-center justify-between text-xs font-medium text-gray-600">
            <span>Liquidità</span>
            <span className="text-indigo-600">{form.cash_pct}%</span>
          </label>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={form.cash_pct}
            className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
            onChange={(e) => setForm({ ...form, cash_pct: parseInt(e.target.value) })}
          />
        </div>
        {field("Rendimento azionario annuo (%)", "equity_return", "number", "0.1")}
        {field("Volatilità azionaria (%)", "equity_vol", "number", "0.1")}
        {field("Inflazione annua (%)", "inflazione", "number", "0.1")}
        {field("Tassazione plusvalenze (%)", "tax_on_gains", "number", "0.1")}
        <div className="space-y-1.5 md:col-span-2">
          <label className="text-xs font-medium text-gray-600">Ribilanciamento</label>
          <select
            className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            value={form.rebalance}
            onChange={(e) => setForm({ ...form, rebalance: e.target.value as any })}
          >
            <option value="annual">Annuale</option>
            <option value="semiannual">Semestrale</option>
            <option value="quarterly">Trimestrale</option>
            <option value="none">Nessuno</option>
          </select>
        </div>
        <div className="space-y-1.5 md:col-span-2">
          <label className="text-xs font-medium text-gray-600">Prelievo mensile (€)</label>
          <input
            type="number"
            value={form.prelievo_mensile}
            onChange={(e) =>
              setForm({ ...form, prelievo_mensile: parseFloat(e.target.value) || 0 })
            }
            className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <div className="space-y-1.5 md:col-span-2">
          <label className="text-xs font-medium text-gray-600">Obiettivo finale (€, opzionale)</label>
          <input
            type="number"
            value={form.target ?? ""}
            onChange={(e) =>
              setForm({
                ...form,
                target: e.target.value ? parseFloat(e.target.value) : undefined,
              })
            }
            className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <div className="col-span-4">
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-indigo-600 text-white py-3 rounded-lg font-semibold disabled:opacity-60 flex items-center justify-center gap-2 transition"
          >
            {loading ? (
              <>
                <Monitor className="w-4 h-4 animate-spin" /> Esecuzione simulazione...
              </>
            ) : (
              <>
                <TrendingUp className="w-4 h-4" /> Esegui simulazione Monte Carlo
              </>
            )}
          </button>
          {allocSum !== 100 && (
            <p className="text-xs text-red-600 mt-2">
              Attenzione: l'allocazione somma a {allocSum.toFixed(0)}% (deve essere 100%)
            </p>
          )}
        </div>
      </form>

      {result && (
        <div className="border border-green-100 bg-green-50 rounded-lg p-4">
          <div className="flex items-center gap-2 text-green-800 text-sm font-medium mb-2">
            <TrendingUp className="w-4 h-4" />
            Simulazione completata - {result.years} anni, {result.months} mesi
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
            <div>
              <div className="text-xs text-green-600 uppercase">Patrimonio mediano finale</div>
              <div className="font-semibold">
                {result.p50[result.p50.length - 1].toLocaleString("it-IT", {
                  maximumFractionDigits: 0,
                })} €
              </div>
            </div>
            <div>
              <div className="text-xs text-green-600 uppercase">Pessimo caso (P10)</div>
              <div className="font-semibold">
                {result.p10[result.p10.length - 1].toLocaleString("it-IT", {
                  maximumFractionDigits: 0,
                })} €
              </div>
            </div>
            <div>
              <div className="text-xs text-green-600 uppercase">Miglior caso (P90)</div>
              <div className="font-semibold">
                {result.p90[result.p90.length - 1].toLocaleString("it-IT", {
                  maximumFractionDigits: 0,
                })} €
              </div>
            </div>
            <div>
              <div className="text-xs text-green-600 uppercase">Probabilità successo</div>
              <div className="font-semibold">
                {result.success_probability != null
                  ? (result.success_probability * 100).toFixed(1) + "%"
                  : "-"}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
