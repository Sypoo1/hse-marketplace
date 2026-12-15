import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { ChevronDown, RefreshCw } from 'lucide-react'
import { api, read, type Schema } from '../../api/client'
import { update } from '../../api/queries'
import { Empty, Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { date, money } from '../../lib/format'
import { OrderInfo, OrderLines, Status } from './summary'

function ProcessSale({ part }: { part: Schema['PartOut'] }) {
  const [confirm, setConfirm] = useState(false)
  const next = part.status === 'new' ? 'ready' : 'received'
  const action = next === 'ready' ? 'Доставить в пункт выдачи' : 'Выдать покупателю'
  const save = useMutation({
    mutationFn: () =>
      api.PATCH('/api/v1/seller/orders/{part_id}', {
        params: { path: { part_id: part.id } },
        body: { status: next },
      }),
    onSuccess: () => {
      setConfirm(false)
      return update('sales', 'order', 'orders', 'reviews')
    },
  })
  if (part.status === 'received') return null
  return (
    <>
      <Button onClick={() => setConfirm(true)}>{action}</Button>
      {confirm && (
        <Modal
          title={action + '?'}
          description={
            'Заказ № ' +
            part.order_id +
            ' · ' +
            part.seller.name +
            '. Покупатель увидит новый статус. Вернуть прежний статус нельзя.'
          }
          close={() => {
            if (!save.isPending) setConfirm(false)
          }}
        >
          <div className="grid gap-3">
            <Failure error={save.error} />
            <Button onClick={() => save.mutate()} disabled={save.isPending}>
              Подтвердить
            </Button>
            <Button variant="muted" onClick={() => setConfirm(false)} disabled={save.isPending}>
              Отмена
            </Button>
          </div>
        </Modal>
      )}
    </>
  )
}

function Sale({ sale }: { sale: Schema['SaleOut'] }) {
  const { part, recipient, paid_at, pickup_point } = sale
  return (
    <details className="panel group" open={part.status !== 'received'}>
      <summary className="toolbar cursor-pointer list-none [&::-webkit-details-marker]:hidden">
        <div className="flex items-center gap-3">
          <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
          <strong>Заказ № {part.order_id}</strong>
          <span className="subtle">{date(paid_at)}</span>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Status status={part.status} />
          <strong>{money(part.total)}</strong>
        </div>
      </summary>
      <div className="mt-4 grid gap-5 border-t border-line pt-4">
        <p className="subtle">
          {recipient} · {pickup_point.name} · {pickup_point.address}
        </p>
        <OrderLines part={part} />
        <div className="flex justify-end">
          <ProcessSale part={part} />
        </div>
      </div>
    </details>
  )
}

function OrderToolbar({ reload }: { reload: () => unknown }) {
  return (
    <div className="toolbar mb-5">
      <h2 className="subtitle">Заказы</h2>
      <Button variant="muted" onClick={() => reload()}>
        <RefreshCw />
        Обновить
      </Button>
    </div>
  )
}

export function Sales() {
  const sales = useQuery({
    queryKey: ['sales'],
    queryFn: () => read(api.GET('/api/v1/seller/orders')),
    staleTime: 0,
  })
  if (sales.isPending) return <Loading />
  if (sales.isError) return <Failure error={sales.error} retry={sales.refetch} />
  return (
    <div className="max-w-4xl">
      <OrderToolbar reload={sales.refetch} />
      <div className="grid gap-3">
        {sales.data.length ? (
          sales.data.map((sale) => <Sale key={sale.part.id} sale={sale} />)
        ) : (
          <Empty title="У магазина пока нет заказов" />
        )}
      </div>
    </div>
  )
}

export function MarketplaceOrders() {
  const orders = useQuery({
    queryKey: ['adminOrders'],
    queryFn: () => read(api.GET('/api/v1/admin/orders')),
    staleTime: 0,
  })
  if (orders.isPending) return <Loading />
  if (orders.isError) return <Failure error={orders.error} retry={orders.refetch} />
  return (
    <div className="max-w-4xl">
      <OrderToolbar reload={orders.refetch} />
      <div className="grid gap-3">
        {orders.data.length ? (
          orders.data.map((order) => (
            <details key={order.id} className="group rounded-[22px] border border-line">
              <summary className="toolbar cursor-pointer list-none p-5 [&::-webkit-details-marker]:hidden">
                <div className="flex items-center gap-3">
                  <ChevronDown className="size-4 group-open:rotate-180" />
                  <strong>№ {order.id}</strong>
                  <span className="subtle">{date(order.paid_at)}</span>
                </div>
                <span className="subtle min-w-0 wrap-anywhere">
                  {order.parts.map((part) => part.seller.name).join(' · ')}
                </span>
                <strong>{money(order.total)}</strong>
              </summary>
              <OrderInfo order={order} />
            </details>
          ))
        ) : (
          <Empty title="На площадке пока нет заказов" />
        )}
      </div>
    </div>
  )
}
