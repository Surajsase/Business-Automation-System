import { Badge } from "./Badge"

export interface Task {
  id: string
  title: string
  status: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED"
  priority: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"
  assignee: string
  dueDate: string
}

const statusVariant: Record<Task["status"], "warning" | "default" | "success" | "destructive"> = {
  PENDING: "warning",
  RUNNING: "default",
  COMPLETED: "success",
  FAILED: "destructive",
}

const priorityVariant: Record<Task["priority"], "secondary" | "warning" | "default" | "destructive"> = {
  LOW: "secondary",
  MEDIUM: "warning",
  HIGH: "default",
  CRITICAL: "destructive",
}

interface TaskTableProps {
  tasks: Task[]
}

export function TaskTable({ tasks }: TaskTableProps) {
  return (
    <div className="rounded-xl border bg-card shadow-sm overflow-hidden">
      <div className="flex items-center justify-between p-6 border-b">
        <div>
          <h3 className="font-semibold">Active Tasks</h3>
          <p className="text-sm text-muted-foreground mt-0.5">{tasks.length} tasks total</p>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b bg-muted/50">
              <th className="px-6 py-3 text-left font-medium text-muted-foreground">Task</th>
              <th className="px-6 py-3 text-left font-medium text-muted-foreground">Status</th>
              <th className="px-6 py-3 text-left font-medium text-muted-foreground">Priority</th>
              <th className="px-6 py-3 text-left font-medium text-muted-foreground">Assignee</th>
              <th className="px-6 py-3 text-left font-medium text-muted-foreground">Due Date</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {tasks.map((task) => (
              <tr key={task.id} className="hover:bg-muted/30 transition-colors cursor-pointer">
                <td className="px-6 py-4 font-medium">{task.title}</td>
                <td className="px-6 py-4">
                  <Badge variant={statusVariant[task.status]}>{task.status}</Badge>
                </td>
                <td className="px-6 py-4">
                  <Badge variant={priorityVariant[task.priority]}>{task.priority}</Badge>
                </td>
                <td className="px-6 py-4 text-muted-foreground">{task.assignee}</td>
                <td className="px-6 py-4 text-muted-foreground">{task.dueDate}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
