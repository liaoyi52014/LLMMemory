import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'

export default function Dashboard() {
  const [stats, setStats] = useState({ sessions: 0, memories: 0 })

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [sessionsRes, memoriesRes] = await Promise.all([
          api.get('/sessions'),
          api.get('/memories'),
        ])
        setStats({
          sessions: sessionsRes.data.length || 0,
          memories: memoriesRes.data.total || memoriesRes.data.items.length || 0,
        })
      } catch (e) {
        console.error(e)
      }
    }
    fetchStats()
  }, [])

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-3xl font-bold mb-8">记忆管理系统</h1>

        <div className="grid grid-cols-2 gap-6 mb-8">
          <div className="bg-white p-6 rounded-lg shadow">
            <h3 className="text-gray-500 mb-2">会话数量</h3>
            <p className="text-4xl font-bold">{stats.sessions}</p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow">
            <h3 className="text-gray-500 mb-2">记忆数量</h3>
            <p className="text-4xl font-bold">{stats.memories}</p>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-6">
          <Link
            to="/memories"
            className="block p-6 bg-blue-50 rounded-lg hover:bg-blue-100 transition"
          >
            <h2 className="text-xl font-semibold mb-2">记忆管理</h2>
            <p className="text-gray-600">查看和管理所有记忆</p>
          </Link>
          <Link
            to="/sessions"
            className="block p-6 bg-green-50 rounded-lg hover:bg-green-100 transition"
          >
            <h2 className="text-xl font-semibold mb-2">会话管理</h2>
            <p className="text-gray-600">查看和管理会话</p>
          </Link>
        </div>
      </div>
    </div>
  )
}
