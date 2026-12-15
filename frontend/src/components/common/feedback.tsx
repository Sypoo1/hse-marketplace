import type { ReactNode } from 'react'
import { CircleAlert, LoaderCircle, PackageOpen } from 'lucide-react'
import { errorText } from '../../api/client'
import { Button } from '../ui/button'

export function Loading() {
  return (
    <div className="flex items-center justify-center gap-2 py-16 text-muted" role="status">
      <LoaderCircle className="size-6 animate-spin text-brand" />
      Загрузка…
    </div>
  )
}

export function Failure({ error, retry }: { error: unknown; retry?: () => unknown }) {
  if (!error) return null
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center gap-3 rounded-xl bg-rose-50 p-3 text-sm text-rose-800"
    >
      <CircleAlert className="size-5" />
      <p className="min-w-32 flex-1">{errorText(error)}</p>
      {retry && (
        <Button variant="outline" size="sm" onClick={() => retry()}>
          Повторить
        </Button>
      )}
    </div>
  )
}

export function Empty({
  title,
  hint,
  children,
}: {
  title: string
  hint?: string
  children?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center gap-4 py-14 text-center">
      <span className="grid size-16 place-items-center rounded-full bg-tint text-brand">
        <PackageOpen className="size-7" />
      </span>
      <h2 className="subtitle">{title}</h2>
      {hint && <p className="max-w-md text-muted">{hint}</p>}
      {children}
    </div>
  )
}

export function Paging({
  page,
  total,
  size,
  onChange,
}: {
  page: number
  total: number
  size: number
  onChange: (page: number) => void
}) {
  const pages = Math.ceil(total / size)
  if (pages < 2 && page === 1) return null
  return (
    <nav className="mt-8 flex items-center justify-center gap-3" aria-label="Страницы">
      <Button
        variant="muted"
        size="sm"
        disabled={page <= 1}
        onClick={() => onChange(Math.min(pages || 1, page - 1))}
      >
        Назад
      </Button>
      <span className="text-sm">
        {page} из {pages || 1}
      </span>
      <Button variant="muted" size="sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>
        Дальше
      </Button>
    </nav>
  )
}
