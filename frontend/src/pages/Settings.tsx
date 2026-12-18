import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/Card'
import { Label } from '../components/Label'
import { Input } from '../components/Input'
import { Button } from '../components/Button'
import { useAuthStore } from '../lib/store'

export function Settings() {
  const { user } = useAuthStore()

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Settings</h2>
        <p className="text-muted-foreground">Manage your account settings and preferences.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile Information</CardTitle>
          <CardDescription>Update your account details here.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input id="email" value={user?.email || ''} disabled />
            <p className="text-[0.8rem] text-muted-foreground">Your email is managed by your IT administrator.</p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="firstName">First Name</Label>
              <Input id="firstName" defaultValue={user?.first_name || ''} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="lastName">Last Name</Label>
              <Input id="lastName" defaultValue={user?.last_name || ''} />
            </div>
          </div>
          <Button>Save Changes</Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>System Preferences</CardTitle>
          <CardDescription>Configure automation limits and notification rules.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>Daily Agent Execution Limit</Label>
            <Input type="number" defaultValue="500" />
          </div>
          <Button variant="outline">Update Limits</Button>
        </CardContent>
      </Card>
    </div>
  )
}
