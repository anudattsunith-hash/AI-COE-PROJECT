import React, { useState } from 'react'
import axios from 'axios'

export default function InsightsHub() {
  const [prompt, setPrompt] = useState('')
  const [response, setResponse] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleGenerate = async () => {
    if (!prompt.trim()) return
    
    setLoading(true)
    setError('')
    setResponse('')
    
    try {
      const result = await axios.post('/api/llm', { prompt }, { timeout: 120000 })
      setResponse(result.data.response?.text || JSON.stringify(result.data.response))
    } catch (err) {
      setError(err.response?.data?.detail?.error || err.message || 'Failed to generate insights')
    } finally {
      setLoading(false)
    }
  }

  const copyToClipboard = () => {
    navigator.clipboard.writeText(response)
  }

  return (
    <div>
      <h1 className="text-3xl font-bold text-white mb-2">Insights Hub</h1>
      <p className="text-gray-400 mb-8">Generate AI-powered briefs, readouts, and recommendations</p>

      <div className="grid grid-cols-2 gap-6">
        {/* Input Panel */}
        <div className="bg-navy-light p-6 rounded-xl border border-gray-800">
          <h2 className="text-xl font-bold text-white mb-4">Generate Insights</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm text-gray-300 mb-2">Prompt</label>
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                className="w-full px-4 py-3 rounded-lg bg-navy border border-gray-700 text-white focus:outline-none focus:border-purple-500"
                placeholder="e.g., Generate a campaign brief for Q1 2026 email re-engagement targeting lapsed users..."
                rows="8"
              />
            </div>

            <button
              onClick={handleGenerate}
              disabled={loading || !prompt.trim()}
              className="w-full py-3 bg-gradient-to-r from-purple-500 to-purple-700 text-white rounded-lg font-semibold hover:from-purple-600 hover:to-purple-800 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Generating...' : 'Generate'}
            </button>

            <div className="bg-navy p-4 rounded-lg border border-gray-700">
              <p className="text-sm text-gray-400 mb-2">Quick Prompts:</p>
              <div className="space-y-2">
                <button
                  onClick={() => setPrompt('Generate a 200-word campaign brief for a summer promotion targeting new users with a 5% conversion uplift goal.')}
                  className="block w-full text-left px-3 py-2 bg-gray-800 hover:bg-gray-700 rounded text-sm text-gray-300"
                >
                  Campaign Brief
                </button>
                <button
                  onClick={() => setPrompt('Create an executive summary with 3 key takeaways and 2 recommended next actions for an email re-engagement campaign.')}
                  className="block w-full text-left px-3 py-2 bg-gray-800 hover:bg-gray-700 rounded text-sm text-gray-300"
                >
                  Executive Summary
                </button>
                <button
                  onClick={() => setPrompt('Write 5 actionable recommendations to improve email open rates based on best practices.')}
                  className="block w-full text-left px-3 py-2 bg-gray-800 hover:bg-gray-700 rounded text-sm text-gray-300"
                >
                  Recommendations
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Output Panel */}
        <div className="bg-navy-light p-6 rounded-xl border border-gray-800">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-bold text-white">Generated Insights</h2>
            {response && (
              <button
                onClick={copyToClipboard}
                className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg text-sm"
              >
                📋 Copy
              </button>
            )}
          </div>

          <div className="bg-navy p-4 rounded-lg border border-gray-700 min-h-[400px]">
            {loading ? (
              <div className="flex items-center justify-center h-full">
                <div className="text-gray-400">
                  <div className="animate-pulse">Generating insights...</div>
                </div>
              </div>
            ) : error ? (
              <div className="bg-red-900/30 border border-red-500 text-red-200 p-4 rounded">
                <p className="font-semibold mb-2">Error:</p>
                <p className="text-sm">{error}</p>
              </div>
            ) : response ? (
              <div className="text-gray-200 whitespace-pre-wrap">{response}</div>
            ) : (
              <div className="flex items-center justify-center h-full text-gray-500">
                Enter a prompt and click Generate to see insights
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
