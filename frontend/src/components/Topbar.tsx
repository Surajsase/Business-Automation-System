import { Bell, Search, Moon, Sun, LogOut, User } from "lucide-react"
import { Button } from "./Button"

interface TopbarProps {
  title: string
  darkMode: boolean
  onToggleDark: () => void
  userEmail?: string
  onLogout?: () => void
}

export function Topbar({ title, darkMode, onToggleDark, userEmail, onLogout }: TopbarProps) {
  return (
    <header className="sticky top-0 z-40 flex h-16 items-center gap-4 border-b bg-background/95 backdrop-blur px-6">
      <div className="flex-1">
        <h1 className="text-lg font-semibold">{title}</h1>
      </div>

      {/* Search */}
      <div className="relative hidden md:flex">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <input
          type="text"
          placeholder="Search workflows, tasks..."
          className="h-9 w-72 rounded-md border border-input bg-background pl-9 pr-4 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
        />
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" onClick={onToggleDark}>
          {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>
        <Button variant="ghost" size="icon" className="relative">
          <Bell className="h-4 w-4" />
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-red-500" />
        </Button>

        {userEmail && (
          <div className="flex items-center gap-3 pl-2 border-l ml-2">
            <div className="flex flex-col items-end hidden sm:flex">
              <span className="text-xs font-semibold text-foreground/80">{userEmail}</span>
              <span className="text-[10px] text-muted-foreground">Session Active</span>
            </div>
            <div className="w-8 h-8 rounded-full bg-primary/10 border border-primary/20 flex items-center justify-center">
              <User className="h-4 w-4 text-primary" />
            </div>
            {onLogout && (
              <Button variant="ghost" size="icon" onClick={onLogout} title="Sign Out">
                <LogOut className="h-4 w-4 text-muted-foreground hover:text-destructive transition-colors" />
              </Button>
            )}
          </div>
        )}
      </div>
    </header>
  )
}
