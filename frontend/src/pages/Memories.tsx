import { useState, useEffect } from 'react'
import { memoriesApi } from '../api/memories'

const LEVELS = [
  { value: null, label: '全部' },
  { value: 0, label: '瞬时记忆' },
  { value: 1, label: '短期记忆' },
  { value: 2, label: '长期记忆' },
  { value: 3, label: '核心记忆' },
]

export default function Memories() {
  const [memories, setMemories] = useState<any[]>([])
  const [level, setLevel] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const fetchMemories = async () => {
    setLoading(true)
    try {
      const res = await memoriesApi.getAll(level ?? undefined)
      setMemories(res.data.items || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchMemories()
  }, [level])

  const handleSearch = async () => {
    if (!searchQuery) return fetchMemories()
    setLoading(true)
    try {
      const res = await memoriesApi.search(searchQuery, level ?? undefined)
      setMemories(res.data)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('确定删除?')) return
    await memoriesApi.delete(id)
    fetchMemories()
  }

  const levelColors = ['bg-yellow-100', 'bg-blue-100', 'bg-green-100', 'bg-purple-100']
  const levelNames = ['瞬时', '短期', '长期', '核心']

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-3xl font-bold mb-6">记忆管理</h1>

        {/* 搜索和筛选 */}
        <div className="mb-6 flex gap-4">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="搜索记忆..."
            className="flex-1 p-2 border rounded"
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          />
          <button onClick={handleSearch} className="px-4 py-2 bg-blue-600 text-white rounded">
            搜索
          </button>
        </div>

        {/* 层级筛选 */}
        <div className="flex gap-2 mb-6">
          {LEVELS.map((l) => (
            <button
              key={l.value ?? 'all'}
              onClick={() => setLevel(l.value)}
              className={`px-4 py-2 rounded ${
                level === l.value ? 'bg-blue-600 text-white' : 'bg-gray-200'
              }`}
            >
              {l.label}
            </button>
          ))}
        </div>

        {/* 记忆列表 */}
        {loading ? (
          <div className="text-center py-8">加载中...</div>
        ) : (
          <div className="grid gap-4">
            {memories.map((memory) => (
              <div key={memory.id} className={`p-4 rounded-lg ${levelColors[memory.level]}`}>
                <div className="flex justify-between items-start mb-2">
                  <span className="font-medium">{levelNames[memory.level]}记忆</span>
                  <span className="text-sm text-gray-500">
                    重要性: {memory.importance?.toFixed(2)}
                  </span>
                </div>
                {memory.summary && (
                  <h3 className="font-medium mb-2">{memory.summary}</h3>
                )}
                <p className="text-gray-700 mb-2">{memory.content}</p>
                <div className="flex justify-end gap-2">
                  <button
                    onClick={() => handleDelete(memory.id)}
                    className="px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded"
                  >
                    删除
                  </button>
                </div>
              </div>
            ))}
            {memories.length === 0 && (
              <div className="text-center py-8 text-gray-500">暂无记忆</div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
