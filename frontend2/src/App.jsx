import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import CampaignArchitect from './pages/CampaignArchitect'
import Analytics from './pages/Analytics'
import InsightsHub from './pages/InsightsHub'
import Login from './pages/Login'
import LeftNav from './components/LeftNav'

export default function App() {
  // Bypass authentication for now
  // const token = localStorage.getItem('auth_token')
  // if (!token) {
  //   return <Login />
  // }

  return (
    <div className="min-h-screen bg-navy text-gray-100">
      <div className="flex">
        <LeftNav />
        <main className="flex-1 p-8">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/campaigns" element={<CampaignArchitect />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/insights" element={<InsightsHub />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
