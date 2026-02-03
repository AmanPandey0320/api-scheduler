import { useQuery } from '@tanstack/react-query'
import { metricsApi } from '../lib/api'
import { Activity, Clock, CheckCircle, XCircle, AlertCircle, TrendingUp } from 'lucide-react'

export default function Dashboard() {
  const { data: metrics, isLoading } = useQuery({
    queryKey: ['metrics'],
    queryFn: () => metricsApi.get().then(res => res.data),
    refetchInterval: 5000,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading metrics...</div>
      </div>
    )
  }

  const stats = [
    {
      label: 'Total Schedules',
      value: metrics?.total_schedules || 0,
      icon: Clock,
      color: 'blue',
    },
    {
      label: 'Active Schedules',
      value: metrics?.active_schedules || 0,
      icon: Activity,
      color: 'green',
    },
    {
      label: 'Total Runs',
      value: metrics?.total_runs || 0,
      icon: TrendingUp,
      color: 'purple',
    },
    {
      label: 'Successful Runs',
      value: metrics?.successful_runs || 0,
      icon: CheckCircle,
      color: 'green',
    },
    {
      label: 'Failed Runs',
      value: metrics?.failed_runs || 0,
      icon: XCircle,
      color: 'red',
    },
    {
      label: 'Timeout Runs',
      value: metrics?.timeout_runs || 0,
      icon: AlertCircle,
      color: 'yellow',
    },
  ]

  const colorClasses = {
    blue: 'bg-blue-100 text-blue-600',
    green: 'bg-green-100 text-green-600',
    purple: 'bg-purple-100 text-purple-600',
    red: 'bg-red-100 text-red-600',
    yellow: 'bg-yellow-100 text-yellow-600',
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="text-gray-600 mt-1">Monitor your API scheduler performance</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">{label}</p>
                <p className="text-3xl font-bold text-gray-900 mt-2">{value}</p>
              </div>
              <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
                <Icon className="w-6 h-6" />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Performance Metrics */}
      {metrics && (
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Performance Metrics</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <p className="text-sm text-gray-600">Average Latency</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">
                {metrics.average_latency_ms?.toFixed(2) || 0} ms
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-600">P95 Latency</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">
                {metrics.p95_latency_ms?.toFixed(2) || 0} ms
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-600">P99 Latency</p>
              <p className="text-2xl font-bold text-gray-900 mt-1">
                {metrics.p99_latency_ms?.toFixed(2) || 0} ms
              </p>
            </div>
          </div>
        </div>
      )}

      {/* HTTP Status Codes */}
      {metrics && (
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">HTTP Responses</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <p className="text-sm text-gray-600">4xx Responses</p>
              <p className="text-2xl font-bold text-yellow-600 mt-1">
                {metrics.total_4xx_responses || 0}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-600">5xx Responses</p>
              <p className="text-2xl font-bold text-red-600 mt-1">
                {metrics.total_5xx_responses || 0}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
