import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import ForgotPassword from './pages/ForgotPassword.jsx'
import DoctorDashboard from './pages/DoctorDashboard.jsx'
import AdminDashboard from './pages/AdminDashboard.jsx'
import PatientDatabase from './pages/PatientDatabase.jsx'
import Invitations from './pages/Invitations.jsx'

// Temporary placeholder for pages still in development
function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="min-h-screen bg-bg-canvas flex items-center justify-center">
      <h1 className="text-4xl font-bold text-primary">{title} (Work in Progress)</h1>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />

        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />

        <Route path="/doctor-dashboard" element={<DoctorDashboard />} />
        <Route path="/admin-dashboard" element={<AdminDashboard />} />
        <Route path="/patients" element={<PatientDatabase />} />
        <Route path="/invitations" element={<Invitations />} />

        {/* Still in development */}
        <Route path="/doctors" element={<PlaceholderPage title="Doctors Directory" />} />
        <Route path="/system-settings" element={<PlaceholderPage title="System Settings" />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App