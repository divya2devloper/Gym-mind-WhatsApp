import { Link, Route, Routes } from 'react-router-dom'
import { useEffect, useMemo, useState } from 'react'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function Dashboard() {
  const [funnel, setFunnel] = useState({ TOFU: 0, MOFU: 0, BOFU: 0 })

  useEffect(() => {
    fetch(`${API}/branches/1/funnel`).then((r) => r.json()).then(setFunnel).catch(() => {})
  }, [])

  const totalLeads = useMemo(() => funnel.TOFU + funnel.MOFU + funnel.BOFU, [funnel])

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <h1 className="text-3xl font-bold">Gym-Brain Dashboard</h1>
      <div className="rounded-xl border p-5 bg-white shadow-sm">
        <h2 className="text-xl font-semibold mb-3">Leads</h2>
        {totalLeads === 0 ? (
          <div className="space-y-3">
            <p className="text-gray-600">Aapke pehle lead ko manage karein</p>
            <button className="bg-blue-600 text-white px-4 py-2 rounded-lg">Add First Lead</button>
          </div>
        ) : (
          <p>Total leads: {totalLeads}</p>
        )}
      </div>
      <div className="rounded-xl border p-5 bg-white shadow-sm">
        <h2 className="text-xl font-semibold mb-3">Staff</h2>
        <p className="text-gray-600">Aapke pehle lead ko manage karein</p>
        <button className="bg-blue-600 text-white px-4 py-2 rounded-lg mt-3">Add Staff</button>
      </div>
      <div className="rounded-xl border p-5 bg-white shadow-sm">
        <h2 className="text-xl font-semibold mb-3">Funnel View</h2>
        <div className="grid grid-cols-3 gap-3">
          {['TOFU', 'MOFU', 'BOFU'].map((stage) => (
            <div key={stage} className="rounded-lg border p-4 text-center bg-orange-50">
              <p className="font-semibold">{stage}</p>
              <p className="text-2xl">{funnel[stage]}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function SystemAdmin() {
  const [report, setReport] = useState(null)
  const [selectedBranch, setSelectedBranch] = useState('')

  const load = () => {
    fetch(`${API}/admin/inspect`, { headers: { 'X-Admin-Token': 'super-admin' } })
      .then((r) => r.json())
      .then(setReport)
      .catch(() => {})
  }

  useEffect(load, [])

  const branches = report?.owners?.flatMap((o) => o.branches || []) || []

  const overridePayment = () => {
    if (!selectedBranch) return
    fetch(`${API}/admin/override-payment/${selectedBranch}`, {
      method: 'POST',
      headers: { 'X-Admin-Token': 'super-admin' },
    }).then(load)
  }

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <h1 className="text-3xl font-bold">System Admin Overlook</h1>
      <div className="rounded-xl border p-5 bg-white shadow-sm">
        <p className="font-semibold">Global metrics</p>
        <p>Total Leads: {report?.global_metrics?.total_leads ?? 0}</p>
      </div>
      <div className="rounded-xl border p-5 bg-white shadow-sm space-y-3">
        <p className="font-semibold">Impersonation mode</p>
        <select
          value={selectedBranch}
          onChange={(e) => setSelectedBranch(e.target.value)}
          className="border rounded px-2 py-1"
        >
          <option value="">Select branch</option>
          {branches.map((b) => (
            <option key={b.id} value={b.id}>{b.name} (#{b.id})</option>
          ))}
        </select>
        {selectedBranch ? <p>Viewing gym branch #{selectedBranch}</p> : null}
      </div>
      <div className="rounded-xl border p-5 bg-white shadow-sm">
        <p className="font-semibold mb-3">Manual payment override</p>
        <button className="bg-red-600 text-white px-4 py-2 rounded" onClick={overridePayment}>Unlock Gym Manually</button>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="p-4 border-b bg-white flex gap-4">
        <Link className="text-blue-600" to="/">Dashboard</Link>
        <Link className="text-blue-600" to="/system-admin">System Admin</Link>
      </nav>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/system-admin" element={<SystemAdmin />} />
      </Routes>
    </div>
  )
}
