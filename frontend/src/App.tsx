import { BrowserRouter, Routes, Route, Navigate, Link } from 'react-router-dom'
import { useAuthStore } from './stores/auth'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Memories from './pages/Memories'
import Sessions from './pages/Sessions'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { token } = useAuthStore()
  if (!token) return <Navigate to="/login" />
  return <>{children}</>
}

function Layout({ children }: { children: React.ReactNode }) {
  const { logout, user } = useAuthStore()
  return (
    <div>
      <nav className="bg-white shadow mb-4">
        <div className="max-w-6xl mx-auto px-4 py-3 flex justify-between items-center">
          <Link to="/" className="font-bold text-xl">记忆系统</Link>
          <div className="flex gap-4 items-center">
            <Link to="/" className="text-gray-600 hover:text-gray-900">仪表盘</Link>
            <Link to="/memories" className="text-gray-600 hover:text-gray-900">记忆</Link>
            <Link to="/sessions" className="text-gray-600 hover:text-gray-900">会话</Link>
            <span className="text-gray-500">{user?.username}</span>
            <button onClick={logout} className="text-red-600 hover:text-red-700">退出</button>
          </div>
        </div>
      </nav>
      {children}
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/" element={<ProtectedRoute><Layout><Dashboard /></Layout></ProtectedRoute>} />
        <Route path="/memories" element={<ProtectedRoute><Layout><Memories /></Layout></ProtectedRoute>} />
        <Route path="/sessions" element={<ProtectedRoute><Layout><Sessions /></Layout></ProtectedRoute>} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
