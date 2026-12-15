import { type ComponentProps, type ReactNode } from 'react'
import { ApiError } from '../../api/client'
import { cn } from './button'

export function Field({
  label,
  error,
  hint,
  className,
  ...props
}: ComponentProps<'input'> & { label: string; error?: unknown; hint?: ReactNode }) {
  const invalid = error instanceof ApiError && error.fields.includes(props.name ?? '')
  return (
    <label className={cn('grid min-w-0 gap-1.5 text-sm font-bold', className)}>
      {label}
      <input required className="input" aria-invalid={invalid} {...props} />
      {invalid ? (
        <span className="text-xs text-rose-700">Проверьте это поле</span>
      ) : (
        hint && <span className="text-xs font-medium text-muted">{hint}</span>
      )}
    </label>
  )
}

export function value(data: FormData, name: string) {
  return String(data.get(name) ?? '').trim()
}
