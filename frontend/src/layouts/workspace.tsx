import type { ReactNode } from 'react'
import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { ArrowLeft } from 'lucide-react'
import { Button } from '../components/ui/button'

interface Section {
  id: string
  label: string
  content: ReactNode
}

export function parseSection(raw: Record<string, unknown>): { section?: string } {
  return typeof raw.section === 'string' ? { section: raw.section } : {}
}

export function Workspace({ title, sections }: { title: string; sections: Section[] }) {
  const { section } = useSearch({ strict: false })
  const navigate = useNavigate()
  const current = sections.find((item) => item.id === section) ?? sections[0]

  return (
    <>
      <Link to="/profile" className="link mb-4 text-sm">
        <ArrowLeft className="size-4" />
        Профиль
      </Link>
      <h1 className="title mb-5">{title}</h1>
      <div
        role="group"
        aria-label="Разделы кабинета"
        className="mb-5 grid grid-cols-6 gap-2 border-b border-line pb-4 sm:mb-7 sm:flex sm:flex-wrap"
      >
        {sections.map(({ id, label }, index) => (
          <Button
            key={id}
            className={index < 2 ? 'col-span-3 px-2 sm:px-4' : 'col-span-2 px-2 sm:px-4'}
            onClick={() =>
              navigate({ to: '.', search: () => ({ section: id }), resetScroll: false })
            }
            variant={id === current.id ? 'primary' : 'muted'}
            aria-pressed={id === current.id}
          >
            {label}
          </Button>
        ))}
      </div>
      {current.content}
    </>
  )
}
