import { createBrowserRouter, RouterProvider, Link, Outlet, useLocation } from "react-router-dom"
import DashboardPage from "./pages/DashboardPage"
import LedgerPage from "./pages/LedgerPage"
import LoansPage from "./pages/LoansPage"
import SimulatorPage from "./pages/SimulatorPage"
import { LayoutDashboard, BookOpen, Landmark, TrendingUp } from "lucide-react"

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/ledger", label: "Registro", icon: BookOpen },
  { to: "/loans", label: "Mutui", icon: Landmark },
  { to: "/simulator", label: "Simulatore", icon: TrendingUp },
]

function Layout() {
  const location = useLocation()
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <Link to="/" className="font-bold text-gray-800 tracking-tight">
            Contabilità<span className="text-indigo-600">·</span>Doppia
          </Link>
          <nav className="flex items-center gap-1">
            {NAV.map(({ to, label, icon: Icon }) => {
              const active = location.pathname === to
              return (
                <Link
                  key={to}
                  to={to}
                  data-testid={`nav-${label.toLowerCase()}`}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition ${
                    active ? "bg-indigo-50 text-indigo-700 font-medium" : "text-gray-600 hover:bg-gray-100"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {label}
                </Link>
              )
            })}
          </nav>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: "/", element: <DashboardPage /> },
      { path: "/ledger", element: <LedgerPage /> },
      { path: "/loans", element: <LoansPage /> },
      { path: "/simulator", element: <SimulatorPage /> },
    ],
  },
])

function App() {
  return <RouterProvider router={router} />
}

export default App
