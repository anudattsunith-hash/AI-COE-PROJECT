import React from 'react'
import { NavLink } from 'react-router-dom'

const NavItem = ({to, children}) => (
  <NavLink to={to} className={({isActive}) => `flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-gray-800 ${isActive? 'bg-gray-800':''}`}>
    {children}
  </NavLink>
)

export default function LeftNav(){
  const user = typeof window !== 'undefined' ? localStorage.getItem('auth_user') : null
  const handleSignOut = ()=>{
    localStorage.removeItem('auth_token')
    localStorage.removeItem('auth_user')
    window.location.href = '/login'
  }
  return (
    <aside className="w-64 bg-[#0b1221] text-gray-200 min-h-screen p-6 flex flex-col justify-between">
      <div>
        <div className="flex items-center gap-3 mb-8">
          <div className="w-12 h-12 bg-gradient-to-br from-[#9b5cff] to-[#7a3bff] rounded-md flex items-center justify-center text-white font-bold">NA</div>
          <div>
            <div className="font-bold">Nexus AI</div>
            <div className="text-xs text-gray-400">Marketing Intelligence</div>
          </div>
        </div>
        <nav className="space-y-2">
          <NavItem to="/dashboard">🏠 Dashboard</NavItem>
          <NavItem to="/campaigns">🧪 Campaign Architect</NavItem>
          <NavItem to="/insights">📊 Insights Hub</NavItem>
        </nav>
      </div>
      <div>
        {user ? (
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-gray-700 flex items-center justify-center">{(user||'U').slice(0,2).toUpperCase()}</div>
            <div className="text-sm">
              <div className="font-medium">{user}</div>
              <button className="text-xs text-gray-400" onClick={handleSignOut}>Sign out</button>
            </div>
          </div>
        ) : (
          <NavItem to="/login">🔐 Sign in</NavItem>
        )}
      </div>
    </aside>
  )
}
