import { LayoutDashboard, Users, CheckSquare, Settings, KanbanSquare, FileText, LineChart, BotMessageSquare } from "lucide-react"
import { Link, useLocation } from "react-router-dom"
import { cn } from "../lib/utils"
import { useAuthStore } from "../lib/store"

export function Sidebar() {
  const location = useLocation()
  
  const { user } = useAuthStore()

  const allNavItems = [
    { id: "/", label: "Dashboard", icon: LayoutDashboard, adminOnly: true },
    { id: "/tasks", label: user?.role === 'Employee' ? "My Tasks" : "Task Board", icon: CheckSquare, adminOnly: false },
    { id: "/kanban", label: "Kanban", icon: KanbanSquare, adminOnly: true },
    { id: "/employees", label: "Employees", icon: Users, adminOnly: true },
    { id: "/reports", label: "Reports", icon: FileText, adminOnly: true },
    { id: "/analytics", label: "AI Analytics", icon: LineChart, adminOnly: true },
    { id: "/agents", label: "AI Assistant", icon: BotMessageSquare, adminOnly: true },
    { id: "/workforce", label: "AI Workforce", icon: BotMessageSquare, adminOnly: true },
  ]

  const navItems = allNavItems.filter(item => !item.adminOnly || user?.role !== 'Employee')

  const bottomNavItems = [
    { id: "/settings", label: "Settings", icon: Settings },
  ]

  return (
    <div className="w-64 border-r bg-muted/40 h-screen fixed left-0 top-0 flex flex-col">
      <div className="p-6">
        <div className="flex items-center gap-2 font-semibold text-lg tracking-tight text-primary">
          <div className="h-8 w-8 rounded-lg bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold text-xl leading-none">A</span>
          </div>
          AutoCorp
        </div>
      </div>
      
      <div className="flex-1 px-4 py-2 flex flex-col gap-1 overflow-y-auto">
        <div className="text-xs font-medium text-muted-foreground mb-2 px-2 uppercase tracking-wider">Main</div>
        {navItems.map(item => (
          <Link
            key={item.id}
            to={item.id}
            className={cn(
              "flex items-center gap-3 px-3 py-2 rounded-md transition-colors text-sm font-medium",
              location.pathname === item.id 
                ? "bg-primary/10 text-primary" 
                : "text-muted-foreground hover:bg-muted hover:text-foreground"
            )}
          >
            <item.icon className="h-4 w-4" />
            {item.label}
          </Link>
        ))}
      </div>

      <div className="p-4 border-t">
        {bottomNavItems.map(item => (
          <Link
            key={item.id}
            to={item.id}
            className={cn(
              "flex items-center gap-3 px-3 py-2 rounded-md transition-colors text-sm font-medium",
              location.pathname === item.id 
                ? "bg-primary/10 text-primary" 
                : "text-muted-foreground hover:bg-muted hover:text-foreground"
            )}
          >
            <item.icon className="h-4 w-4" />
            {item.label}
          </Link>
        ))}
      </div>
    </div>
  )
}
