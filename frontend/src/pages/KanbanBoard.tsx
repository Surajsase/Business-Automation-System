import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import {
  DndContext,
  closestCorners,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors
} from '@dnd-kit/core'
import {
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
  useSortable
} from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { Card, CardContent } from '../components/Card'
import { Badge } from '../components/Badge'
import { TaskDetailModal } from '../components/TaskDetailModal'
import { CreateTaskModal } from '../components/CreateTaskModal'
import { Button } from '../components/Button'

const COLUMNS = [
  { id: 'OPEN', title: 'Open' },
  { id: 'IN_PROGRESS', title: 'In Progress' },
  { id: 'REVIEW', title: 'Review' },
  { id: 'RESOLVED', title: 'Resolved' }
]

function SortableTask({ task, onClick }: { task: any, onClick: () => void }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: task.id })
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  }

  const priorityColor = task.priority === 'CRITICAL' ? 'bg-red-500' :
    task.priority === 'HIGH' ? 'bg-orange-500' :
    task.priority === 'MEDIUM' ? 'bg-blue-500' : 'bg-slate-500'

  return (
    <div ref={setNodeRef} style={style} {...attributes} {...listeners} className="touch-none mb-2">
      <Card onClick={onClick} className="cursor-grab active:cursor-grabbing hover:border-primary transition-colors">
        <CardContent className="p-3">
          <div className="font-medium text-sm mb-2">{task.title}</div>
          <div className="flex justify-between items-center">
            <Badge className={`text-[10px] px-1 py-0 ${priorityColor}`}>{task.priority}</Badge>
            <span className="text-xs text-muted-foreground">{task.assigned_to ? 'Assigned' : 'Unassigned'}</span>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

function Column({ title, tasks, onTaskClick }: { id: string, title: string, tasks: any[], onTaskClick: (task: any) => void }) {
  return (
    <div className="flex-1 bg-muted/30 rounded-lg p-4 flex flex-col min-w-[250px]">
      <div className="font-semibold mb-4 flex justify-between items-center text-sm">
        <span className="text-muted-foreground">{title}</span>
        <Badge variant="secondary" className="bg-background">{tasks.length}</Badge>
      </div>
      <SortableContext items={tasks.map(t => t.id)} strategy={verticalListSortingStrategy}>
        <div className="flex-1 overflow-y-auto min-h-[500px]">
          {tasks.map(task => (
            <SortableTask key={task.id} task={task} onClick={() => onTaskClick(task)} />
          ))}
        </div>
      </SortableContext>
    </div>
  )
}

export function KanbanBoard() {
  const queryClient = useQueryClient()
  const { data: serverTasks, isLoading } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => api.get('/api/tasks/').then(res => res.data)
  })

  const [tasks, setTasks] = useState<any[]>([])
  const [selectedTask, setSelectedTask] = useState<any>(null)
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false)

  useEffect(() => {
    if (serverTasks) {
      setTasks(serverTasks)
    }
  }, [serverTasks])

  const mutation = useMutation({
    mutationFn: ({ id, status }: { id: string, status: string }) => 
      api.patch(`/api/tasks/${id}`, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
    }
  })

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  )

  const handleDragEnd = (event: any) => {
    const { active, over } = event
    if (!over) return

    const activeId = active.id
    const overId = over.id

    const activeTask = tasks.find(t => t.id === activeId)
    const overTask = tasks.find(t => t.id === overId)

    if (!activeTask) return

    let newStatus = activeTask.status

    if (COLUMNS.find(c => c.id === overId)) {
      newStatus = overId
    } else if (overTask) {
      newStatus = overTask.status
    }

    if (newStatus !== activeTask.status) {
      setTasks(prev => prev.map(t => t.id === activeId ? { ...t, status: newStatus } : t))
      mutation.mutate({ id: activeId, status: newStatus })
    }
  }

  if (isLoading) return <div className="p-8 text-muted-foreground">Loading board...</div>

  return (
    <div className="space-y-6 flex flex-col h-full">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Kanban Board</h2>
          <p className="text-muted-foreground">Drag and drop tasks to update their status.</p>
        </div>
        <Button onClick={() => setIsCreateModalOpen(true)}>Create AI Task</Button>
      </div>

      <DndContext sensors={sensors} collisionDetection={closestCorners} onDragEnd={handleDragEnd}>
        <div className="flex gap-6 overflow-x-auto pb-4 flex-1">
          {COLUMNS.map(col => (
            <div key={col.id} className="flex-1 min-w-[280px]">
              <SortableContext items={[col.id]} strategy={verticalListSortingStrategy}>
                <Column 
                  id={col.id} 
                  title={col.title} 
                  tasks={tasks.filter(t => t.status === col.id)} 
                  onTaskClick={(task) => setSelectedTask(task)}
                />
              </SortableContext>
            </div>
          ))}
        </div>
      </DndContext>

      {selectedTask && (
        <TaskDetailModal 
          task={selectedTask} 
          onClose={() => setSelectedTask(null)} 
          isAdmin={true}
        />
      )}
      {isCreateModalOpen && (
        <CreateTaskModal onClose={() => setIsCreateModalOpen(false)} />
      )}
    </div>
  )
}
