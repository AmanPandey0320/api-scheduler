import { useQuery } from '@tanstack/react-query'
import { useParams, useNavigate } from 'react-router-dom'
import { runsApi } from '../lib/api'
import { ArrowLeft, CheckCircle, XCircle, Clock, AlertCircle } from 'lucide-react'
import { format } from 'date-fns'

export default function RunDetails() {
  const { runId } = useParams()
  const navigate = useNavigate()

  const { data: run, isLoading } = useQuery({
    queryKey: ['runs', runId],
    queryFn: () => runsApi.get(runId).then(res => res.data),
  })

  if (isLoading) {
    return <div className="text-center py-12">Loading run details...</div>
  }

  if (!run) {
    return <div className="text-center py-12">Run not found</div>
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'success':
        return <CheckCircle className="w-6 h-6 text-green-600" />
      case 'failed':
        return <XCircle className="w-6 h-6 text-red-600" />
      case 'timeout':
        return <AlertCircle className="w-6 h-6 text-yellow-600" />
      default:
        return <Clock className="w-6 h-6 text-gray-600" />
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center space-x-4">
        <button
          onClick={() => navigate('/runs')}
          className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Run Details</h2>
          <p className="text-gray-600 text-sm mt-1">{run.id}</p>
        </div>
      </div>

      {/* Summary Card */}
      <div className="card p-6">
        <div className="flex items-start space-x-4">
          {getStatusIcon(run.status)}
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 capitalize">{run.status}</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4 text-sm">
              {run.http_status_code && (
                <div>
                  <p className="text-gray-600">HTTP Status</p>
                  <p className="font-medium text-gray-900">{run.http_status_code}</p>
                </div>
              )}
              {run.latency_ms && (
                <div>
                  <p className="text-gray-600">Latency</p>
                  <p className="font-medium text-gray-900">{run.latency_ms.toFixed(2)} ms</p>
                </div>
              )}
              {run.response_size_bytes && (
                <div>
                  <p className="text-gray-600">Response Size</p>
                  <p className="font-medium text-gray-900">{run.response_size_bytes} bytes</p>
                </div>
              )}
              <div>
                <p className="text-gray-600">Created</p>
                <p className="font-medium text-gray-900">
                  {format(new Date(run.created_at), 'PPpp')}
                </p>
              </div>
            </div>
            {run.error_message && (
              <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
                <p className="text-sm font-medium text-red-900">Error</p>
                <p className="text-sm text-red-700 mt-1">{run.error_message}</p>
                {run.error_type && (
                  <p className="text-xs text-red-600 mt-1">Type: {run.error_type}</p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Attempts */}
      {run.attempts && run.attempts.length > 0 && (
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Attempts ({run.attempts.length})
          </h3>
          <div className="space-y-4">
            {run.attempts.map((attempt) => (
              <div key={attempt.id} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center space-x-3">
                    <span className="font-medium text-gray-900">
                      Attempt #{attempt.attempt_number}
                    </span>
                    <span className={`px-2 py-1 text-xs font-medium rounded ${
                      attempt.status === 'success'
                        ? 'bg-green-100 text-green-700'
                        : attempt.status === 'failed'
                        ? 'bg-red-100 text-red-700'
                        : 'bg-gray-100 text-gray-700'
                    }`}>
                      {attempt.status}
                    </span>
                  </div>
                  {attempt.latency_ms && (
                    <span className="text-sm text-gray-600">
                      {attempt.latency_ms.toFixed(2)} ms
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-gray-600">Request</p>
                    <p className="font-mono text-xs bg-gray-50 p-2 rounded mt-1">
                      {attempt.request_method} {attempt.request_url}
                    </p>
                  </div>
                  {attempt.response_status_code && (
                    <div>
                      <p className="text-gray-600">Response Status</p>
                      <p className="font-medium text-gray-900 mt-1">
                        {attempt.response_status_code}
                      </p>
                    </div>
                  )}
                </div>

                {attempt.request_headers && Object.keys(attempt.request_headers).length > 0 && (
                  <div className="mt-3">
                    <p className="text-sm text-gray-600 mb-1">Request Headers</p>
                    <pre className="text-xs bg-gray-50 p-2 rounded overflow-x-auto">
                      {JSON.stringify(attempt.request_headers, null, 2)}
                    </pre>
                  </div>
                )}

                {attempt.request_body && (
                  <div className="mt-3">
                    <p className="text-sm text-gray-600 mb-1">Request Body</p>
                    <pre className="text-xs bg-gray-50 p-2 rounded overflow-x-auto">
                      {attempt.request_body}
                    </pre>
                  </div>
                )}

                {attempt.response_body && (
                  <div className="mt-3">
                    <p className="text-sm text-gray-600 mb-1">Response Body</p>
                    <pre className="text-xs bg-gray-50 p-2 rounded overflow-x-auto max-h-40">
                      {attempt.response_body}
                    </pre>
                  </div>
                )}

                {attempt.error_message && (
                  <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded">
                    <p className="text-sm font-medium text-red-900">Error</p>
                    <p className="text-sm text-red-700 mt-1">{attempt.error_message}</p>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
