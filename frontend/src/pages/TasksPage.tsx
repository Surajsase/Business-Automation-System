import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/Table'
import { Badge } from '../components/Badge'
import { Card, CardContent, CardHeader, CardTitle } from '../components/Card'
import { format } from 'date-fns'
import { TaskDetailModal } from '../components/TaskDetailModal'

import { useAuthStore } from '../lib/store'

import { useMutation, useQueryClient } from '@tanstack/react-query'

export function TasksPage() {
  const { user } = useAuthStore()
  const isEmployee = user?.role === 'Employee'
  const queryClient = useQueryClient()

  const [selectedTask, setSelectedTask] = useState<any>(null)
  const { data: tasks, isLoading } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.get('/api/tasks/').then(res => res.data)
  })

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string, status: string }) => 
      api.patch(`/api/tasks/${id}`, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      setSelectedTask(null)
    }
  })

  const handleStatusChange = (status: string) => {
    if (selectedTask) {
      statusMutation.mutate({ id: selectedTask.id, status })
    }
  }

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'CRITICAL': return 'bg-red-500 hover:bg-red-600'
      case 'HIGH': return 'bg-orange-500 hover:bg-orange-600'
      case 'MEDIUM': return 'bg-blue-500 hover:bg-blue-600'
      default: return 'bg-slate-500 hover:bg-slate-600'
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'COMPLETED':
      case 'RESOLVED': return 'bg-emerald-500 hover:bg-emerald-600'
      case 'IN_PROGRESS': return 'bg-indigo-500 hover:bg-indigo-600'
      case 'OPEN': return 'bg-slate-400 hover:bg-slate-500'
      case 'FAILED': return 'bg-red-500 hover:bg-red-600'
      default: return 'bg-slate-400 hover:bg-slate-500'
    }
  }

  const syncMutation = useMutation({
    mutationFn: () => api.post('/api/intake/fetch-emails').then(res => res.data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      alert(`Synced! Created ${data.length} tasks from emails.`)
    },
    onError: (err: any) => {
      alert(`Failed to sync: ${err.response?.data?.detail || err.message}`)
    }
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">{isEmployee ? "My Tasks" : "Task Board"}</h2>
          <p className="text-muted-foreground">{isEmployee ? "Manage your assigned tasks." : "Manage all system and human tasks."}</p>
        </div>
        {!isEmployee && (
          <button 
            onClick={() => syncMutation.mutate()} 
            disabled={syncMutation.isPending}
            className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-md hover:bg-primary/90 transition-colors disabled:opacity-50"
          >
            {syncMutation.isPending ? 'Syncing...' : 'Sync Gmail'}
          </button>
        )}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{isEmployee ? "Assigned Tasks" : "All Tasks"}</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="py-8 text-center text-muted-foreground">Loading tasks...</div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Title</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Priority</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead>Due Date</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tasks?.map((task: any) => (
                    <TableRow 
                      key={task.id} 
                      className="cursor-pointer hover:bg-muted/50 transition-colors"
                      onClick={() => setSelectedTask(task)}
                    >
                      <TableCell className="font-medium">{task.title}</TableCell>
                      <TableCell>
                        <Badge className={getStatusColor(task.status)}>
                          {task.status.replace('_', ' ')}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Badge className={getPriorityColor(task.priority)}>
                          {task.priority}
                        </Badge>
                      </TableCell>
                      <TableCell>{format(new Date(task.created_at), 'MMM dd, yyyy')}</TableCell>
                      <TableCell>{task.due_date ? format(new Date(task.due_date), 'MMM dd, yyyy') : '--'}</TableCell>
                    </TableRow>
                  ))}
                  {(!tasks || tasks.length === 0) && (
                    <TableRow>
                      <TableCell colSpan={5} className="text-center py-6 text-muted-foreground">
                        No tasks found.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      {selectedTask && (
        <TaskDetailModal 
          task={selectedTask} 
          onClose={() => setSelectedTask(null)} 
          onStatusChange={isEmployee ? handleStatusChange : undefined}
        />
      )}
    </div>
  )
}
