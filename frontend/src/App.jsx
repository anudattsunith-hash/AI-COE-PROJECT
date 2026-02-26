import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import CampaignArchitect from './pages/CampaignArchitect'
import InsightsHub from './pages/InsightsHub'
import LeftNav from './components/LeftNav'
import Login from './pages/Login'

export default function App(){
  return (
    <div className="min-h-screen bg-navy text-gray-100">
      <div className="flex">
        <LeftNav />
        <main className="flex-1 p-8">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/login" element={<Login/>} />
            <Route path="/dashboard" element={<Dashboard/>} />
            <Route path="/campaigns" element={<CampaignArchitect/>} />
            <Route path="/insights" element={<InsightsHub/>} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
