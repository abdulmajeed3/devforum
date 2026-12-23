import { Link } from 'react-router-dom'
import { MapPin } from 'lucide-react'
import type { UserListItem } from '@/types'
import Avatar from '@/components/ui/Avatar'

interface UserCardProps {
  user: UserListItem
  rank?: number
}

export default function UserCard({ user, rank }: UserCardProps) {
  return (
    <Link
      to={`/users/${user.username}`}
      className="flex items-center gap-3 bg-white border border-gray-200 rounded-lg p-4 hover:border-blue-300 hover:shadow-sm transition-all"
    >
      {rank !== undefined && (
        <span className="w-6 text-sm font-semibold text-gray-400 text-right shrink-0">{rank}</span>
      )}
      <Avatar user={user} size="md" />
      <div className="min-w-0 flex-1">
        <p className="font-medium text-gray-900 truncate">{user.display_name || user.username}</p>
        <p className="text-xs text-gray-500 truncate">@{user.username}</p>
        {user.location && (
          <p className="text-xs text-gray-400 flex items-center gap-1 mt-0.5 truncate">
            <MapPin className="h-3 w-3 shrink-0" />
            {user.location}
          </p>
        )}
      </div>
      <div className="text-right shrink-0">
        <p className="text-sm font-semibold text-gray-900" title="Reputation">
          {user.reputation.toLocaleString()}
        </p>
        <p className="text-xs text-gray-500">
          {user.question_count}q · {user.answer_count}a
        </p>
      </div>
    </Link>
  )
}
