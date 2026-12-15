import { useState } from "react"
import { api } from "@/api/client"
import { CreditCard } from "lucide-react"

export default function LoansPage() {
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault()
    const form = e.target as HTMLFormElement
    const principal = parseFloat((form.elements.namedItem("principal") as HTMLInputElement).value)
    const annual_rate = parseFloat((form.elements.namedItem("annual_rate") as HTMLInputElement).value)
    const months = parseInt((form.elements.namedItem("months") as HTMLInputElement).value)
    const start_date = (form.elements.namedItem("start_date") as HTMLInputElement).value
    const method = (form.elements.namedItem("method") as HTMLSelectElement).value

    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const res = await api.amortization({
        principal,
        annual_rate,
        months,
        start_date,
        method: method as "french" | "german",
        extra_payments: {},
        recalc_on_extra: "none",
      })
      setResult(res)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Piani di ammortamento</h1>
        <p className="text-gray-500">Calcola la rata, separa quota capitale/interessi e valuta estinzioni anticipate.</p>
      </div>

      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <form onSubmit={handleRun} className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Capitale (€)</label>
            <input name="principal" defaultValue="140000" type="number" className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2" />
          </div>
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Tasso annuo (%)</label>
            <input name="annual_rate" defaultValue="3.5" type="number" step="0.1" className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2" />
          </div>
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Durata (mesi)</label>
            <input name="months" defaultValue="240" type="number" className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2" />
          </div>
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Data inizio</label>
            <input name="start_date" type="date" defaultValue="2024-01-01" className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2" />
          </div>
          <div className="col-span-4 md:col-span-1">
            <label className="text-xs font-medium text-gray-600 block mb-1">Metodo</label>
            <select name="method" className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2">
              <option value="french">Francese (rata costante)</option>
              <option value="german">Tedesca (quota capitale costante)</option>
            </select>
          </div>
          <div className="col-span-4">
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-indigo-600 text-white py-3 rounded-lg font-semibold disabled:opacity-60"
            >
              {loading ? <span>Calcolo...</span> : <span>Calcola piano</span>}
            </button>
          </div>
        </form>
      </div>

      {error && (
        <div className="rounded-lg border border-red-100 bg-red-50 p-4 text-sm text-red-700">{error}</div>
      )}

      {result && (
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-medium text-gray-800 flex items-center gap-2">
              <CreditCard className="w-4 h-4" /> Piano di ammortamento
            </h3>
            <div className="text-right space-y-1">
              <div className="text-xs text-gray-500">Totale pagato</div>
              <div className="font-semibold">{result.total_paid.toLocaleString("it-IT", { maximumFractionDigits: 2 })} €</div>
              <div className="text-xs text-gray-500">Di cui interessi</div>
              <div className="font-semibold text-red-600">{result.total_interest.toLocaleString("it-IT", { maximumFractionDigits: 2 })} €</div>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50">
                  <th className="px-4 py-2 font-medium text-gray-500">Rata</th>
                  <th className="px-4 py-2 font-medium text-gray-500">Data</th>
                  <th className="px-4 py-2 font-medium text-gray-500 text-right">Rata</th>
                  <th className="px-4 py-2 font-medium text-gray-500 text-right">Capitale</th>
                  <th className="px-4 py-2 font-medium text-gray-500 text-right">Interessi</th>
                  <th className="px-4 py-2 font-medium text-gray-500 text-right">Residuo</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {result.entries.map((e: any) => (
                  <tr key={e.payment_number} className="text-right">
                    <td className="px-4 py-2 font-medium">{e.payment_number}</td>
                    <td className="px-4 py-2 text-left text-gray-600">{new Date(e.payment_date).toLocaleDateString("it-IT")}</td>
                    <td className="px-4 py-2 font-mono">{e.payment.toFixed(2)}</td>
                    <td className="px-4 py-2 font-mono">{e.principal.toFixed(2)}</td>
                    <td className="px-4 py-2 font-mono text-red-500">{e.interest.toFixed(2)}</td>
                    <td className="px-4 py-2 font-mono font-semibold">{e.remaining_balance.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.entries.length > 12 && (
            <p className="text-xs text-gray-400 mt-3">Mostrate le prime 12 rate. Usa l'API per l'intero piano.</p>
          )}
        </div>
      )}
    </div>
  )
}
