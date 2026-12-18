import { useEffect } from 'react'
import { Routes, Route, useNavigate } from 'react-router-dom'
import { Layout } from './components/Layout'
import { LoginPage } from './pages/LoginPage'
import { Register } from './pages/Register'
import { DashboardPage } from './pages/DashboardPage'
import { TasksPage } from './pages/TasksPage'
import { useAuthStore } from './lib/store'
import { api } from './lib/api'

import { KanbanBoard } from './pages/KanbanBoard'
import { Employees } from './pages/EmployeeManagement'
import { Reports } from './pages/Reports'
import { Analytics } from './pages/Analytics'
import { Settings } from './pages/Settings'
import { AIAssistant } from './pages/AIAssistant'

import { AgentsPage } from './pages/AgentsPage'

export default function App() {
  const { token, user, setUser, logout } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    if (token) {
      api.get('/api/users/me')
        .then(res => setUser(res.data))
        .catch(() => logout())
    } else if (window.location.pathname !== '/register') {
      navigate('/login')
    }
  }, [token, navigate, setUser, logout])

  if (!token) {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<Register />} />
        <Route path="*" element={<LoginPage />} />
      </Routes>
    )
  }

  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={user?.role === 'Employee' ? <TasksPage /> : <DashboardPage />} />
        <Route path="tasks" element={<TasksPage />} />
        <Route path="kanban" element={<KanbanBoard />} />
        <Route path="employees" element={<Employees />} />
        <Route path="reports" element={<Reports />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="agents" element={<AIAssistant />} />
        <Route path="workforce" element={<AgentsPage />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  )
}
