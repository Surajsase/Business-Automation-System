import { useState } from 'react'
import { Card, CardContent } from '../components/Card'
import { Input } from '../components/Input'
import { Button } from '../components/Button'
import { Send, Bot, User, Mail } from 'lucide-react'
import { api } from '../lib/api'

export function AIAssistant() {
  const [activeTab, setActiveTab] = useState<'chat' | 'email'>('chat')
  const [messages, setMessages] = useState<{role: string, content: string}[]>([
    { role: 'assistant', content: 'Hello! I am your AI workspace assistant. I can help you summarize tasks, triage priority, or execute autonomous workflows. How can I help today?' }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)

  // Email form state
  const [fromEmail, setFromEmail] = useState('client@example.com')
  const [subject, setSubject] = useState('Urgent: Server is down')
  const [body, setBody] = useState('Hello team,\n\nOur database server is unreachable and customers are complaining. Please fix this ASAP!')
  const [emailStatus, setEmailStatus] = useState<{type: 'idle' | 'success' | 'error', msg: string}>({ type: 'idle', msg: '' })

  const handleSendChat = async () => {
    if (!input.trim()) return
    const userMsg = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: userMsg }])
    setLoading(true)

    try {
      const res = await api.post('/api/ai/process_intake', { content: userMsg })
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: res.data.response || `Task identified. Category: ${res.data.category}. Extracted details routed to backend.`
      }])
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error communicating with the backend.' }])
    } finally {
      setLoading(false)
    }
  }

  const handleSendEmail = async () => {
    setLoading(true)
    setEmailStatus({ type: 'idle', msg: '' })
    try {
      const res = await api.post('/api/intake/webhook/gmail', {
        message_id: crypto.randomUUID(),
        from_email: fromEmail,
        to_email: 'support@autocorp.com',
        subject,
        body
      })
      setEmailStatus({ type: 'success', msg: `Successfully processed email! Task created: ${res.data.task_id}` })
    } catch (err: any) {
      setEmailStatus({ type: 'error', msg: err.response?.data?.detail || 'Failed to process email via webhook.' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col space-y-6">
      <div className="flex justify-between items-end">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">AI Intake & Assistant</h2>
          <p className="text-muted-foreground">Interact with agents or simulate inbound communication channels.</p>
        </div>
        <div className="flex bg-muted/50 p-1 rounded-lg">
          <button 
            onClick={() => setActiveTab('chat')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${activeTab === 'chat' ? 'bg-background shadow-sm text-foreground' : 'text-muted-foreground hover:text-foreground'}`}
          >
            <Bot className="inline w-4 h-4 mr-2" />
            AI Chat
          </button>
          <button 
            onClick={() => setActiveTab('email')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${activeTab === 'email' ? 'bg-background shadow-sm text-foreground' : 'text-muted-foreground hover:text-foreground'}`}
          >
            <Mail className="inline w-4 h-4 mr-2" />
            Email Analyzer
          </button>
        </div>
      </div>

      {activeTab === 'chat' ? (
        <Card className="flex-1 flex flex-col overflow-hidden border">
          <CardContent className="flex-1 overflow-y-auto p-4 space-y-4 pt-6">
            {messages.map((msg, i) => (
              <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center shrink-0">
                    <Bot className="h-4 w-4 text-primary" />
                  </div>
                )}
                
                <div className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm ${
                  msg.role === 'user' 
                    ? 'bg-primary text-primary-foreground' 
                    : 'bg-muted'
                }`}>
                  {msg.content}
                </div>

                {msg.role === 'user' && (
                  <div className="w-8 h-8 rounded-full bg-slate-200 dark:bg-slate-800 flex items-center justify-center shrink-0">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="flex gap-3 justify-start">
                <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center shrink-0">
                  <Bot className="h-4 w-4 text-primary" />
                </div>
                <div className="max-w-[75%] rounded-2xl px-4 py-3 text-sm bg-muted flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-slate-400 animate-bounce"></span>
                  <span className="w-2 h-2 rounded-full bg-slate-400 animate-bounce delay-75"></span>
                  <span className="w-2 h-2 rounded-full bg-slate-400 animate-bounce delay-150"></span>
                </div>
              </div>
            )}
          </CardContent>
          <div className="p-4 border-t bg-background">
            <form 
              onSubmit={e => { e.preventDefault(); handleSendChat() }}
              className="flex items-center gap-2"
            >
              <Input 
                value={input}
                onChange={e => setInput(e.target.value)}
                placeholder="Ask the AI agent..." 
                className="flex-1"
                disabled={loading}
              />
              <Button type="submit" disabled={loading} size="icon">
                <Send className="h-4 w-4" />
              </Button>
            </form>
          </div>
        </Card>
      ) : (
        <Card className="flex-1 overflow-auto border">
          <CardContent className="p-6 max-w-2xl mx-auto space-y-6">
            <div className="text-center mb-8">
              <div className="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center mx-auto mb-4">
                <Mail className="h-6 w-6 text-primary" />
              </div>
              <h3 className="text-xl font-semibold">Simulate Incoming Email</h3>
              <p className="text-sm text-muted-foreground mt-1">
                The AI pipeline will parse the email body, extract urgency, assign a task category, and dispatch it to the right employee.
              </p>
            </div>

            <div className="space-y-4">
              <div>
                <label className="text-xs font-semibold uppercase text-muted-foreground mb-1 block">From Email</label>
                <Input value={fromEmail} onChange={e => setFromEmail(e.target.value)} />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-muted-foreground mb-1 block">Subject</label>
                <Input value={subject} onChange={e => setSubject(e.target.value)} />
              </div>
              <div>
                <label className="text-xs font-semibold uppercase text-muted-foreground mb-1 block">Body</label>
                <textarea 
                  className="w-full min-h-[150px] p-3 rounded-md border bg-transparent text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                  value={body}
                  onChange={e => setBody(e.target.value)}
                />
              </div>

              <Button onClick={handleSendEmail} disabled={loading} className="w-full">
                {loading ? 'Processing through AI Pipeline...' : 'Send Simulated Email'}
              </Button>

              {emailStatus.msg && (
                <div className={`p-4 rounded-md text-sm border ${
                  emailStatus.type === 'success' 
                    ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-500' 
                    : 'bg-red-500/10 border-red-500/20 text-red-500'
                }`}>
                  {emailStatus.msg}
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
