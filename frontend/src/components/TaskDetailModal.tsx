import { useState, useEffect } from 'react'
import { X, Bot, User, CheckCircle2, AlertTriangle, Cpu, Loader2, ArrowRight } from 'lucide-react'
import { Badge } from './Badge'
import { format } from 'date-fns'
import { api } from '../lib/api'

interface TaskDetailModalProps {
  task: any
  onClose: () => void
  onStatusChange?: (status: string) => void
  isAdmin?: boolean
}

export function TaskDetailModal({ task, onClose, onStatusChange, isAdmin = false }: TaskDetailModalProps) {
  const [activeTab, setActiveTab] = useState<'details' | 'ai' | 'workforce'>('details')
  const [executionRecord, setExecutionRecord] = useState<any>(null)
  const [loadingRecord, setLoadingRecord] = useState(false)
  const [revisionFeedback, setRevisionFeedback] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (activeTab === 'workforce' && task?.id) {
      fetchExecutionRecord()
    }
  }, [activeTab, task?.id])

  const fetchExecutionRecord = async () => {
    try {
      setLoadingRecord(true)
      const res = await api.get(`/api/workforce/execution/${task.id}`)
      setExecutionRecord(res.data)
    } catch (e) {
      setExecutionRecord(null)
    } finally {
      setLoadingRecord(false)
    }
  }

  const handleApprove = async () => {
    try {
      setSubmitting(true)
      await api.post(`/api/workforce/approve/${task.id}`)
      alert("Proposal approved! Task has been completed.")
      if (onStatusChange) onStatusChange('COMPLETED')
      onClose()
    } catch (error: any) {
      alert("Approval failed: " + (error.response?.data?.detail || error.message))
    } finally {
      setSubmitting(false)
    }
  }

  const handleReject = async () => {
    if (!revisionFeedback.trim()) {
      alert("Please enter feedback for the agent to revise their work.")
      return
    }
    try {
      setSubmitting(true)
      await api.post(`/api/workforce/reject/${task.id}`, { feedback: revisionFeedback })
      alert("Feedback submitted. AI agent is revising the task.")
      setRevisionFeedback('')
      fetchExecutionRecord()
    } catch (error: any) {
      alert("Revision submission failed: " + (error.response?.data?.detail || error.message))
    } finally {
      setSubmitting(false)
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
      case 'PENDING_APPROVAL': return 'bg-yellow-500 hover:bg-yellow-600 text-black'
      default: return 'bg-slate-400 hover:bg-slate-500'
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
      <div className="bg-background border rounded-xl shadow-2xl w-full max-w-2xl overflow-hidden flex flex-col max-h-[90vh]">
        
        {/* Header */}
        <div className="flex items-start justify-between p-6 border-b bg-muted/10">
          <div>
            <h2 className="text-xl font-bold mb-2">{task.title}</h2>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <span>ID: {task.id.slice(0, 8)}</span>
              <span>•</span>
              <span>Created: {format(new Date(task.created_at), 'MMM dd, yyyy')}</span>
            </div>
          </div>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Admin Tabs */}
        {isAdmin && (
          <div className="flex border-b px-6 bg-muted/5 overflow-x-auto">
            <button
              onClick={() => setActiveTab('details')}
              className={`py-3 px-4 text-sm font-medium border-b-2 flex items-center gap-2 transition-colors whitespace-nowrap ${
                activeTab === 'details' ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
              }`}
            >
              <User className="h-4 w-4" />
              Task Details
            </button>
            <button
              onClick={() => setActiveTab('ai')}
              className={`py-3 px-4 text-sm font-medium border-b-2 flex items-center gap-2 transition-colors whitespace-nowrap ${
                activeTab === 'ai' ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
              }`}
            >
              <Bot className="h-4 w-4" />
              AI Verification
            </button>
            <button
              onClick={() => setActiveTab('workforce')}
              className={`py-3 px-4 text-sm font-medium border-b-2 flex items-center gap-2 transition-colors whitespace-nowrap ${
                activeTab === 'workforce' ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
              }`}
            >
              <Cpu className="h-4 w-4" />
              AI Digital Workforce
            </button>
          </div>
        )}

        {/* Content */}
        <div className="p-6 overflow-y-auto flex-1 space-y-6 bg-background">
          {activeTab === 'details' && (
            <>
              <div className="flex flex-wrap gap-2">
                <Badge className={getStatusColor(task.status)}>
                  Status: {task.status.replace('_', ' ')}
                </Badge>
                <Badge className={getPriorityColor(task.priority)}>
                  Priority: {task.priority}
                </Badge>
                {task.due_date && (
                  <Badge variant="outline">
                    Due: {format(new Date(task.due_date), 'MMM dd, yyyy')}
                  </Badge>
                )}
              </div>

              <div>
                <h3 className="font-semibold mb-2">Description</h3>
                <div className="text-sm bg-muted/30 border p-4 rounded-md whitespace-pre-wrap leading-relaxed">
                  {task.description || 'No description provided.'}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="bg-muted/20 border p-4 rounded-md">
                  <h3 className="font-semibold mb-2 text-sm text-muted-foreground uppercase tracking-wider">Assigned Employee</h3>
                  {task.assigned_employee ? (
                    <div className="text-sm font-medium">
                      {task.assigned_employee.first_name} {task.assigned_employee.last_name}
                      <span className="block text-xs text-muted-foreground mt-0.5">{task.assigned_employee.job_title}</span>
                    </div>
                  ) : (
                    <div className="text-sm text-muted-foreground flex items-center gap-2">
                      <AlertTriangle className="h-4 w-4 text-yellow-500" /> Unassigned
                    </div>
                  )}
                </div>

                <div className="bg-muted/20 border p-4 rounded-md">
                  <h3 className="font-semibold mb-2 text-sm text-muted-foreground uppercase tracking-wider">Source Channel</h3>
                  <div className="text-sm font-medium">
                    {task.source_channel || 'Manual'}
                  </div>
                </div>
              </div>
            </>
          )}

          {activeTab === 'ai' && (
            <div className="space-y-6">
              <div className="bg-primary/5 border border-primary/20 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-4">
                  <Bot className="h-5 w-5 text-primary" />
                  <h3 className="font-semibold text-primary">LLM Extraction Results</h3>
                </div>
                {task.ai_extraction ? (
                  <div className="grid grid-cols-2 gap-x-6 gap-y-4 text-sm">
                    <div>
                      <span className="block text-muted-foreground text-xs mb-1">Target Department</span>
                      <span className="font-medium">{task.ai_extraction.department || 'N/A'}</span>
                    </div>
                    <div>
                      <span className="block text-muted-foreground text-xs mb-1">Confidence Score</span>
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-24 bg-muted rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-primary" 
                            style={{ width: `${(task.ai_extraction.confidence_score || 0) * 100}%` }}
                          />
                        </div>
                        <span className="font-medium">{(task.ai_extraction.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                    </div>
                    <div>
                      <span className="block text-muted-foreground text-xs mb-1">Required Skills</span>
                      <span className="font-medium">{task.ai_extraction.required_skills || 'None'}</span>
                    </div>
                    <div>
                      <span className="block text-muted-foreground text-xs mb-1">Estimated Effort</span>
                      <span className="font-medium">{task.ai_extraction.estimated_effort || 'N/A'}</span>
                    </div>
                    <div className="col-span-2">
                      <span className="block text-muted-foreground text-xs mb-1">Stakeholders</span>
                      <span className="font-medium">{task.ai_extraction.stakeholders || 'None'}</span>
                    </div>
                  </div>
                ) : (
                  <div className="text-sm text-muted-foreground">No AI extraction data available for this task.</div>
                )}
              </div>

              <div className="bg-muted/20 border rounded-lg p-4">
                <div className="flex items-center gap-2 mb-4">
                  <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                  <h3 className="font-semibold">Assignment Engine Matrix</h3>
                </div>
                {task.assignment_log ? (
                  <div className="text-sm space-y-3">
                    <div className="flex justify-between items-center pb-2 border-b">
                      <span className="text-muted-foreground">Final Match Score</span>
                      <Badge className="bg-emerald-500/10 text-emerald-500 hover:bg-emerald-500/20 shadow-none border-0">
                        {task.assignment_log.score.toFixed(2)} Points
                      </Badge>
                    </div>
                    <div>
                      <span className="block font-medium mb-2">Score Breakdown:</span>
                      {task.assignment_log.breakdown && Object.keys(task.assignment_log.breakdown).length > 0 ? (
                        <ul className="space-y-2">
                          {Object.entries(task.assignment_log.breakdown).map(([key, val]) => (
                            <li key={key} className="flex justify-between items-center text-muted-foreground bg-muted/30 px-3 py-1.5 rounded">
                              <span className="capitalize">{key.replace('_', ' ')}</span>
                              <span className="font-mono text-foreground">+{val as number}</span>
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <div className="text-muted-foreground italic">No breakdown matrix provided by engine.</div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="text-sm text-muted-foreground">No automated assignment logs available.</div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'workforce' && (
            <div className="space-y-6">
              {loadingRecord ? (
                <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
                  <Loader2 className="h-8 w-8 animate-spin mb-4" />
                  <span>Loading agent execution record...</span>
                </div>
              ) : !executionRecord ? (
                <div className="flex flex-col items-center justify-center py-12 text-muted-foreground border border-dashed rounded-lg bg-muted/5">
                  <Cpu className="h-10 w-10 text-muted-foreground/50 mb-4" />
                  <span className="font-medium">No Digital Worker has run for this task.</span>
                  <p className="text-xs text-muted-foreground/80 mt-1">AI automation is only supported for Support, Legal, and Operations departments.</p>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Agent Card Banner */}
                  <div className="bg-slate-900 text-slate-100 border rounded-lg p-5 flex items-start gap-4">
                    <div className="bg-primary/20 p-2.5 rounded-lg border border-primary/30">
                      <Cpu className="h-6 w-6 text-primary" />
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-2 flex-wrap mb-1">
                        <span className="font-bold text-lg text-white">{executionRecord.worker_name}</span>
                        <Badge className="bg-emerald-500/20 text-emerald-300 border-emerald-500/40">Active Worker</Badge>
                      </div>
                      <p className="text-sm text-slate-400">Assigned autonomously to fulfill tasks within the <strong>{task.ai_extraction?.department}</strong> department.</p>
                      
                      <div className="flex gap-4 mt-3 text-xs text-slate-400 border-t border-slate-800 pt-3">
                        <div>
                          <span className="text-slate-500">Execution Status: </span>
                          <span className="font-semibold text-slate-200">{executionRecord.status}</span>
                        </div>
                        <div>
                          <span className="text-slate-500">Retry Index: </span>
                          <span className="font-mono text-slate-200">{executionRecord.retry_count}</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Proposed Output Draft */}
                  {executionRecord.status === 'PENDING_APPROVAL' && (
                    <div className="bg-yellow-500/5 border border-yellow-500/30 rounded-lg p-5 space-y-4">
                      <div className="flex items-center gap-2 text-yellow-600 dark:text-yellow-500">
                        <Bot className="h-5 w-5" />
                        <h4 className="font-bold">Proposed Solution (Pending Approval)</h4>
                      </div>
                      
                      {executionRecord.proposed_output?.summary && (
                        <div>
                          <span className="text-xs text-muted-foreground uppercase font-bold tracking-wider">Agent Summary</span>
                          <p className="text-sm bg-muted/20 border p-3 rounded mt-1 text-foreground leading-relaxed">{executionRecord.proposed_output.summary}</p>
                        </div>
                      )}

                      {executionRecord.proposed_output?.draft_output && (
                        <div>
                          <span className="text-xs text-muted-foreground uppercase font-bold tracking-wider">Draft Output</span>
                          <pre className="text-sm bg-muted/40 border p-4 rounded mt-1 font-sans whitespace-pre-wrap text-foreground leading-relaxed">{executionRecord.proposed_output.draft_output}</pre>
                        </div>
                      )}

                      {executionRecord.proposed_output?.database_updates && Object.keys(executionRecord.proposed_output.database_updates).length > 0 && (
                        <div>
                          <span className="text-xs text-muted-foreground uppercase font-bold tracking-wider">Proposed System Modifications</span>
                          <div className="grid grid-cols-1 gap-2 mt-1.5">
                            {Object.entries(executionRecord.proposed_output.database_updates).map(([f, v]) => (
                              <div key={f} className="text-xs bg-muted/30 border px-3 py-2 rounded flex justify-between font-mono">
                                <span className="text-muted-foreground">{f}</span>
                                <span className="text-foreground font-semibold">{String(v)}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Approval Panel Form */}
                      <div className="border-t pt-4 mt-2">
                        <span className="text-xs text-muted-foreground uppercase font-bold tracking-wider block mb-2">Supervisor Verdict</span>
                        <div className="flex gap-3">
                          <button
                            onClick={handleApprove}
                            disabled={submitting}
                            className="flex-1 bg-emerald-500 text-white font-medium px-4 py-2.5 rounded-md hover:bg-emerald-600 disabled:opacity-50 text-sm transition-colors shadow-sm flex items-center justify-center gap-2"
                          >
                            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                            Approve & Execute Task
                          </button>
                        </div>

                        <div className="mt-4 space-y-2">
                          <textarea
                            value={revisionFeedback}
                            onChange={(e) => setRevisionFeedback(e.target.value)}
                            placeholder="Provide feedback for the agent to revise their draft (e.g. 'Fix spelling mistake', 'Check user invoice amount')."
                            className="w-full text-sm border bg-background text-foreground p-3 rounded-md focus:outline-none focus:ring-1 focus:ring-primary min-h-[80px]"
                          />
                          <button
                            onClick={handleReject}
                            disabled={submitting}
                            className="w-full bg-destructive text-destructive-foreground font-medium px-4 py-2 rounded-md hover:bg-destructive/90 disabled:opacity-50 text-sm transition-colors shadow-sm flex items-center justify-center gap-2"
                          >
                            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                            Request Revision from Agent
                          </button>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Failure Panel */}
                  {executionRecord.status === 'FAILED' && (
                    <div className="bg-red-500/5 border border-red-500/30 rounded-lg p-5 space-y-4">
                      <div className="flex items-center gap-2 text-red-600 dark:text-red-500">
                        <AlertTriangle className="h-5 w-5" />
                        <h4 className="font-bold">Agent Workflow Failed</h4>
                      </div>
                      
                      {executionRecord.proposed_output?.summary && (
                        <div>
                          <span className="text-xs text-red-500 uppercase font-bold tracking-wider">Error Details</span>
                          <p className="text-sm bg-red-500/10 border border-red-500/20 p-3 rounded mt-1 text-red-600 dark:text-red-400 leading-relaxed font-mono">
                            {executionRecord.proposed_output.summary}
                          </p>
                        </div>
                      )}

                      <div className="border-t border-red-500/20 pt-4 mt-2">
                        <button
                          onClick={async () => {
                            try {
                              setSubmitting(true);
                              await api.post(`/api/multi-agent/run/${task.id}`, {});
                              alert('Agent workflow restarted! Refresh the execution status in a few seconds.');
                              fetchExecutionRecord();
                            } catch (error: any) {
                              alert("Retry failed: " + (error.response?.data?.detail || error.message));
                            } finally {
                              setSubmitting(false);
                            }
                          }}
                          disabled={submitting}
                          className="w-full bg-red-500 text-white font-medium px-4 py-2.5 rounded-md hover:bg-red-600 disabled:opacity-50 text-sm transition-colors shadow-sm flex items-center justify-center gap-2"
                        >
                          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                          Retry Agent Workflow
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Agent execution path timeline */}
                  <div className="space-y-4">
                    <h4 className="font-bold text-sm tracking-wide text-muted-foreground uppercase">Agent Steps Log</h4>
                    <div className="border-l-2 border-border pl-4 ml-2 space-y-6">
                      {executionRecord.work_log && executionRecord.work_log.map((step: any, idx: number) => (
                        <div key={idx} className="relative">
                          <div className="absolute -left-[25px] top-1 bg-background border-2 border-primary rounded-full p-1 h-4 w-4 flex items-center justify-center" />
                          <div className="space-y-1">
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-semibold text-primary uppercase">Step {step.step}</span>
                              {step.action && <Badge variant="outline" className="text-[10px] py-0">{step.action}</Badge>}
                            </div>
                            {step.thought && <p className="text-sm font-medium text-foreground">{step.thought}</p>}
                            {step.arguments && (
                              <pre className="text-xs bg-muted/40 border p-2 rounded text-muted-foreground overflow-x-auto max-w-full font-mono">{JSON.stringify(step.arguments, null, 2)}</pre>
                            )}
                            {step.result && (
                              <div className="bg-muted/15 border border-dashed rounded p-3 text-xs font-mono text-muted-foreground/90 overflow-x-auto max-w-full whitespace-pre-wrap leading-relaxed max-h-[150px] overflow-y-auto">
                                <span className="block text-[10px] uppercase font-bold tracking-wider text-slate-500 mb-1">Tool Output</span>
                                {step.result}
                              </div>
                            )}
                            {step.error && (
                              <div className="bg-red-500/10 border border-red-500/30 text-red-500 rounded p-3 text-xs leading-relaxed">
                                {step.error}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t bg-muted/10 flex justify-between items-center">
          <div className="flex gap-2">
            {onStatusChange && task.status !== 'COMPLETED' && task.status !== 'FAILED' && task.status !== 'PENDING_APPROVAL' && (
              <>
                <button 
                  onClick={() => onStatusChange('COMPLETED')}
                  className="px-4 py-2 bg-emerald-500 text-white text-sm font-medium rounded-md hover:bg-emerald-600 transition-colors shadow-sm"
                >
                  Mark Completed
                </button>
                <button 
                  onClick={() => onStatusChange('FAILED')}
                  className="px-4 py-2 bg-red-500 text-white text-sm font-medium rounded-md hover:bg-red-600 transition-colors shadow-sm"
                >
                  Mark Failed
                </button>
              </>
            )}
          </div>
          <button onClick={onClose} className="px-4 py-2 bg-secondary text-secondary-foreground text-sm font-medium rounded-md hover:bg-secondary/80 transition-colors border shadow-sm">
            Close
          </button>
        </div>
      </div>
    </div>
  )
}

