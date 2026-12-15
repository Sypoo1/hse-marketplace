import { Link } from '@tanstack/react-router'
import { CheckCircle2, ChevronRight, MapPin } from 'lucide-react'
import type { Schema } from '../../api/client'
import { cn } from '../../components/ui/button'
import { date, money, statuses } from '../../lib/format'

type Part = Schema['PartOut']

export function Status({ status }: { status: Part['status'] }) {
  return (
    <span
      className={cn(
        'rounded-full px-3 py-1 text-[13px] font-bold',
        status === 'received'
          ? 'bg-emerald-50 text-positive'
          : status === 'ready'
            ? 'bg-tint text-strong'
            : 'bg-amber-50 text-amber-800',
      )}
    >
      {statuses[status]}
    </span>
  )
}

export function OrderLines({ part, links = false }: { part: Part; links?: boolean }) {
  return (
    <div className="grid gap-3">
      {part.items.map((line) => (
        <div key={line.product_id} className="flex items-start justify-between gap-4 text-sm">
          <div className="min-w-0">
            {links ? (
              <Link
                to="/products/$id"
                params={{ id: String(line.product_id) }}
                className="font-bold wrap-anywhere hover:text-brand"
              >
                {line.name}
              </Link>
            ) : (
              <p className="font-bold">{line.name}</p>
            )}
            <p className="subtle mt-1">
              {line.quantity} × {money(line.price)}
            </p>
          </div>
          <strong className="shrink-0">{money(line.price * line.quantity)}</strong>
        </div>
      ))}
    </div>
  )
}

export function OrderInfo({
  order,
  mode = 'admin',
}: {
  order: Schema['OrderOut']
  mode?: 'admin' | 'list' | 'detail'
}) {
  return (
    <article className="panel grid gap-5">
      <div className="toolbar">
        {mode === 'list' ? (
          <Link to="/orders/$id" params={{ id: String(order.id) }} className="link text-xl">
            Заказ № {order.id} <ChevronRight className="size-5" />
          </Link>
        ) : (
          <h2 className="text-xl">Заказ № {order.id}</h2>
        )}
        <time className="subtle" dateTime={order.paid_at}>
          {date(order.paid_at)}
        </time>
      </div>
      <div className="grid gap-2">
        <p className="flex items-start gap-2">
          <MapPin className="mt-0.5 size-4.5 text-brand" />
          <span className="min-w-0">
            {order.pickup_point.name} · {order.pickup_point.address}
          </span>
        </p>
        <p className="subtle">Получатель — {order.recipient}</p>
      </div>
      {order.parts.map((part) => (
        <section className="grid gap-4 border-t border-line pt-4" key={part.id}>
          <div className="toolbar">
            <h3 className="text-base">{part.seller.name}</h3>
            <Status status={part.status} />
          </div>
          <OrderLines part={part} links={mode !== 'admin'} />
        </section>
      ))}
      <div className="toolbar border-t border-line pt-4">
        <span className="flex items-center gap-1.5 text-sm font-bold text-positive">
          <CheckCircle2 className="size-4.5" />
          Оплачено
        </span>
        <strong className="text-xl font-extrabold">{money(order.total)}</strong>
      </div>
    </article>
  )
}
