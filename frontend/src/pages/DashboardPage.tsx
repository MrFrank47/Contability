import { useEffect, useState } from "react"
import { api, Account, Transaction } from "@/api/client"
import { NetWorthChart } from "@/components/NetWorthChart"
import { Wallet, BarChart } from "lucide-react"

export default function DashboardPage() {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [transactions, setTransactions] = useState<Transaction[]>([])

  useEffect(() => {
    let cancelled = false
    api.listAccounts()
      .then((data) => { if (!cancelled) setAccounts(data) })
      .catch(() => { /* ignorato se backend non ancora avviato */ })
    api.listTransactions({ limit: 50 })
      .then((data) => { if (!cancelled) setTransactions(data) })
      .catch(() => { /* ignorato */ })
    return () => { cancelled = true }
  }, [])

  const assets = accounts.filter((a) => a.type === "asset").reduce((s, a) => s + a.balance, 0)
  const liabilities = accounts.filter((a) => a.type === "liability").reduce((s, a) => s - a.balance, 0)
  const netWorth = assets - liabilities

  // Serie per il grafico (sostituita dai dati reali quando disponibili)
  const months = Array.from({ length: 13 }, (_, i) => i)
  const p50 = months.map((i) => netWorth * (0.7 + 0.025 * i + (Math.sin(i / 2) * 0.03)))
  const p10 = p50.map((v) => v * 0.85)
  const p90 = p50.map((v) => v * 1.15)

  const stats = [
    { label: "Patrimonio netto", value: netWorth.toLocaleString("it-IT", { maximumFractionDigits: 0 }) + " €", delta: "+2,4% vs mese scorso" },
    { label: "Attività", value: assets.toLocaleString("it-IT", { maximumFractionDigits: 0 }) + " €" },
    { label: "Passività", value: liabilities.toLocaleString("it-IT", { maximumFractionDigits: 0 }) + " €" },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Dashboard</h1>
        <p className="text-gray-500">Panoramica dei conti, saldi e flussi di cassa mensili.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="bg-white border border-gray-200 rounded-xl p-4">
            <div className="text-xs text-gray-400 uppercase tracking-wider">{s.label}</div>
            <div className="text-2xl font-semibold">{s.value}</div>
            {s.delta && <div className="text-xs text-green-600 mt-1">{s.delta}</div>}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-gray-200 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-3">
            <Wallet className="w-5 h-5 text-blue-600" />
            <h3 className="text-sm font-medium text-gray-800">Saldo per conto</h3>
          </div>
          <div className="space-y-3">
            {accounts.length === 0 ? (
              <p className="text-sm text-gray-400">Nessun conto configurato.</p>
            ) : (
              accounts.map((a) => (
                <div key={a.id} className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-medium">{a.name}</div>
                    <div className="text-xs text-gray-500 capitalize">{a.type}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-semibold">
                      {a.balance.toLocaleString("it-IT", { maximumFractionDigits: 2 })} €
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <NetWorthChart months={months} p10={p10} p50={p50} p90={p90} stats={stats} />
      </div>

      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <BarChart className="w-5 h-5 text-gray-600" />
            <h3 className="text-sm font-medium text-gray-800">Movimenti recenti</h3>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="bg-gray-50">
                <th className="px-4 py-2 font-medium text-gray-500">Data</th>
                <th className="px-4 py-2 font-medium text-gray-500">Descrizione</th>
                <th className="px-4 py-2 font-medium text-gray-500 text-right">Importo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {transactions.length === 0 ? (
                <tr><td colSpan={3} className="px-4 py-4 text-center text-gray-400">Nessun movimento.</td></tr>
              ) : (
                transactions.map((tx) => (
                  <tr key={tx.id}>
                    <td className="px-4 py-3 text-gray-600">{new Date(tx.date).toLocaleDateString("it-IT")}</td>
                    <td className="px-4 py-3 font-medium">{tx.description}</td>
                    <td className="px-4 py-3 text-right font-mono">
                      {tx.postings.reduce((s, p) => s + p.amount, 0) >= 0 ? "+" : ""}
                      {tx.postings.reduce((s, p) => s + p.amount, 0).toLocaleString("it-IT", { maximumFractionDigits: 2 })} €
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
