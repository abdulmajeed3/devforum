import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import WatchTagButton from '@/components/tags/WatchTagButton'

vi.mock('@/lib/api-helpers', () => ({
  tagsApi: { toggleWatch: vi.fn() },
}))

import { tagsApi } from '@/lib/api-helpers'

function renderButton(isWatched: boolean) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(qc, 'invalidateQueries')
  render(
    <QueryClientProvider client={qc}>
      <WatchTagButton slug="python" isWatched={isWatched} />
    </QueryClientProvider>
  )
  return { invalidate }
}

describe('WatchTagButton', () => {
  beforeEach(() => vi.clearAllMocks())

  it('offers to watch an unwatched tag', () => {
    renderButton(false)
    const button = screen.getByRole('button', { name: /watch tag/i })
    expect(button).toHaveAttribute('aria-pressed', 'false')
  })

  it('offers to unwatch a watched tag', () => {
    renderButton(true)
    expect(screen.getByRole('button', { name: /unwatch/i })).toHaveAttribute('aria-pressed', 'true')
  })

  it('toggles the watch and refreshes tag and feed queries', async () => {
    vi.mocked(tagsApi.toggleWatch).mockResolvedValue({ watched: true })
    const { invalidate } = renderButton(false)

    await userEvent.click(screen.getByRole('button', { name: /watch tag/i }))

    await waitFor(() => expect(tagsApi.toggleWatch).toHaveBeenCalledWith('python'))
    await waitFor(() =>
      expect(invalidate).toHaveBeenCalledWith({ queryKey: ['questions', 'watched'] })
    )
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['tag', 'python'] })
  })
})
