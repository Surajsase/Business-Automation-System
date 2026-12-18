import { Bot, Activity, XCircle, Clock } from "lucide-react"
import { cn } from "@/lib/utils"

interface Agent {
  id: string
  name: string
  type: string
  status: "ACTIVE" | "IDLE" | "ERROR" | "PAUSED"
  tasksCompleted: number
  currentTask?: string
}

const agents: Agent[] = [
  { id: "1", name: "Data Extraction Agent", type: "Extraction", status: "ACTIVE", tasksCompleted: 47, currentTask: "Processing Q3 Invoices" },
  { id: "2", name: "Communication Agent", type: "Comms", status: "ACTIVE", tasksCompleted: 183, currentTask: "Sending weekly report" },
  { id: "3", name: "Analysis Agent", type: "Analytics", status: "IDLE", tasksCompleted: 92 },
  { id: "4", name: "Approval Agent", type: "HITL", status: "PAUSED", tasksCompleted: 28, currentTask: "Awaiting manager approval" },
]

const statusConfig = {
  ACTIVE: { color: "text-emerald-500", bg: "bg-emerald-500", label: "Active", icon: Activity },
  IDLE: { color: "text-muted-foreground", bg: "bg-muted-foreground", label: "Idle", icon: Clock },
  ERROR: { color: "text-red-500", bg: "bg-red-500", label: "Error", icon: XCircle },
  PAUSED: { color: "text-amber-500", bg: "bg-amber-500", label: "Paused", icon: Clock },
}

export function AgentPanel() {
  return (
    <div className="rounded-xl border bg-card shadow-sm">
      <div className="flex items-center gap-2 p-6 border-b">
        <Bot className="h-4 w-4 text-primary" />
        <h3 className="font-semibold">Agent Status</h3>
        <span className="ml-auto rounded-full bg-emerald-500/10 px-2 py-0.5 text-xs text-emerald-500 font-medium">
          {agents.filter(a => a.status === "ACTIVE").length} Running
        </span>
      </div>
      <div className="divide-y">
        {agents.map((agent) => {
          const cfg = statusConfig[agent.status]
          return (
            <div key={agent.id} className="flex items-center gap-4 p-4 hover:bg-muted/30 transition-colors">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                <Bot className="h-5 w-5 text-primary" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <p className="text-sm font-medium truncate">{agent.name}</p>
                  <span className={cn("flex items-center gap-1 text-xs", cfg.color)}>
                    <span className={cn("h-1.5 w-1.5 rounded-full animate-pulse", cfg.bg)} />
                    {cfg.label}
                  </span>
                </div>
                <p className="text-xs text-muted-foreground mt-0.5 truncate">
                  {agent.currentTask ?? `${agent.tasksCompleted} tasks completed`}
                </p>
              </div>
              <div className="text-right shrink-0">
                <p className="text-sm font-semibold">{agent.tasksCompleted}</p>
                <p className="text-xs text-muted-foreground">completed</p>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
