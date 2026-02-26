import React, { useState, useEffect } from 'react'
import axios from 'axios'

const API_BASE = 'http://127.0.0.1:5001'

export default function Analytics() {
  const [customerData, setCustomerData] = useState(null)
  const [productData, setProductData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('customers') // 'customers' or 'products'

  useEffect(() => {
    loadAnalytics()
  }, [])

  const loadAnalytics = async () => {
    try {
      const [customersRes, productsRes] = await Promise.all([
        axios.get(`${API_BASE}/api/analytics/customers`),
        axios.get(`${API_BASE}/api/analytics/products`)
      ])
      setCustomerData(customersRes.data.data)
      setProductData(productsRes.data.data)
      setError(null)
    } catch (err) {
      console.error('Failed to load analytics:', err)
      setError('Failed to load analytics data')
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
        <div className="text-gray-400">Loading analytics...</div>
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
      <h1 className="text-3xl font-bold text-white mb-2">Analytics</h1>
      <p className="text-gray-400 mb-8">Customer and product performance insights</p>

      {/* Tab Navigation */}
      <div className="flex gap-4 mb-8">
        <button
          onClick={() => setActiveTab('customers')}
          className={`px-6 py-3 rounded-lg font-semibold transition-colors ${
            activeTab === 'customers'
              ? 'bg-purple-600 text-white'
              : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
          }`}
        >
          Customer Analytics
        </button>
        <button
          onClick={() => setActiveTab('products')}
          className={`px-6 py-3 rounded-lg font-semibold transition-colors ${
            activeTab === 'products'
              ? 'bg-purple-600 text-white'
              : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
          }`}
        >
          Product Performance
        </button>
      </div>

      {/* Customer Analytics Tab */}
      {activeTab === 'customers' && customerData && (
        <div className="space-y-8">
          {/* Demographics Distribution */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
              <h3 className="text-lg font-bold text-white mb-4">Age Distribution</h3>
              <div className="space-y-3">
                {customerData.demographics.age_distribution.map((item, idx) => (
                  <div key={idx} className="flex justify-between items-center">
                    <span className="text-gray-300">{item.age_group}</span>
                    <span className="text-white font-semibold">{formatNumber(item.count)}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
              <h3 className="text-lg font-bold text-white mb-4">Income Groups</h3>
              <div className="space-y-3">
                {customerData.demographics.income_distribution.map((item, idx) => (
                  <div key={idx} className="flex justify-between items-center">
                    <span className="text-gray-300">{item.income_group}</span>
                    <span className="text-white font-semibold">{formatNumber(item.count)}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-gray-800 rounded-xl border border-gray-700 p-6">
              <h3 className="text-lg font-bold text-white mb-4">Geo Locations</h3>
              <div className="space-y-3">
                {customerData.demographics.geo_distribution.slice(0, 5).map((item, idx) => (
                  <div key={idx} className="flex justify-between items-center">
                    <span className="text-gray-300">{item.geo_location}</span>
                    <span className="text-white font-semibold">{formatNumber(item.count)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Customer Segments */}
          <div className="bg-gray-800 rounded-xl border border-gray-700">
            <div className="p-6 border-b border-gray-700">
              <h2 className="text-xl font-bold text-white">Customer Segments Breakdown</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Income Group</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Age Group</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Customers</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Orders</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Avg LTV Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {customerData.segments.slice(0, 20).map((segment, idx) => (
                    <tr key={idx} className="hover:bg-gray-750">
                      <td className="px-6 py-4 text-sm text-gray-300">{segment.income_group}</td>
                      <td className="px-6 py-4 text-sm text-gray-300">{segment.age_group}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(segment.customer_count)}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(segment.total_orders)}</td>
                      <td className="px-6 py-4 text-sm text-white text-right font-semibold">{formatCurrency(segment.total_revenue)}</td>
                      <td className="px-6 py-4 text-sm text-purple-400 text-right">{segment.avg_ltv_score?.toFixed(1) || 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Top Customers */}
          <div className="bg-gray-800 rounded-xl border border-gray-700">
            <div className="p-6 border-b border-gray-700">
              <h2 className="text-xl font-bold text-white">Top 20 Customers by Revenue</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Customer ID</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Income</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Age</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Location</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">LTV Score</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Orders</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Profit</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {customerData.top_customers.slice(0, 20).map((customer, idx) => (
                    <tr key={idx} className="hover:bg-gray-750">
                      <td className="px-6 py-4 text-sm font-mono text-purple-400">{customer.customer_id}</td>
                      <td className="px-6 py-4 text-sm text-gray-300">{customer.income_group}</td>
                      <td className="px-6 py-4 text-sm text-gray-300">{customer.age_group}</td>
                      <td className="px-6 py-4 text-sm text-gray-400">{customer.geo_location}</td>
                      <td className="px-6 py-4 text-sm text-purple-400 text-right font-semibold">{customer.ltv_score?.toFixed(1)}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(customer.order_count)}</td>
                      <td className="px-6 py-4 text-sm text-white text-right font-semibold">{formatCurrency(customer.total_revenue)}</td>
                      <td className="px-6 py-4 text-sm text-green-400 text-right font-semibold">{formatCurrency(customer.total_profit)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Product Performance Tab */}
      {activeTab === 'products' && productData && (
        <div className="space-y-8">
          {/* Transaction Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Total Transactions</div>
              <div className="text-3xl font-bold text-white">{formatNumber(productData.transaction_summary.total_transactions)}</div>
            </div>
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Avg Transaction Value</div>
              <div className="text-3xl font-bold text-white">{formatCurrency(productData.transaction_summary.avg_transaction_value)}</div>
            </div>
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Total Revenue</div>
              <div className="text-3xl font-bold text-white">{formatCurrency(productData.transaction_summary.total_revenue)}</div>
            </div>
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <div className="text-gray-400 text-sm mb-2">Avg Discount</div>
              <div className="text-3xl font-bold text-white">{formatCurrency(productData.transaction_summary.avg_discount)}</div>
            </div>
          </div>

          {/* Category Performance */}
          <div className="bg-gray-800 rounded-xl border border-gray-700">
            <div className="p-6 border-b border-gray-700">
              <h2 className="text-xl font-bold text-white">Product Category Performance</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Category</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Orders</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Units Sold</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Avg Order Value</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {productData.category_performance.map((category, idx) => (
                    <tr key={idx} className="hover:bg-gray-750">
                      <td className="px-6 py-4 text-sm text-gray-300 font-semibold">{category.category}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(category.order_count)}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(category.total_units)}</td>
                      <td className="px-6 py-4 text-sm text-white text-right font-semibold">{formatCurrency(category.total_revenue)}</td>
                      <td className="px-6 py-4 text-sm text-purple-400 text-right">{formatCurrency(category.avg_order_value)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Sector Trends */}
          <div className="bg-gray-800 rounded-xl border border-gray-700">
            <div className="p-6 border-b border-gray-700">
              <h2 className="text-xl font-bold text-white">Transaction Volume by Sector</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Sector</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Transactions</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {productData.sector_trends.map((sector, idx) => (
                    <tr key={idx} className="hover:bg-gray-750">
                      <td className="px-6 py-4 text-sm text-gray-300 font-semibold">{sector.sector}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(sector.transaction_count)}</td>
                      <td className="px-6 py-4 text-sm text-white text-right font-semibold">{formatCurrency(sector.total_revenue)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Top Products */}
          <div className="bg-gray-800 rounded-xl border border-gray-700">
            <div className="p-6 border-b border-gray-700">
              <h2 className="text-xl font-bold text-white">Top 20 Products by Revenue</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-900">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Product</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Category</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase">Sector</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Orders</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Units</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Revenue</th>
                    <th className="px-6 py-3 text-right text-xs font-medium text-gray-400 uppercase">Avg Order</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {productData.top_products.slice(0, 20).map((product, idx) => (
                    <tr key={idx} className="hover:bg-gray-750">
                      <td className="px-6 py-4 text-sm text-gray-300">{product.product}</td>
                      <td className="px-6 py-4 text-sm text-gray-400">{product.category}</td>
                      <td className="px-6 py-4 text-sm text-gray-400">{product.sector}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(product.order_count)}</td>
                      <td className="px-6 py-4 text-sm text-gray-300 text-right">{formatNumber(product.total_units)}</td>
                      <td className="px-6 py-4 text-sm text-white text-right font-semibold">{formatCurrency(product.total_revenue)}</td>
                      <td className="px-6 py-4 text-sm text-purple-400 text-right">{formatCurrency(product.avg_order_value)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
