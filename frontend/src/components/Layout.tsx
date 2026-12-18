import { Outlet, useLocation } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'
import { useAppStore, useAuthStore } from '../lib/store'
import { useEffect } from 'react'

const routeTitles: Record<string, string> = {
  '/': 'Dashboard',
  '/tasks': 'Task Board',
  '/kanban': 'Kanban Board',
  '/employees': 'Employee Management',
  '/reports': 'Reports',
  '/analytics': 'AI Analytics',
  '/agents': 'AI Agents',
  '/settings': 'Settings',
}

export function Layout() {
  const { darkMode, setDarkMode } = useAppStore()
  const { user, logout } = useAuthStore()
  const location = useLocation()

  const currentTitle = routeTitles[location.pathname] || 'Dashboard'

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [darkMode])

  return (
    <div className={`min-h-screen bg-background text-foreground ${darkMode ? 'dark' : ''}`}>
      <Sidebar />
      <div className="pl-64 flex flex-col min-h-screen">
        <Topbar
          title={currentTitle}
          darkMode={darkMode}
          onToggleDark={() => setDarkMode(!darkMode)}
          userEmail={user?.email}
          onLogout={logout}
        />
        <main className="flex-1 p-6 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
