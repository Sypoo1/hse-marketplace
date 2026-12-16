import { useState, useSyncExternalStore } from 'react'
import { Check, ChevronDown, MapPin } from 'lucide-react'
import { usePickup } from '../../api/queries'
import { Failure, Loading } from '../../components/common/feedback'
import { Modal } from '../../components/ui/dialog'
import { cn } from '../../components/ui/button'

const key = 'polka.pickup'
const subscribe = (listener: () => void) => {
  window.addEventListener(key, listener)
  return () => window.removeEventListener(key, listener)
}
export function usePointId() {
  return useSyncExternalStore(subscribe, () => Number(sessionStorage.getItem(key)))
}

export function PickupSelect({ onSelect }: { onSelect?: () => void }) {
  const points = usePickup({ autoRefresh: true })
  const current = usePointId()
  if (points.isPending) return <Loading />
  if (points.isError) return <Failure error={points.error} retry={points.refetch} />
  if (!points.data.length) return <p className="subtle">Пунктов выдачи пока нет</p>
  return (
    <div className="grid gap-3">
      {points.data.map((p) => (
        <label
          key={p.id}
          className={cn(
            'flex cursor-pointer items-center gap-3 rounded-2xl border border-line p-4 hover:border-brand',
            p.id === current && 'border-brand bg-tint',
          )}
        >
          <input
            type="radio"
            name="pickup_point_id"
            value={p.id}
            required
            checked={current === p.id}
            onChange={() => {
              sessionStorage.setItem(key, String(p.id))
              window.dispatchEvent(new Event(key))
              onSelect?.()
            }}
          />
          <span className="min-w-0 flex-1 wrap-anywhere">
            <strong className="mb-1 block">{p.name}</strong>
            <span className="subtle">{p.address}</span>
          </span>
          {current === p.id && <Check className="size-5 text-brand" />}
        </label>
      ))}
    </div>
  )
}

export function PickupLink() {
  const [open, setOpen] = useState(false)
  const id = usePointId()
  const points = usePickup()
  const point = points.data?.find((p) => p.id === id)
  return (
    <>
      <button
        type="button"
        className="flex shrink-0 items-center gap-1.5 text-sm font-bold text-brand hover:text-strong"
        onClick={() => setOpen(true)}
        title={point?.address}
      >
        <MapPin className="size-4.5" />
        <span className="max-w-32 truncate md:max-w-44">{point?.name || 'Пункт выдачи'}</span>
        <ChevronDown className="size-4" />
      </button>
      {open && (
        <Modal title="Выберите пункт выдачи" close={() => setOpen(false)}>
          <PickupSelect onSelect={() => setOpen(false)} />
        </Modal>
      )}
    </>
  )
}
