import { test, expect } from "@playwright/test"
import fs from "fs"
import path from "path"

test.describe("Flusso completo contabilità a partita doppia", () => {
  const BASE_URL = "http://localhost:5173"

  test("dashboard -> import CSV -> simulazione -> verifica grafici", async ({ page }) => {
    const errors: string[] = []
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text())
    })
    page.on("pageerror", (err) => errors.push(String(err)))

    // 1. Dashboard
    await page.goto(BASE_URL)
    await expect(page.locator("h1")).toContainText("Dashboard")
    await expect(page.getByText("Saldo per conto")).toBeVisible()

    // 2. Registro movimenti + import CSV con deduplicazione
    await page.click('a[href="/ledger"]')
    await expect(page.getByPlaceholder("Cerca transazioni...")).toBeVisible()

    const csvPath = path.join(__dirname, "sample_import.csv")
    fs.writeFileSync(
      csvPath,
      "data;importo;descrizione\n2024-02-01;-12,50;Caffe al bar\n2024-02-02;-45,00;Spesa supermercato\n"
    )
    await page.locator('input[type="file"]').setInputFiles(csvPath)
    await expect(page.getByText(/Importati/)).toBeVisible({ timeout: 15000 })

    // 3. Simulatore Monte Carlo
    await page.click('a[href="/simulator"]')
    await expect(page.getByText("Parametri simulazione Monte Carlo")).toBeVisible()

    await page.fill('input[name="initial_capital"]', "10000")
    await page.fill('input[name="monthly_contribution"]', "500")
    await page.fill('input[name="years"]', "10")
    await page.click('button:has-text("Esegui simulazione Monte Carlo")')

    // 4. Verifica risultato e grafici (Recharts renderizza SVG)
    await expect(page.getByText("Simulazione completata")).toBeVisible({ timeout: 30000 })
    await expect(page.locator("svg.recharts-surface").first()).toBeVisible()

    // 5. Nessun errore console grave
    const filtered = errors.filter(
      (e) => !e.includes("favicon") && !e.includes("404") && !e.includes("Download the React DevTools")
    )
    expect(filtered).toHaveLength(0)
  })
})
