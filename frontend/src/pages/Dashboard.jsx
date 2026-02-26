import React, {useEffect, useState} from 'react'
import axios from 'axios'

function KpiCard({title, value}){
  return (
    <div className="bg-gray-900 rounded-lg p-6 w-64">
      <div className="text-sm text-gray-400">{title}</div>
      <div className="text-3xl font-bold mt-2">{value}</div>
    </div>
  )
}

export default function Dashboard(){
  const [campaigns, setCampaigns] = useState([])

  useEffect(()=>{
    axios.get('/api/campaigns').then(r=>{
      setCampaigns(r.data.campaigns||[])
    }).catch(()=>{})
  },[])

  return (
    <div>
      <header className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold">Dashboard</h1>
          <p className="text-gray-400">Overview of your marketing experiments</p>
        </div>
        <div className="flex gap-3">
          <button className="px-4 py-2 bg-gradient-to-r from-[#9b5cff] to-[#7a3bff] rounded-md text-white">+ New Campaign</button>
          <button className="px-4 py-2 border border-gray-700 rounded-md">View Insights</button>
        </div>
      </header>

      <div className="flex gap-6 mb-8">
        <KpiCard title="Active Campaigns" value={campaigns.filter(c=>c.status==='active').length} />
        <KpiCard title="Completed" value={campaigns.filter(c=>c.status==='completed').length} />
        <KpiCard title="Total Experiments" value={campaigns.length} />
      </div>

      <div className="bg-[#071024] p-6 rounded-lg">
        <h2 className="text-xl font-semibold mb-2">Recent Campaigns</h2>
        <div className="space-y-4">
          {campaigns.map(c=> (
            <div key={c.id} className="bg-[#061026] p-4 rounded-md flex justify-between items-center">
              <div>
                <div className="font-semibold">{c.name}</div>
                <div className="text-sm text-gray-400">{c.objective}</div>
              </div>
              <div>
                <span className={`px-3 py-1 rounded-full text-sm ${c.status==='completed'? 'bg-green-800 text-green-300': 'bg-gray-800 text-gray-300'}`}>{c.status}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
