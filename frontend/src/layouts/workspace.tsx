import { useState, type ReactNode } from 'react'
import { Link } from '@tanstack/react-router'
import { ArrowLeft } from 'lucide-react'
import { Button } from '../components/ui/button'

export function Workspace({
  title,
  sections,
}: {
  title: string
  sections: Record<string, ReactNode>
}) {
  const [current, activate] = useState(Object.keys(sections)[0])
  return (
    <>
      <Link to="/profile" className="link mb-4 text-sm">
        <ArrowLeft className="size-4" />
        Профиль
      </Link>
      <h1 className="title mb-6">{title}</h1>
      <div
        aria-label="Разделы кабинета"
        className="scroller mb-7 flex gap-2 border-b border-line pb-4"
      >
        {Object.keys(sections).map((name) => (
          <Button
            key={name}
            onClick={() => activate(name)}
            variant={name === current ? 'primary' : 'muted'}
            aria-pressed={name === current}
          >
            {name}
          </Button>
        ))}
      </div>
      {sections[current]}
    </>
  )
}
