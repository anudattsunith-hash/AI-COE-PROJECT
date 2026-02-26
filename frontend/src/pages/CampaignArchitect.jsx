import React, {useEffect, useState} from 'react'
import axios from 'axios'

export default function CampaignArchitect(){
  const [campaigns, setCampaigns] = useState([])
  const [form, setForm] = useState({name:'', objective:'', start_date:'', end_date:'', kpis:[]})

  useEffect(()=>{
    axios.get('/api/campaigns').then(r=> setCampaigns(r.data.campaigns||[])).catch(()=>{})
  },[])

  const save = async ()=>{
    const token = localStorage.getItem('auth_token')
    const headers = token? {Authorization: `Bearer ${token}`} : {}
    try{
      await axios.post('/api/campaigns', form, {headers})
      const r = await axios.get('/api/campaigns')
      setCampaigns(r.data.campaigns||[])
      alert('Saved')
    }catch(e){
      alert('Save failed: '+ (e.response?.data?.error || e.message))
    }
  }

  return (
    <div>
      <h1 className="text-3xl font-bold mb-4">Campaign Architect</h1>
      <div className="grid grid-cols-2 gap-6">
        <div className="bg-gray-900 p-6 rounded-lg">
          <div className="mb-3">Campaign Name</div>
          <input className="w-full p-3 rounded-md bg-[#061026]" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} />
          <div className="mb-3 mt-4">Objective</div>
          <input className="w-full p-3 rounded-md bg-[#061026]" value={form.objective} onChange={e=>setForm({...form,objective:e.target.value})} />
          <div className="flex gap-2 mt-4">
            <div className="flex-1">
              <div className="mb-2">Start Date</div>
              <input type="date" className="w-full p-3 rounded-md bg-[#061026]" value={form.start_date} onChange={e=>setForm({...form,start_date:e.target.value})} />
            </div>
            <div className="flex-1">
              <div className="mb-2">End Date</div>
              <input type="date" className="w-full p-3 rounded-md bg-[#061026]" value={form.end_date} onChange={e=>setForm({...form,end_date:e.target.value})} />
            </div>
          </div>
          <div className="mt-4">
            <div className="mb-2">Hypothesis</div>
            <textarea className="w-full p-3 rounded-md bg-[#061026]" value={form.hypothesis||''} onChange={e=>setForm({...form,hypothesis:e.target.value})} />
          </div>
          <div className="mt-4">
            <button className="px-4 py-2 bg-purple-500 rounded-md" onClick={save}>Save Campaign</button>
          </div>
        </div>

        <div>
          <h3 className="text-lg font-semibold mb-3">Existing campaigns</h3>
          <div className="space-y-3">
            {campaigns.map(c=> (
              <div key={c.id} className="bg-[#071024] p-3 rounded-md">
                <div className="font-semibold">{c.name}</div>
                <div className="text-sm text-gray-400">{c.objective}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
