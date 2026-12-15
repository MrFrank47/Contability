import { useEffect, useState } from "react"
import { api } from "@/api/client"
import { ScenarioForm } from "@/components/ScenarioForm"
import { FanChart } from "@/components/FanChart"
import { NetWorthChart } from "@/components/NetWorthChart"
import { Monitor } from "lucide-react"

export default function SimulatorPage() {
  const [defaultParams, setDefaultParams] = useState<any>(null)
  const [result, setResult] = useState<any>(null)
  const [results, setResults] = useState<any[]>([])
  const [realValues, setRealValues] = useState(false)

  useEffect(() => {
    api.defaultParams().then(setDefaultParams).catch(() => {
      setDefaultParams({
        initial_capital: 10000, monthly_contribution: 500, years: 20, seed: 42, n_paths: 5000,
        equity_pct: 60, bond_pct: 30, cash_pct: 10, equity_return: 7, equity_vol: 18,
        bond_return: 2.5, bond_vol: 5, cash_return: 1, cash_vol: 0.5,
        inflazione: 2, tax_on_gains: 26, rebalance: "annual", prelievo_mensile: 0,
      })
    })
  }, [])

  const handleRun = (res: any) => {
    setResult(res)
    setResults((prev) => [...prev, res])
  }

  const latest = result || results[results.length - 1]
  const months = latest
    ? Array.from({ length: latest.months + 1 }, (_, i) => i)
    : []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Simulatore Monte Carlo</h1>
        <p className="text-gray-500">
          Proiezione stocastica del patrimonio netto con fasce di confidenza e confronto scenari.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <ScenarioForm onRun={handleRun} defaultParams={defaultParams} />
        </div>
        <div className="space-y-4">
          <div className="bg-white border border-gray-200 rounded-xl p-4">
            <h3 className="text-sm font-medium text-gray-800 mb-3">Scenari salvati</h3>
            <div className="space-y-2">
              {results.length === 0 ? (
                <p className="text-xs text-gray-400">Nessuno scenario ancora eseguito.</p>
              ) : (
                results.map((r, i) => (
                  <div key={i} className="flex items-center justify-between p-2 rounded border border-gray-100 bg-gray-50 text-sm">
                    <span>Scenario {i + 1} - {r.years} anni</span>
                    <button
                      onClick={() => setResult(r)}
                      className="text-xs text-indigo-600 hover:underline"
                    >
                      Sovrapponi
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
          <div className="flex items-center gap-2 text-sm text-gray-500">
            <input type="checkbox" checked={realValues} onChange={(e) => setRealValues(e.target.checked)} />
            <label>Mostra valori reali (al netto inflazione)</label>
          </div>
        </div>
      </div>

      {latest && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <FanChart
            months={months}
            p10={latest.p10}
            p25={latest.p25}
            p50={latest.p50}
            p75={latest.p75}
            p90={latest.p90}
            target={latest.target}
            realValues={realValues}
          />
          <NetWorthChart
            months={months}
            p10={latest.p10}
            p50={latest.p50}
            p90={latest.p90}
            stats={[
              {
                label: "Mediana finale (P50)",
                value: latest.p50[latest.p50.length - 1].toLocaleString("it-IT", { maximumFractionDigits: 0 }) + " €",
              },
              {
                label: "Pessimo caso (P10)",
                value: latest.p10[latest.p10.length - 1].toLocaleString("it-IT", { maximumFractionDigits: 0 }) + " €",
              },
              {
                label: "Miglior caso (P90)",
                value: latest.p90[latest.p90.length - 1].toLocaleString("it-IT", { maximumFractionDigits: 0 }) + " €",
              },
            ]}
          />
        </div>
      )}

      {!latest && (
        <div className="bg-gray-50 rounded-xl p-12 text-center border border-gray-200">
          <Monitor className="w-10 h-10 text-gray-400 mx-auto mb-3" />
          <h3 className="text-sm font-medium text-gray-800 mb-1">Nessuna simulazione eseguita</h3>
          <p className="text-xs text-gray-500">Configura i parametri a sinistra e avvia la simulazione.</p>
        </div>
      )}
    </div>
  )
}
