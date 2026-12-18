import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/Card'
import { Button } from '../components/Button'
import { FileText, Download, Loader2 } from 'lucide-react'
import { api } from '../lib/api'

export function Reports() {
  const [loading, setLoading] = useState<Record<string, boolean>>({})

  const handleDownload = async (reportType: string) => {
    try {
      setLoading(prev => ({ ...prev, [reportType]: true }))
      const response = await api.get(`/api/reports/pdf/${reportType}`, {
        responseType: 'blob'
      })
      
      const blob = new Blob([response.data], { type: 'application/pdf' })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `${reportType}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (error) {
      console.error('Failed to generate PDF:', error)
      alert('Failed to generate PDF report. Please try again.')
    } finally {
      setLoading(prev => ({ ...prev, [reportType]: false }))
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Reports & Export</h2>
        <p className="text-muted-foreground">Generate comprehensive PDF summaries of platform activity.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><FileText className="h-5 w-5"/> Weekly Summary</CardTitle>
            <CardDescription>AI-generated overview of all task resolutions this week.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button 
              className="w-full" 
              variant="outline"
              disabled={loading['weekly-summary']}
              onClick={() => handleDownload('weekly-summary')}
            >
              {loading['weekly-summary'] ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin"/>
              ) : (
                <Download className="h-4 w-4 mr-2"/>
              )}
              Generate PDF
            </Button>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><FileText className="h-5 w-5"/> Agent Performance</CardTitle>
            <CardDescription>Metrics on autonomous agent success rates.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button 
              className="w-full" 
              variant="outline"
              disabled={loading['agent-performance']}
              onClick={() => handleDownload('agent-performance')}
            >
              {loading['agent-performance'] ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin"/>
              ) : (
                <Download className="h-4 w-4 mr-2"/>
              )}
              Generate PDF
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><FileText className="h-5 w-5"/> Compliance Audit</CardTitle>
            <CardDescription>Detailed log of SLA breaches and escalations.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button 
              className="w-full" 
              variant="outline"
              disabled={loading['compliance-audit']}
              onClick={() => handleDownload('compliance-audit')}
            >
              {loading['compliance-audit'] ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin"/>
              ) : (
                <Download className="h-4 w-4 mr-2"/>
              )}
              Generate PDF
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
