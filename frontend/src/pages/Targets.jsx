import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { targetsApi } from '../lib/api'
import { Plus, Edit, Trash2, ExternalLink } from 'lucide-react'
import TargetModal from '../components/TargetModal'

export default function Targets() {
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingTarget, setEditingTarget] = useState(null)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['targets'],
    queryFn: () => targetsApi.list().then(res => res.data),
  })

  const deleteMutation = useMutation({
    mutationFn: targetsApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries(['targets'])
    },
  })

  const handleEdit = (target) => {
    setEditingTarget(target)
    setIsModalOpen(true)
  }

  const handleDelete = async (id) => {
    if (confirm('Are you sure you want to delete this target?')) {
      await deleteMutation.mutateAsync(id)
    }
  }

  const handleCloseModal = () => {
    setIsModalOpen(false)
    setEditingTarget(null)
  }

  if (isLoading) {
    return <div className="text-center py-12">Loading targets...</div>
  }

  const targets = data?.items || []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Targets</h2>
          <p className="text-gray-600 mt-1">Manage HTTP endpoints to schedule</p>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="btn btn-primary flex items-center space-x-2"
        >
          <Plus className="w-4 h-4" />
          <span>New Target</span>
        </button>
      </div>

      {targets.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-gray-500">No targets yet. Create your first target to get started.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {targets.map((target) => (
            <div key={target.id} className="card p-6">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-3">
                    <h3 className="text-lg font-semibold text-gray-900">{target.name}</h3>
                    <span className="px-2 py-1 text-xs font-medium bg-gray-100 text-gray-700 rounded">
                      {target.method}
                    </span>
                  </div>
                  <div className="flex items-center space-x-2 mt-2 text-sm text-gray-600">
                    <ExternalLink className="w-4 h-4" />
                    <a
                      href={target.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="hover:text-blue-600 break-all"
                    >
                      {target.url}
                    </a>
                  </div>
                  {target.description && (
                    <p className="text-sm text-gray-600 mt-2">{target.description}</p>
                  )}
                  {target.headers && Object.keys(target.headers).length > 0 && (
                    <div className="mt-3">
                      <p className="text-xs font-medium text-gray-700 mb-1">Headers:</p>
                      <div className="flex flex-wrap gap-2">
                        {Object.keys(target.headers).map((key) => (
                          <span
                            key={key}
                            className="px-2 py-1 text-xs bg-blue-50 text-blue-700 rounded"
                          >
                            {key}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
                <div className="flex items-center space-x-2 ml-4">
                  <button
                    onClick={() => handleEdit(target)}
                    className="p-2 text-gray-600 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                  >
                    <Edit className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(target.id)}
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
        <TargetModal
          target={editingTarget}
          onClose={handleCloseModal}
        />
      )}
    </div>
  )
}
