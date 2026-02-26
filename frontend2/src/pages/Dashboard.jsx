import React, { useState, useEffect } from 'react'
import axios from 'axios'
import { useNavigate } from 'react-router-dom'

const API_BASE = 'http://127.0.0.1:5001'

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const navigate = useNavigate()

  useEffect(() => {
    loadDashboardStats()
  }, [])

  const loadDashboardStats = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/dashboard/stats`)
      setStats(response.data.data)
      setError(null)
    } catch (err) {
      console.error('Failed to load dashboard stats:', err)
      setError('Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(value)
  }

  const formatNumber = (value) => {
    return new Intl.NumberFormat('en-US').format(value)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-gray-400">Loading dashboard...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-red-400">{error}</div>
      </div>
    )
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">Dashboard</h1>
          <p className="text-gray-400 mt-1">Overview of your marketing campaigns</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => navigate('/campaigns')}
            className="px-6 py-3 bg-gradient-to-r from-purple-500 to-purple-700 text-white rounded-lg font-semibold hover:from-purple-600 hover:to-purple-800"
          >
            Campaign Architect
          </button>
          <button
            onClick={() => navigate('/insights')}
            className="px-6 py-3 bg-gray-700 text-white rounded-lg font-semibold hover:bg-gray-600"
          >
            Insights Hub
          </button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <div className="text-gray-400 text-sm mb-2">Total Campaigns</div>
          <div className="text-3xl font-bold text-white">{stats.total_campaigns}</div>
          <div className="text-green-400 text-sm mt-2">
            {stats.active_campaigns} active
          </div>
        </div>

        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <div className="text-gray-400 text-sm mb-2">Total Conversions</div>
          <div className="text-3xl font-bold text-white">{formatNumber(stats.total_conversions)}</div>
          <div className="text-gray-400 text-sm mt-2">
            Across all campaigns
          </div>
        </div>

        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <div className="text-gray-400 text-sm mb-2">Total Revenue</div>
          <div className="text-3xl font-bold text-white">{formatCurrency(stats.total_revenue)}</div>
          <div className="text-green-400 text-sm mt-2">
            {formatCurrency(stats.total_profit)} profit
          </div>
        </div>

        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <div className="text-gray-400 text-sm mb-2">Success Rate</div>
          <div className="text-3xl font-bold text-white">{stats.success_rate}%</div>
          <div className="text-gray-400 text-sm mt-2">
            Campaigns meeting targets
          </div>
        </div>
      </div>

      {/* Top Campaigns */}
      <div className="bg-gray-800 rounded-xl border border-gray-700 mb-8">
        <div className="p-6 border-b border-gray-700">
          <h2 className="text-xl font-bold text-white">Top 10 Campaigns by Revenue</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-900">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Campaign ID</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Focus</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Channel</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Conversions</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Profit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {stats.top_campaigns.map((campaign, idx) => (
                <tr key={idx} className="hover:bg-gray-750">
                  <td className="px-6 py-4 text-sm font-mono text-purple-400">{campaign.campaign_id}</td>
                  <td className="px-6 py-4 text-sm text-gray-300">{campaign.focus}</td>
                  <td className="px-6 py-4 text-sm text-gray-300">
                    <span className="px-2 py-1 bg-gray-700 rounded text-xs">{campaign.channel}</span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(campaign.conversions)}</td>
                  <td className="px-6 py-4 text-sm text-gray-300 text-right font-semibold">{formatCurrency(campaign.revenue)}</td>
                  <td className="px-6 py-4 text-sm text-green-400 text-right font-semibold">{formatCurrency(campaign.profit)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Revenue by Channel */}
      <div className="bg-gray-800 rounded-xl border border-gray-700">
        <div className="p-6 border-b border-gray-700">
          <h2 className="text-xl font-bold text-white">Revenue by Channel</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-900">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Channel</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Conversions</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {stats.revenue_by_channel.map((channel, idx) => (
                <tr key={idx} className="hover:bg-gray-750">
                  <td className="px-6 py-4 text-sm text-gray-300">{channel.channel}</td>
                  <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(channel.conversions)}</td>
                  <td className="px-6 py-4 text-sm font-semibold text-gray-300 text-right">{formatCurrency(channel.revenue)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
