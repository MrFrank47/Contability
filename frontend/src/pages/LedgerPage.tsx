import { useEffect, useState } from "react"
import { api } from "@/api/client"
import { LedgerTable } from "@/components/LedgerTable"
import { Upload, FileText } from "lucide-react"

export default function LedgerPage() {
  const [transactions, setTransactions] = useState<any[]>([])
  const [filter, setFilter] = useState("")
  const [importResult, setImportResult] = useState<{ imported: number; duplicates: number; total_parsed: number } | null>(null)

  useEffect(() => {
    api.listTransactions({ limit: 200 }).then((data) => setTransactions(data.map(mapTx))).catch(() => {})
  }, [])

  const mapTx = (t: any) => ({
    id: t.id,
    date: t.date,
    description: t.description,
    reference: t.reference,
    amount: t.postings.reduce((s: number, p: any) => s + p.amount, 0),
    balance: 0,
  })

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const formData = new FormData()
    formData.append("file", file)
    try {
      const res = await fetch("/api/transactions/import/csv", {
        method: "POST",
        body: formData,
      })
      if (!res.ok) throw new Error("Import fallito")
      const data = await res.json()
      setImportResult(data)
      api.listTransactions({ limit: 200 }).then((d) => setTransactions(d.map(mapTx))).catch(() => {})
    } catch (err: any) {
      alert("Errore importazione CSV: " + err.message)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800">Registro movimenti</h1>
        <p className="text-gray-500">Elenco transazioni, filtri e importazione estratti conto CSV.</p>
      </div>

      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <div className="flex items-center gap-3 mb-4">
          <label className="flex items-center gap-2 text-sm font-medium text-gray-700 cursor-pointer border border-gray-200 rounded-lg px-3 py-2 hover:bg-gray-50 transition">
            <Upload className="w-4 h-4" />
            Seleziona CSV
            <input type="file" accept=".csv" className="hidden" onChange={handleFile} />
          </label>
          <FileText className="w-4 h-4 text-gray-400" />
          <span className="text-xs text-gray-500 ml-2">Deduplicazione automatica</span>
        </div>
        {importResult && (
          <div className="mb-4 p-3 rounded-lg border border-green-100 bg-green-50 text-sm text-green-800">
            Importati <b>{importResult.imported}</b> movimenti, {importResult.duplicates} duplicati scartati su {importResult.total_parsed} righe lette.
          </div>
        )}
      </div>

      <LedgerTable
        transactions={transactions.map((t: any) => ({
          id: t.id,
          date: t.date,
          description: t.description,
          reference: t.reference,
          amount: t.amount,
          balance: t.balance,
        }))}
        filter={filter}
        onFilterChange={setFilter}
      />
    </div>
  )
}
