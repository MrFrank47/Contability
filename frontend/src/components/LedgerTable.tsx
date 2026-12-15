import { Search, Filter, ChevronDown } from "lucide-react"

export interface TransactionRow {
  id: number
  date: string
  description: string
  reference: string | null
  amount: number
  balance: number
}

export interface LedgerTableProps {
  transactions: TransactionRow[]
  onFilterChange: (filter: string) => void
  filter: string
}

export function LedgerTable({ transactions, onFilterChange, filter }: LedgerTableProps) {
  const filtered = transactions.filter(
    (t) =>
      t.description.toLowerCase().includes(filter.toLowerCase()) ||
      (t.reference || "").toLowerCase().includes(filter.toLowerCase())
  )

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
      <div className="border-b border-gray-200 bg-gray-50 px-4 py-3 flex items-center gap-3">
        <Search className="w-4 h-4 text-gray-400" />
        <input
          className="flex-1 bg-transparent border-none outline-none text-sm text-gray-800 placeholder-gray-400"
          placeholder="Cerca transazioni..."
          value={filter}
          onChange={(e) => onFilterChange(e.target.value)}
        />
        <Filter className="w-4 h-4 text-gray-400 ml-2" />
        <ChevronDown className="w-4 h-4 text-gray-400 ml-2" />
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50">
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Data</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Descrizione</th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Riferimento</th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Importo</th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Saldo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {filtered.map((tx) => (
              <tr key={tx.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 text-gray-600">
                  {new Date(tx.date).toLocaleDateString("it-IT")}
                </td>
                <td className="px-4 py-3 font-medium text-gray-800">{tx.description}</td>
                <td className="px-4 py-3 text-gray-400">{tx.reference ?? "-"}</td>
                <td className="px-4 py-3 font-mono text-right">
                  {tx.amount >= 0 ? "+" : ""}
                  {tx.amount.toLocaleString("it-IT", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} €
                </td>
                <td className="px-4 py-3 font-mono text-right text-gray-600">
                  {tx.balance.toLocaleString("it-IT", { minimumFractionDigits: 2 })} €
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-gray-400">
                  Nessuna transazione trovata
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
