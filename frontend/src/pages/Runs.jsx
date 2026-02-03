import { useQuery } from '@tanstack/react-query'
import { runsApi } from '../lib/api'
import { useNavigate } from 'react-router-dom'
import { CheckCircle, XCircle, Clock, AlertCircle, ChevronRight } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

export default function Runs() {
  const navigate = useNavigate()

  const { data, isLoading } = useQuery({
    queryKey: ['runs'],
    queryFn: () => runsApi.list({ limit: 50 }).then(res => res.data),
    refetchInterval: 5000,
  })

  if (isLoading) {
    return <div className="text-center py-12">Loading runs...</div>
  }

  const runs = data?.items || []

  const getStatusIcon = (status) => {
    switch (status) {
      case 'success':
        return <CheckCircle className="w-5 h-5 text-green-600" />
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-600" />
      case 'timeout':
        return <AlertCircle className="w-5 h-5 text-yellow-600" />
      default:
        return <Clock className="w-5 h-5 text-gray-600" />
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'success':
        return 'bg-green-100 text-green-700'
      case 'failed':
        return 'bg-red-100 text-red-700'
      case 'timeout':
        return 'bg-yellow-100 text-yellow-700'
      default:
        return 'bg-gray-100 text-gray-700'
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Runs</h2>
        <p className="text-gray-600 mt-1">View execution history and results</p>
      </div>

      {runs.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-gray-500">No runs yet. Schedules will appear here once they execute.</p>
        </div>
      ) : (
        <div className="card divide-y divide-gray-200">
          {runs.map((run) => (
            <div
              key={run.id}
              onClick={() => navigate(`/runs/${run.id}`)}
              className="p-6 hover:bg-gray-50 cursor-pointer transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-4 flex-1">
                  {getStatusIcon(run.status)}
                  
                  <div className="flex-1">
                    <div className="flex items-center space-x-3">
                      <span className={`px-2 py-1 text-xs font-medium rounded ${getStatusColor(run.status)}`}>
                        {run.status}
                      </span>
                      {run.http_status_code && (
                        <span className="text-sm text-gray-600">
                          HTTP {run.http_status_code}
                        </span>
                      )}
                      {run.latency_ms && (
                        <span className="text-sm text-gray-600">
                          {run.latency_ms.toFixed(0)}ms
                        </span>
                      )}
                    </div>

                    <div className="flex items-center space-x-4 mt-2 text-sm text-gray-600">
                      <span>
                        {formatDistanceToNow(new Date(run.created_at), { addSuffix: true })}
                      </span>
                      {run.error_message && (
                        <span className="text-red-600 truncate max-w-md">
                          {run.error_message}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <ChevronRight className="w-5 h-5 text-gray-400" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
