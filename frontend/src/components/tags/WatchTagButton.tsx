import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Eye, EyeOff } from 'lucide-react'
import { tagsApi } from '@/lib/api-helpers'
import Button from '@/components/ui/Button'

interface WatchTagButtonProps {
  slug: string
  isWatched: boolean
  size?: 'sm' | 'md'
}

export default function WatchTagButton({ slug, isWatched, size = 'md' }: WatchTagButtonProps) {
  const queryClient = useQueryClient()

  const toggle = useMutation({
    mutationFn: () => tagsApi.toggleWatch(slug),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['tag', slug] })
      void queryClient.invalidateQueries({ queryKey: ['tags'] })
      void queryClient.invalidateQueries({ queryKey: ['questions', 'watched'] })
    },
  })

  return (
    <Button
      variant={isWatched ? 'secondary' : 'primary'}
      size={size}
      onClick={() => toggle.mutate()}
      isLoading={toggle.isPending}
      aria-pressed={isWatched}
    >
      {isWatched ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      {isWatched ? 'Unwatch' : 'Watch tag'}
    </Button>
  )
}
