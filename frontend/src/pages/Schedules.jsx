import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { schedulesApi } from '../lib/api'
import { Plus, Edit, Trash2, Pause, Play, Clock } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import ScheduleModal from '../components/ScheduleModal'

export default function Schedules() {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingSchedule, setEditingSchedule] = useState(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['schedules'],
    queryFn: () => schedulesApi.list().then(res => res.data),
  })

  const deleteMutation = useMutation({
    mutationFn: schedulesApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries(['schedules'])
    },
  })

  const pauseMutation = useMutation({
    mutationFn: schedulesApi.pause,
    onSuccess: () => {
      queryClient.invalidateQueries(['schedules'])
    },
  })

  const resumeMutation = useMutation({
    mutationFn: schedulesApi.resume,
    onSuccess: () => {
      queryClient.invalidateQueries(['schedules'])
    },
  })

  const handleEdit = (schedule) => {
    setEditingSchedule(schedule)
    setIsModalOpen(true)
  }

  const handleDelete = async (id) => {
    if (confirm('Are you sure you want to delete this schedule?')) {
      await deleteMutation.mutateAsync(id)
    }
  }

  const handleTogglePause = async (schedule) => {
    if (schedule.status === 'active') {
      await pauseMutation.mutateAsync(schedule.id)
    } else {
      await resumeMutation.mutateAsync(schedule.id)
    }
  }

  const handleCloseModal = () => {
    setIsModalOpen(false)
    setEditingSchedule(null)
  }

  if (isLoading) {
    return <div className="text-center py-12">Loading schedules...</div>
  }

  const schedules = data?.items || []

  const getScheduleInfo = (schedule) => {
    if (schedule.schedule_type === 'interval') {
      return `Every ${schedule.interval_seconds}s`
    } else if (schedule.schedule_type === 'cron') {
      return schedule.cron_expression
    } else if (schedule.schedule_type === 'window') {
      return `${schedule.window_duration_seconds}s window`
    }
    return schedule.schedule_type
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Schedules</h2>
          <p className="text-gray-600 mt-1">Manage execution schedules</p>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="btn btn-primary flex items-center space-x-2"
        >
          <Plus className="w-4 h-4" />
          <span>New Schedule</span>
        </button>
      </div>

      {schedules.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-gray-500">No schedules yet. Create your first schedule to start automating.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {schedules.map((schedule) => (
            <div key={schedule.id} className="card p-6">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-3">
                    <h3 className="text-lg font-semibold text-gray-900">{schedule.name}</h3>
                    <span
                      className={`px-2 py-1 text-xs font-medium rounded ${
                        schedule.status === 'active'
                          ? 'bg-green-100 text-green-700'
                          : schedule.status === 'paused'
                          ? 'bg-yellow-100 text-yellow-700'
                          : 'bg-gray-100 text-gray-700'
                      }`}
                    >
                      {schedule.status}
                    </span>
                    <span className="px-2 py-1 text-xs font-medium bg-blue-100 text-blue-700 rounded">
                      {schedule.schedule_type}
                    </span>
                  </div>
                  
                  <div className="flex items-center space-x-2 mt-2 text-sm text-gray-600">
                    <Clock className="w-4 h-4" />
                    <span>{getScheduleInfo(schedule)}</span>
                  </div>

                  {schedule.description && (
                    <p className="text-sm text-gray-600 mt-2">{schedule.description}</p>
                  )}

                  <div className="flex items-center space-x-6 mt-4 text-sm">
                    <div>
                      <span className="text-gray-500">Runs:</span>{' '}
                      <span className="font-medium text-gray-900">{schedule.run_count}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Failures:</span>{' '}
                      <span className="font-medium text-red-600">{schedule.failure_count}</span>
                    </div>
                    {schedule.last_run_at && (
                      <div>
                        <span className="text-gray-500">Last run:</span>{' '}
                        <span className="font-medium text-gray-900">
                          {formatDistanceToNow(new Date(schedule.last_run_at), { addSuffix: true })}
                        </span>
                      </div>
                    )}
                    {schedule.next_run_at && (
                      <div>
                        <span className="text-gray-500">Next run:</span>{' '}
                        <span className="font-medium text-gray-900">
                          {formatDistanceToNow(new Date(schedule.next_run_at), { addSuffix: true })}
                        </span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex items-center space-x-2 ml-4">
                  <button
                    onClick={() => handleTogglePause(schedule)}
                    className={`p-2 rounded-lg transition-colors ${
                      schedule.status === 'active'
                        ? 'text-gray-600 hover:text-yellow-600 hover:bg-yellow-50'
                        : 'text-gray-600 hover:text-green-600 hover:bg-green-50'
                    }`}
                    disabled={pauseMutation.isPending || resumeMutation.isPending}
                  >
                    {schedule.status === 'active' ? (
                      <Pause className="w-4 h-4" />
                    ) : (
                      <Play className="w-4 h-4" />
                    )}
                  </button>
                  <button
                    onClick={() => handleEdit(schedule)}
                    className="p-2 text-gray-600 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(schedule.id)}
                    className="p-2 text-gray-600 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                    disabled={deleteMutation.isPending}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {isModalOpen && (
        <ScheduleModal
          schedule={editingSchedule}
          onClose={handleCloseModal}
        />
      )}
    </div>
  )
}
