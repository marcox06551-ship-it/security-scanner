import ProtectedRoute from '../components/ProtectedRoute'
import DashboardView from '../features/dashboard/DashboardView'

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <DashboardView />
    </ProtectedRoute>
  )
}
