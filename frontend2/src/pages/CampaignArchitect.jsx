import React, { useState, useEffect } from 'react'
import axios from 'axios'

const API_BASE = 'http://127.0.0.1:5001'

export default function CampaignArchitect() {
  const [campaigns, setCampaigns] = useState([])
  const [selectedCampaign, setSelectedCampaign] = useState(null)
  const [campaignDetails, setCampaignDetails] = useState(null)
  const [loading, setLoading] = useState(true)
  const [detailsLoading, setDetailsLoading] = useState(false)
  const [error, setError] = useState(null)
  const [analysisTone, setAnalysisTone] = useState('executive')
  const [generatingReport, setGeneratingReport] = useState(false)
  const [reportText, setReportText] = useState(null)
  const [showReportModal, setShowReportModal] = useState(false)

  useEffect(() => {
    loadCampaigns()
  }, [])

  const loadCampaigns = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/campaigns_master`)
      setCampaigns(response.data.campaigns || [])
      setError(null)
    } catch (err) {
      console.error('Failed to load campaigns:', err)
      setError('Failed to load campaigns')
    } finally {
      setLoading(false)
    }
  }

  const loadCampaignDetails = async (campaignId) => {
    setDetailsLoading(true)
    try {
      const response = await axios.get(`${API_BASE}/api/campaigns_master/${campaignId}`)
      setCampaignDetails(response.data.campaign)
      setError(null)
    } catch (err) {
      console.error('Failed to load campaign details:', err)
      setError('Failed to load campaign details')
    } finally {
      setDetailsLoading(false)
    }
  }

  const handleCampaignSelect = (e) => {
    const campaignId = e.target.value
    setSelectedCampaign(campaignId)
    if (campaignId) {
      loadCampaignDetails(campaignId)
    } else {
      setCampaignDetails(null)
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

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'short', 
      day: 'numeric' 
    })
  }

  const generateReport = async () => {
    setGeneratingReport(true)
    setError(null)
    setShowReportModal(false) // Ensure modal is hidden during generation
    setReportText(null) // Clear previous report
    try {
      const response = await axios.post(
        `${API_BASE}/api/campaigns_master/${selectedCampaign}/generate_report`,
        { tone: analysisTone },
        { timeout: 60000 } // 60 second timeout
      )
      console.log('Report response:', response.data) // Debug log
      if (response.data && response.data.report) {
        setReportText(response.data.report)
      } else {
        setError('No report generated. Please try again.')
      }
    } catch (err) {
      console.error('Failed to generate report:', err)
      setError(`Failed to generate report: ${err.response?.data?.error || err.message}`)
    } finally {
      setGeneratingReport(false)
    }
  }

  const copyToClipboard = () => {
    navigator.clipboard.writeText(reportText)
    alert('Report copied to clipboard!')
  }

  const downloadReport = () => {
    const blob = new Blob([reportText], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `Campaign_${selectedCampaign}_${analysisTone}_Report.txt`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-gray-400">Loading campaigns...</div>
      </div>
    )
  }

  return (
    <div>
      <h1 className="text-3xl font-bold text-white mb-2">Campaign Architect</h1>
      <p className="text-gray-400 mb-8">View and analyze campaign details</p>

      {/* Campaign Selector */}
      <div className="bg-gray-800 rounded-xl border border-gray-700 p-6 mb-6">
        <label className="block text-sm text-gray-300 mb-3">Select Campaign</label>
        <select
          value={selectedCampaign || ''}
          onChange={handleCampaignSelect}
          className="w-full px-4 py-3 rounded-lg bg-gray-900 border border-gray-700 text-white focus:outline-none focus:border-purple-500"
        >
          <option value="">Choose a campaign...</option>
          {campaigns.map((campaign) => (
            <option key={campaign.campaign_id} value={campaign.campaign_id}>
              {campaign.campaign_id} - {campaign.campaign_focus_attribute}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="bg-red-900/20 border border-red-500 rounded-lg p-4 mb-6">
          <p className="text-red-400">{error}</p>
        </div>
      )}

      {detailsLoading && (
        <div className="flex items-center justify-center h-64">
          <div className="text-gray-400">Loading campaign details...</div>
        </div>
      )}

      {campaignDetails && !detailsLoading && (
        <>
          {/* Campaign Details */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-6 mb-6">
            <h2 className="text-xl font-bold text-white mb-4">Campaign Details</h2>
            <div className="grid grid-cols-2 gap-6">
              <div>
                <label className="block text-sm text-gray-400 mb-1">Campaign ID</label>
                <input
                  type="text"
                  value={campaignDetails.campaign_id}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Experiment ID</label>
                <input
                  type="text"
                  value={campaignDetails.experiment_id}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Start Date</label>
                <input
                  type="text"
                  value={formatDate(campaignDetails.start_date)}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">End Date</label>
                <input
                  type="text"
                  value={formatDate(campaignDetails.end_date)}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Success Metric</label>
                <input
                  type="text"
                  value={campaignDetails.success_metric_target}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Target Value</label>
                <input
                  type="text"
                  value={formatNumber(campaignDetails.success_metric_value)}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Focus Attribute</label>
                <input
                  type="text"
                  value={campaignDetails.campaign_focus_attribute}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-white"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Channel</label>
                <input
                  type="text"
                  value={campaignDetails.channel_type}
                  readOnly
                  className="w-full px-4 py-2 rounded-lg bg-gray-900 border border-gray-700 text-purple-400 font-semibold"
                />
              </div>
            </div>
          </div>

          {/* Performance Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Total Conversions</div>
              <div className="text-3xl font-bold text-white">{formatNumber(campaignDetails.stats.conversion_count)}</div>
              <div className="text-gray-400 text-sm mt-2">
                {formatNumber(campaignDetails.stats.unique_customers)} customers
              </div>
            </div>

            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Total Revenue</div>
              <div className="text-3xl font-bold text-white">{formatCurrency(campaignDetails.stats.total_revenue)}</div>
              <div className="text-gray-400 text-sm mt-2">
                Avg: {formatCurrency(campaignDetails.stats.avg_revenue)}
              </div>
            </div>

            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Total Cost</div>
              <div className="text-3xl font-bold text-white">{formatCurrency(campaignDetails.stats.total_cost)}</div>
              <div className="text-gray-400 text-sm mt-2">
                Campaign expenses
              </div>
            </div>

            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Total Profit</div>
              <div className="text-3xl font-bold text-green-400">{formatCurrency(campaignDetails.stats.profit)}</div>
              <div className="text-gray-400 text-sm mt-2">
                Revenue - Cost
              </div>
            </div>
          </div>

          {/* Top Conversions by Revenue Table */}
          <div className="bg-gray-800 rounded-xl border border-gray-700">
            <div className="p-6 border-b border-gray-700">
              <h2 className="text-xl font-bold text-white">Top 10 Conversions by Revenue</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Order ID</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Date</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Customer ID</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Channel</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Cost</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {campaignDetails.recent_conversions.map((conversion, idx) => (
                    <tr key={idx} className="hover:bg-gray-750">
                      <td className="px-6 py-4 text-sm font-mono text-purple-400">{conversion.order_id}</td>
                      <td className="px-6 py-4 text-sm text-gray-300">{conversion.date}</td>
                      <td className="px-6 py-4 text-sm font-mono text-gray-400">{conversion.customer_id}</td>
                      <td className="px-6 py-4 text-sm text-gray-300">
                        <span className="px-2 py-1 bg-gray-700 rounded text-xs">{conversion.purchase_channel}</span>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right font-semibold">{formatCurrency(conversion.revenue)}</td>
                      <td className="px-6 py-4 text-sm text-gray-400 text-right">{formatCurrency(conversion.cost)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Analysis Tone Selector */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-6 mt-6">
            <h2 className="text-xl font-bold text-white mb-2">Analysis Tone</h2>
            <p className="text-gray-400 text-sm mb-4">How should the insights be presented?</p>
            
            <div className="grid grid-cols-2 gap-4 mb-6">
              <div 
                onClick={() => setAnalysisTone('executive')}
                className={`p-4 rounded-lg border-2 cursor-pointer transition-all ${
                  analysisTone === 'executive' 
                    ? 'border-purple-500 bg-purple-900/20' 
                    : 'border-gray-700 hover:border-gray-600'
                }`}
              >
                <div className="flex items-center mb-2">
                  <input
                    type="radio"
                    checked={analysisTone === 'executive'}
                    onChange={() => setAnalysisTone('executive')}
                    className="mr-3"
                  />
                  <h3 className="text-lg font-semibold text-white">Executive Summary</h3>
                </div>
                <p className="text-gray-400 text-sm ml-7">High-level strategic insights for leadership</p>
              </div>

              <div 
                onClick={() => setAnalysisTone('deep-dive')}
                className={`p-4 rounded-lg border-2 cursor-pointer transition-all ${
                  analysisTone === 'deep-dive' 
                    ? 'border-purple-500 bg-purple-900/20' 
                    : 'border-gray-700 hover:border-gray-600'
                }`}
              >
                <div className="flex items-center mb-2">
                  <input
                    type="radio"
                    checked={analysisTone === 'deep-dive'}
                    onChange={() => setAnalysisTone('deep-dive')}
                    className="mr-3"
                  />
                  <h3 className="text-lg font-semibold text-white">Analyst Deep-Dive</h3>
                </div>
                <p className="text-gray-400 text-sm ml-7">Detailed technical analysis with methodology</p>
              </div>
            </div>

            <button
              onClick={generateReport}
              disabled={generatingReport}
              className="w-full py-3 bg-gradient-to-r from-purple-500 to-purple-700 text-white rounded-lg font-semibold hover:from-purple-600 hover:to-purple-800 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              {generatingReport ? (
                <>
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Generating Report...
                </>
              ) : (
                'Generate Report'
              )}
            </button>
          </div>

          {/* Generated Report Display */}
          {reportText && (
            <div className="bg-gray-800 rounded-xl border border-gray-700 mt-6">
              <div className="p-6 border-b border-gray-700">
                <h2 className="text-2xl font-bold text-white">
                  {analysisTone === 'executive' ? 'Executive Summary' : 'Analyst Deep-Dive'}
                </h2>
                <p className="text-gray-400 text-sm mt-1">Campaign: {selectedCampaign}</p>
              </div>
              
              <div className="p-6">
                <pre className="whitespace-pre-wrap text-gray-300 font-sans leading-relaxed">
                  {reportText}
                </pre>
              </div>
              
              <div className="p-6 border-t border-gray-700 flex gap-3">
                <button
                  onClick={copyToClipboard}
                  className="flex-1 py-3 bg-gray-700 text-white rounded-lg font-semibold hover:bg-gray-600"
                >
                  Copy to Clipboard
                </button>
                <button
                  onClick={downloadReport}
                  className="flex-1 py-3 bg-purple-600 text-white rounded-lg font-semibold hover:bg-purple-700"
                >
                  Download as .txt
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {!selectedCampaign && !loading && (
        <div className="flex items-center justify-center h-64">
          <div className="text-center">
            <div className="text-gray-400 text-lg mb-2">Select a campaign to view details</div>
            <p className="text-gray-500 text-sm">Choose from {campaigns.length} available campaigns</p>
          </div>
        </div>
      )}
    </div>
  )
}
