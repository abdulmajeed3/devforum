import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Search, Users } from 'lucide-react'
import { usersApi } from '@/lib/api-helpers'
import type { UserOrdering } from '@/types'
import UserCard from '@/components/users/UserCard'
import Skeleton from '@/components/ui/Skeleton'
import Pagination from '@/components/ui/Pagination'
import EmptyState from '@/components/ui/EmptyState'

// Matches the backend's PAGE_SIZE; the users endpoint does not accept page_size.
const PAGE_SIZE = 20

const SORTS: { value: UserOrdering; label: string }[] = [
  { value: '-reputation_score', label: 'Reputation' },
  { value: '-date_joined', label: 'New users' },
  { value: 'username', label: 'Name' },
]

export default function UsersPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [searchInput, setSearchInput] = useState(searchParams.get('search') ?? '')

  const page = parseInt(searchParams.get('page') ?? '1', 10)
  const search = searchParams.get('search') ?? ''
  const ordering = (SORTS.find((s) => s.value === searchParams.get('ordering'))?.value ??
    '-reputation_score') as UserOrdering

  const { data, isLoading } = useQuery({
    queryKey: ['users', { page, search, ordering }],
    queryFn: () => usersApi.list({ page, search: search || undefined, ordering }),
  })

  const setParam = (key: string, value: string) => {
    const p = new URLSearchParams(searchParams)
    if (value) p.set(key, value)
    else p.delete(key)
    p.delete('page')
    setSearchParams(p)
  }

  const totalPages = data ? Math.ceil(data.count / PAGE_SIZE) : 1
  // Rank only makes sense for the unfiltered reputation leaderboard.
  const showRank = ordering === '-reputation_score' && !search

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Users</h1>
        <p className="text-sm text-gray-500 mt-1">
          Members of the community, ranked by the reputation they have earned.
        </p>
      </div>

      <div className="flex items-center justify-between gap-4 flex-wrap">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            setParam('search', searchInput.trim())
          }}
          className="relative w-full max-w-sm"
        >
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="search"
            placeholder="Search users…"
            aria-label="Search users"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="w-full pl-9 pr-4 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </form>

        <div className="flex rounded-md border border-gray-300 overflow-hidden" role="group" aria-label="Sort users">
          {SORTS.map((s) => (
            <button
              key={s.value}
              onClick={() => setParam('ordering', s.value === '-reputation_score' ? '' : s.value)}
              aria-pressed={ordering === s.value}
              className={`px-3 py-1.5 text-sm transition-colors ${
                ordering === s.value ? 'bg-blue-50 text-blue-700 font-medium' : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-20 rounded-lg" />
          ))}
        </div>
      ) : !data?.results.length ? (
        <EmptyState
          icon={<Users className="h-12 w-12" />}
          title="No users found"
          description={search ? `No users match "${search}"` : 'Nobody has joined yet.'}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.results.map((user, i) => (
              <UserCard
                key={user.id}
                user={user}
                rank={showRank ? (page - 1) * PAGE_SIZE + i + 1 : undefined}
              />
            ))}
          </div>
          {totalPages > 1 && (
            <Pagination
              page={page}
              totalPages={totalPages}
              onPageChange={(p) => {
                const params = new URLSearchParams(searchParams)
                params.set('page', String(p))
                setSearchParams(params)
                window.scrollTo(0, 0)
              }}
            />
          )}
        </>
      )}
    </div>
  )
}
