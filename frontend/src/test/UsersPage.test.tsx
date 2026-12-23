import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import UsersPage from '@/pages/UsersPage'
import type { UserListItem } from '@/types'

vi.mock('@/lib/api-helpers', () => ({
  usersApi: { list: vi.fn() },
}))

import { usersApi } from '@/lib/api-helpers'

function user(overrides: Partial<UserListItem>): UserListItem {
  return {
    id: 1,
    username: 'alice',
    display_name: 'Alice Chen',
    avatar_url: null,
    location: '',
    date_joined: '2026-01-01T00:00:00Z',
    reputation: 0,
    question_count: 0,
    answer_count: 0,
    ...overrides,
  }
}

function renderPage(path = '/users') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <UsersPage />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe('UsersPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(usersApi.list).mockResolvedValue({
      count: 2,
      next: null,
      previous: null,
      results: [
        user({ id: 1, username: 'alice', display_name: 'Alice Chen', reputation: 1250, location: 'Lahore' }),
        user({ id: 2, username: 'bob', display_name: '', reputation: 40 }),
      ],
    })
  })

  it('requests the reputation leaderboard by default and ranks users', async () => {
    renderPage()

    expect(await screen.findByText('Alice Chen')).toBeInTheDocument()
    expect(usersApi.list).toHaveBeenCalledWith(
      expect.objectContaining({ ordering: '-reputation_score', page: 1 })
    )
    expect(screen.getByText('1,250')).toBeInTheDocument()
    expect(screen.getByText('Lahore')).toBeInTheDocument()
    expect(screen.getByText('1')).toBeInTheDocument()
    expect(screen.getByText('2')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /bob/ })).toHaveAttribute('href', '/users/bob')
  })

  it('switches sort order and hides ranks', async () => {
    renderPage()
    await screen.findByText('Alice Chen')

    await userEvent.click(screen.getByRole('button', { name: 'New users' }))

    await waitFor(() =>
      expect(usersApi.list).toHaveBeenLastCalledWith(
        expect.objectContaining({ ordering: '-date_joined' })
      )
    )
    expect(screen.getByRole('button', { name: 'New users' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.queryByText('1')).not.toBeInTheDocument()
  })

  it('passes the search term to the API', async () => {
    renderPage()
    await screen.findByText('Alice Chen')

    await userEvent.type(screen.getByRole('searchbox', { name: 'Search users' }), 'ali{enter}')

    await waitFor(() =>
      expect(usersApi.list).toHaveBeenLastCalledWith(expect.objectContaining({ search: 'ali' }))
    )
  })

  it('shows an empty state when nobody matches', async () => {
    vi.mocked(usersApi.list).mockResolvedValue({ count: 0, next: null, previous: null, results: [] })
    renderPage('/users?search=zzz')

    expect(await screen.findByText('No users found')).toBeInTheDocument()
    expect(screen.getByText('No users match "zzz"')).toBeInTheDocument()
  })
})
