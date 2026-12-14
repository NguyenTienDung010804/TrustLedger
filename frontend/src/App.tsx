import { Navigate, Route, Routes } from 'react-router-dom'
import { Guard } from './auth'
import Layout from './components/Layout'
import Landing from './pages/Landing'
import { Login, Register } from './pages/AuthPages'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import Transactions from './pages/Transactions'
import Forecast from './pages/Forecast'
import Health from './pages/Health'
import Trust from './pages/Trust'
import Passport from './pages/Passport'
import Books from './pages/Books'
import Consent from './pages/Consent'
import Assistant from './pages/Assistant'
import { BankHome, BankDetail } from './pages/Bank'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/app" element={<Guard role="hkd"><Layout kind="hkd" /></Guard>}>
        <Route index element={<Dashboard />} />
        <Route path="upload" element={<Upload />} />
        <Route path="transactions" element={<Transactions />} />
        <Route path="forecast" element={<Forecast />} />
        <Route path="health" element={<Health />} />
        <Route path="trust" element={<Trust />} />
        <Route path="passport" element={<Passport />} />
        <Route path="books" element={<Books />} />
        <Route path="consent" element={<Consent />} />
        <Route path="assistant" element={<Assistant />} />
      </Route>
      <Route path="/bank" element={<Guard role="bank"><Layout kind="bank" /></Guard>}>
        <Route index element={<BankHome />} />
        <Route path=":id" element={<BankDetail />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
