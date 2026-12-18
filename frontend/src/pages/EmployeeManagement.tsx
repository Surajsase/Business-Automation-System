import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import { Card, CardContent, CardHeader, CardTitle } from '../components/Card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/Table'
import { Badge } from '../components/Badge'
import { Button } from '../components/Button'

export function Employees() {
  const queryClient = useQueryClient()

  const { data: employees, isLoading } = useQuery({
    queryKey: ['employees'],
    queryFn: () => api.get('/api/employees/').then(res => res.data)
  })

  const approveMutation = useMutation({
    mutationFn: (id: string) => api.patch(`/api/employees/${id}/approve`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['employees'] })
    }
  })

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Employee Directory</h2>
        <p className="text-muted-foreground">Manage your workforce, view skills, and assign roles.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>All Employees</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="py-8 text-center text-muted-foreground">Loading employees...</div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Department</TableHead>
                    <TableHead>Experience</TableHead>
                    <TableHead>Skills</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {employees?.map((emp: any) => (
                    <TableRow key={emp.id}>
                      <TableCell className="font-medium">{emp.first_name} {emp.last_name}</TableCell>
                      <TableCell>{emp.email}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className="font-normal bg-slate-900/50">
                          {emp.department_name || emp.job_title || "Unassigned"}
                        </Badge>
                      </TableCell>
                      <TableCell>{emp.experience_years} years</TableCell>
                      <TableCell>
                        <div className="flex gap-1 flex-wrap">
                          {emp.skills ? emp.skills.split(',').map((skill: string) => (
                            <Badge key={skill} variant="secondary" className="text-[10px]">{skill.trim()}</Badge>
                          )) : <span className="text-muted-foreground text-xs">No skills</span>}
                        </div>
                      </TableCell>
                      <TableCell>
                        {emp.is_active ? (
                          <Badge className="bg-emerald-500/10 text-emerald-500 hover:bg-emerald-500/20">Active</Badge>
                        ) : (
                          <Badge variant="outline" className="text-amber-500 border-amber-500/50">Pending Approval</Badge>
                        )}
                      </TableCell>
                      <TableCell className="text-right">
                        {!emp.is_active && (
                          <Button 
                            size="sm" 
                            onClick={() => approveMutation.mutate(emp.id)}
                            disabled={approveMutation.isPending}
                          >
                            Approve
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                  {(!employees || employees.length === 0) && (
                    <TableRow>
                      <TableCell colSpan={7} className="text-center py-6 text-muted-foreground">
                        No employees found.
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
