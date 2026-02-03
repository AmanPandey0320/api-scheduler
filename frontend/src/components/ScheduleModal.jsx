import { useState, useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { schedulesApi, targetsApi } from '../lib/api'
import { X } from 'lucide-react'

export default function ScheduleModal({ schedule, onClose }) {
  const queryClient = useQueryClient()
  const [formData, setFormData] = useState({
    target_id: '',
    name: '',
    schedule_type: 'interval',
    interval_seconds: 300,
    cron_expression: '',
    window_duration_seconds: '',
    description: '',
  })
  const [error, setError] = useState(null)

  const { data: targetsData } = useQuery({
    queryKey: ['targets'],
    queryFn: () => targetsApi.list().then(res => res.data),
  })

  useEffect(() => {
    if (schedule) {
      setFormData({
        target_id: schedule.target_id || '',
        name: schedule.name || '',
        schedule_type: schedule.schedule_type || 'interval',
        interval_seconds: schedule.interval_seconds || 300,
        cron_expression: schedule.cron_expression || '',
        window_duration_seconds: schedule.window_duration_seconds || '',
        description: schedule.description || '',
      })
    }
  }, [schedule])

  const mutation = useMutation({
    mutationFn: (data) => {
      if (schedule) {
        return schedulesApi.update(schedule.id, {
          name: data.name,
          description: data.description,
        })
      }
      return schedulesApi.create(data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['schedules'])
      onClose()
    },
    onError: (err) => {
      setError(err.response?.data?.detail || 'An error occurred')
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setError(null)

    const payload = {
      target_id: formData.target_id,
      name: formData.name,
      schedule_type: formData.schedule_type,
      description: formData.description || null,
    }

    if (formData.schedule_type === 'interval') {
      payload.interval_seconds = parseInt(formData.interval_seconds)
    } else if (formData.schedule_type === 'cron') {
      payload.cron_expression = formData.cron_expression
    } else if (formData.schedule_type === 'window') {
      payload.window_duration_seconds = parseInt(formData.window_duration_seconds)
    }

    mutation.mutate(payload)
  }

  const targets = targetsData?.items || []

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-xl font-bold text-gray-900">
            {schedule ? 'Edit Schedule' : 'Create Schedule'}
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

          {!schedule && (
            <div>
              <label className="label">Target *</label>
              <select
                className="input"
                value={formData.target_id}
                onChange={(e) => setFormData({ ...formData, target_id: e.target.value })}
                required
              >
                <option value="">Select a target</option>
                {targets.map((target) => (
                  <option key={target.id} value={target.id}>
                    {target.name}
                  </option>
                ))}
              </select>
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

          {!schedule && (
            <>
              <div>
                <label className="label">Schedule Type *</label>
                <select
                  className="input"
                  value={formData.schedule_type}
                  onChange={(e) => setFormData({ ...formData, schedule_type: e.target.value })}
                >
                  <option value="interval">Interval</option>
                  <option value="cron">Cron</option>
                  <option value="window">Window</option>
                </select>
              </div>

              {formData.schedule_type === 'interval' && (
                <div>
                  <label className="label">Interval (seconds) *</label>
                  <input
                    type="number"
                    className="input"
                    value={formData.interval_seconds}
                    onChange={(e) => setFormData({ ...formData, interval_seconds: e.target.value })}
                    min="1"
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Run every {formData.interval_seconds} seconds
                  </p>
                </div>
              )}

              {formData.schedule_type === 'cron' && (
                <div>
                  <label className="label">Cron Expression *</label>
                  <input
                    type="text"
                    className="input font-mono"
                    value={formData.cron_expression}
                    onChange={(e) => setFormData({ ...formData, cron_expression: e.target.value })}
                    placeholder="0 * * * *"
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Examples: "0 * * * *" (hourly), "*/5 * * * *" (every 5 min)
                  </p>
                </div>
              )}

              {formData.schedule_type === 'window' && (
                <div>
                  <label className="label">Window Duration (seconds) *</label>
                  <input
                    type="number"
                    className="input"
                    value={formData.window_duration_seconds}
                    onChange={(e) => setFormData({ ...formData, window_duration_seconds: e.target.value })}
                    min="1"
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Run for {formData.window_duration_seconds} seconds then stop
                  </p>
                </div>
              )}
            </>
          )}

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
              {mutation.isPending ? 'Saving...' : schedule ? 'Update' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
