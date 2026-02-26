import React from 'react'
import { NavLink, useNavigate } from 'react-router-dom'

export default function LeftNav() {
  const navigate = useNavigate()
  
  const handleSignOut = () => {
    localStorage.removeItem('auth_token')
    localStorage.removeItem('auth_user')
    window.location.reload()
  }

  return (
    <div className="w-64 bg-navy-light min-h-screen p-6 flex flex-col">
      <div className="mb-8">
        <div className="bg-white p-4 rounded-lg mb-2">
          <img src="/latentview-logo.png" alt="LatentView" className="w-full" style={{filter: 'brightness(1.2) contrast(1.1)'}} />
        </div>
        <p className="text-xs text-gray-500">Marketing Intelligence</p>
      </div>
      
      <nav className="flex-1 space-y-2">
        <NavLink 
          to="/dashboard" 
          className={({isActive}) => `flex items-center gap-3 px-4 py-3 rounded-lg ${isActive ? 'bg-purple-600 text-white' : 'text-gray-300 hover:bg-gray-800'}`}
        >
          <span>📊</span>
          <span>Dashboard</span>
        </NavLink>
        <NavLink 
          to="/campaigns" 
          className={({isActive}) => `flex items-center gap-3 px-4 py-3 rounded-lg ${isActive ? 'bg-purple-600 text-white' : 'text-gray-300 hover:bg-gray-800'}`}
        >
          <span>✏️</span>
          <span>Campaign Architect</span>
        </NavLink>
        <NavLink 
          to="/analytics" 
          className={({isActive}) => `flex items-center gap-3 px-4 py-3 rounded-lg ${isActive ? 'bg-purple-600 text-white' : 'text-gray-300 hover:bg-gray-800'}`}
        >
          <span>📊</span>
          <span>Analytics</span>
        </NavLink>
        <NavLink 
          to="/insights" 
          className={({isActive}) => `flex items-center gap-3 px-4 py-3 rounded-lg ${isActive ? 'bg-purple-600 text-white' : 'text-gray-300 hover:bg-gray-800'}`}
        >
          <span>📈</span>
          <span>Insights Hub</span>
        </NavLink>
      </nav>

      <div className="mt-auto pt-4 border-t border-gray-700">
        <button 
          onClick={handleSignOut}
          className="flex items-center gap-3 px-4 py-3 rounded-lg text-gray-300 hover:bg-gray-800 w-full"
        >
          <span>🔐</span>
          <span>Sign out</span>
        </button>
      </div>
    </div>
  )
}
