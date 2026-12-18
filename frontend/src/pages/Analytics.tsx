import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { Card, CardContent, CardHeader, CardTitle } from '../components/Card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/Table'
import { Badge } from '../components/Badge'

export function Analytics() {
  const { data: bottlenecks, isLoading } = useQuery({
    queryKey: ['bottlenecks'],
    queryFn: () => api.get('/api/ml/bottlenecks').then(res => res.data)
  })

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">AI Analytics</h2>
        <p className="text-muted-foreground">Machine learning predictions and system bottleneck analysis.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>System Bottlenecks</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="py-8 text-center text-muted-foreground">Analyzing system metrics...</div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Department</TableHead>
                    <TableHead>Active Tasks</TableHead>
                    <TableHead>Overdue Tasks</TableHead>
                    <TableHead>Severity Score</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {bottlenecks?.map((b: any) => (
                    <TableRow key={b.department_id}>
                      <TableCell className="font-medium">{b.department_name}</TableCell>
                      <TableCell>{b.active_tasks}</TableCell>
                      <TableCell className="text-red-500 font-medium">{b.overdue_tasks}</TableCell>
                      <TableCell>
                        <Badge variant="destructive">{b.bottleneck_severity_score}</Badge>
                      </TableCell>
                    </TableRow>
                  ))}
                  {(!bottlenecks || bottlenecks.length === 0) && (
                    <TableRow>
                      <TableCell colSpan={4} className="text-center py-6 text-muted-foreground">
                        No bottlenecks detected.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
