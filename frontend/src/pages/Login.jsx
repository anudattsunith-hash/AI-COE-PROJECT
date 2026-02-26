import React, {useState} from 'react'
import axios from 'axios'
import {useNavigate} from 'react-router-dom'

export default function Login(){
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const nav = useNavigate()

  const submit = async (e)=>{
    e.preventDefault()
    setLoading(true)
    try{
      const r = await axios.post('/api/login', {username, password})
      const token = r.data.token
      if(token){
        localStorage.setItem('auth_token', token)
        localStorage.setItem('auth_user', username)
        nav('/dashboard')
      }else{
        alert('Login did not return token')
      }
    }catch(err){
      alert('Login failed: '+ (err.response?.data?.error || err.message))
    }finally{setLoading(false)}
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-navy">
      <div className="w-[520px] bg-[#061026] p-8 rounded-xl shadow-lg">
        <div className="text-center mb-6">
          <img src="/logo.png" alt="logo" className="mx-auto w-20 h-20" />
          <h1 className="text-2xl font-bold text-white mt-4">Nexus AI</h1>
          <p className="text-gray-400">Enterprise Marketing Intelligence Platform</p>
        </div>
        <form onSubmit={submit}>
          <label className="block text-sm text-gray-300">Email</label>
          <input className="w-full p-3 rounded-md bg-[#071124] mb-4" value={username} onChange={e=>setUsername(e.target.value)} placeholder="you@company.com" />
          <label className="block text-sm text-gray-300">Password</label>
          <input type="password" className="w-full p-3 rounded-md bg-[#071124] mb-6" value={password} onChange={e=>setPassword(e.target.value)} />
          <div className="flex justify-end">
            <button type="submit" className="px-6 py-3 bg-gradient-to-r from-[#9b5cff] to-[#7a3bff] rounded-md text-white" disabled={loading}>{loading? 'Signing in...':'Sign In'}</button>
          </div>
        </form>
      </div>
    </div>
  )
}
