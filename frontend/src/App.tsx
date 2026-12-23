import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import SignupPage from './pages/SignupPage'
import DashboardPage from './pages/DashboardPage'
import ScanResultPage from './pages/ScanResultPage'
import HistoryPage from './pages/HistoryPage'
import EducationPage from './pages/EducationPage'
import ProfilePage from './pages/ProfilePage'

/** Router basename mirrors Vite's `base` (e.g. /security-scanner on GitHub Pages, / in dev). */
const routerBasename = import.meta.env.BASE_URL.replace(/\/$/, '') || '/'

/** Route guard for pages that require a signed-in user. */
function Authenticated({ children }: { children: React.ReactNode }) {
  return <ProtectedRoute>{children}</ProtectedRoute>
}

export default function App() {
  return (
    <BrowserRouter basename={routerBasename}>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<LandingPage />} />
            <Route path="login" element={<LoginPage />} />
            <Route path="signup" element={<SignupPage />} />
            <Route path="dashboard" element={<Authenticated><DashboardPage /></Authenticated>} />
            <Route path="scan" element={<ScanResultPage />} />
            <Route path="scan/:id" element={<ScanResultPage />} />
            <Route path="history" element={<Authenticated><HistoryPage /></Authenticated>} />
            <Route path="education" element={<Authenticated><EducationPage /></Authenticated>} />
            <Route path="profile" element={<Authenticated><ProfilePage /></Authenticated>} />
            <Route path="*" element={<LandingPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
