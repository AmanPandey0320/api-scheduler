import { useState, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { targetsApi } from '../lib/api'
import { X } from 'lucide-react'

export default function TargetModal({ target, onClose }) {
  const queryClient = useQueryClient()
  const [formData, setFormData] = useState({
    name: '',
    url: '',
    method: 'GET',
    headers: '{}',
    body_template: '',
    description: '',
  })
  const [error, setError] = useState(null)

  useEffect(() => {
    if (target) {
      setFormData({
        name: target.name || '',
        url: target.url || '',
        method: target.method || 'GET',
        headers: JSON.stringify(target.headers || {}, null, 2),
        body_template: target.body_template || '',
        description: target.description || '',
      })
    }
  }, [target])

  const mutation = useMutation({
    mutationFn: (data) => {
      if (target) {
        return targetsApi.update(target.id, data)
      }
      return targetsApi.create(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['targets'])
      onClose()
    },
    onError: (err) => {
      setError(err.response?.data?.detail || 'An error occurred')
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setError(null)

    try {
      const headers = formData.headers.trim() ? JSON.parse(formData.headers) : {}
      
      mutation.mutate({
        name: formData.name,
        url: formData.url,
        method: formData.method,
        headers,
        body_template: formData.body_template || null,
        description: formData.description || null,
      })
    } catch (err) {
      setError('Invalid JSON in headers field')
    }
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-xl font-bold text-gray-900">
            {target ? 'Edit Target' : 'Create Target'}
          </h2>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
              {error}
            </div>
          )}

          <div>
            <label className="label">Name *</label>
            <input
              type="text"
              className="input"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
          </div>

          <div>
            <label className="label">URL *</label>
            <input
              type="url"
              className="input"
              value={formData.url}
              onChange={(e) => setFormData({ ...formData, url: e.target.value })}
              placeholder="https://example.com/webhook"
              required
            />
          </div>

          <div>
            <label className="label">Method *</label>
            <select
              className="input"
              value={formData.method}
              onChange={(e) => setFormData({ ...formData, method: e.target.value })}
            >
              <option value="GET">GET</option>
              <option value="POST">POST</option>
              <option value="PUT">PUT</option>
              <option value="PATCH">PATCH</option>
              <option value="DELETE">DELETE</option>
            </select>
          </div>

          <div>
            <label className="label">Headers (JSON)</label>
            <textarea
              className="input font-mono text-sm"
              rows="4"
              value={formData.headers}
              onChange={(e) => setFormData({ ...formData, headers: e.target.value })}
              placeholder='{"Authorization": "Bearer token"}'
            />
          </div>

          <div>
            <label className="label">Body Template</label>
            <textarea
              className="input font-mono text-sm"
              rows="4"
              value={formData.body_template}
              onChange={(e) => setFormData({ ...formData, body_template: e.target.value })}
              placeholder='{"event": "scheduled"}'
            />
          </div>

          <div>
            <label className="label">Description</label>
            <textarea
              className="input"
              rows="2"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Optional description"
            />
          </div>

          <div className="flex items-center justify-end space-x-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="btn btn-secondary"
              disabled={mutation.isPending}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={mutation.isPending}
            >
              {mutation.isPending ? 'Saving...' : target ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
