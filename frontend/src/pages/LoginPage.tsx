import { useState } from "react"
import { Button } from "../components/Button"
import { Shield, Mail, Lock, AlertCircle, ArrowRight } from "lucide-react"
import { useAuthStore } from "../lib/store"
import { api } from "../lib/api"
import { useNavigate, Link } from "react-router-dom"
import { useQueryClient } from "@tanstack/react-query"

export function LoginPage() {
  const [email, setEmail] = useState("admin@example.com")
  const [password, setPassword] = useState("password123")
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  
  const setToken = useAuthStore(state => state.setToken)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      const formData = new URLSearchParams()
      formData.append("username", email)
      formData.append("password", password)

      const response = await api.post("/api/auth/login", formData, {
        headers: { "Content-Type": "application/x-www-form-urlencoded" }
      })

      setToken(response.data.access_token)
      queryClient.clear()
      navigate("/")
    } catch (err: any) {
      setError(err.response?.data?.detail || "Invalid login credentials")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="relative min-h-screen flex items-center justify-center bg-slate-950 overflow-hidden font-sans">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_30%_30%,#1e1b4b,transparent_45%)]" />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_70%_70%,#09333f,transparent_45%)]" />
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#0f172a_1px,transparent_1px),linear-gradient(to_bottom,#0f172a_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_50%,#000_70%,transparent_100%)]" />

      <div className="relative w-full max-w-md p-8 bg-slate-900/60 backdrop-blur-xl border border-slate-800 rounded-2xl shadow-2xl">
        <div className="flex flex-col items-center mb-8">
          <div className="w-12 h-12 rounded-xl bg-primary/20 border border-primary flex items-center justify-center mb-4 shadow-[0_0_15px_rgba(59,130,246,0.3)]">
            <Shield className="h-6 w-6 text-primary" />
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Platform Sign In</h2>
          <p className="text-sm text-slate-400 mt-1">Autonomous Business Process Automation</p>
        </div>

        {error && (
          <div className="flex items-center gap-2 p-3.5 mb-6 text-sm text-red-400 bg-red-950/40 border border-red-900/50 rounded-lg">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="name@company.com"
                className="w-full h-10 bg-slate-950/50 border border-slate-800 focus:border-primary focus:ring-1 focus:ring-primary rounded-lg pl-10 pr-4 text-sm text-white placeholder:text-slate-500 outline-none transition-all"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
              <input
                type="password"
                required
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full h-10 bg-slate-950/50 border border-slate-800 focus:border-primary focus:ring-1 focus:ring-primary rounded-lg pl-10 pr-4 text-sm text-white placeholder:text-slate-500 outline-none transition-all"
              />
            </div>
          </div>

          <Button type="submit" disabled={loading} className="w-full justify-center h-10 mt-2 font-medium">
            {loading ? "Verifying..." : "Continue"} <ArrowRight className="ml-2 h-4 w-4" />
          </Button>
        </form>

        <div className="mt-6 text-center text-sm text-slate-400">
          New employee?{' '}
          <Link to="/register" className="text-primary hover:underline font-medium">
            Create an account
          </Link>
        </div>

        <div className="mt-8 p-4 bg-slate-950/40 border border-slate-800/60 rounded-xl text-xs text-slate-400 space-y-2">
          <span className="font-semibold text-slate-300 block">Demo Accounts Available:</span>
          <div className="flex justify-between">
            <span>Admin: <strong className="text-slate-200">admin@example.com</strong></span>
            <span>Pass: <strong className="text-slate-200">password123</strong></span>
          </div>
          <div className="flex justify-between">
            <span>Employee: <strong className="text-slate-200">employee@example.com</strong></span>
            <span>Pass: <strong className="text-slate-200">password123</strong></span>
          </div>
        </div>
      </div>
    </div>
  )
}
