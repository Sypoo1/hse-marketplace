import { Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { api, read } from '../../api/client'
import { Empty, Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { useOrderEvents } from '../../features/orders/events'
import { OrderInfo } from '../../features/orders/summary'

export function Orders() {
  const orders = useQuery({
    queryKey: ['orders'],
    queryFn: () => read(api.GET('/api/v1/orders')),
    staleTime: 0,
  })
  if (orders.isPending) return <Loading />
  if (orders.isError) return <Failure error={orders.error} retry={orders.refetch} />
  if (!orders.data.length)
    return (
      <Empty title="Здесь появятся ваши заказы" hint="Оформите покупку и следите за её статусом.">
        <Button asChild>
          <Link to="/catalog">Перейти в каталог</Link>
        </Button>
      </Empty>
    )
  return (
    <>
      <h1 className="title mb-7">Мои заказы</h1>
      <div className="grid items-start gap-5 lg:grid-cols-2">
        {orders.data.map((order) => (
          <OrderInfo order={order} key={order.id} mode="list" />
        ))}
      </div>
    </>
  )
}

export function Order({ id }: { id: number }) {
  const order = useQuery({
    queryKey: ['order', id],
    queryFn: () =>
      read(api.GET('/api/v1/orders/{order_id}', { params: { path: { order_id: id } } })),
    staleTime: 0,
  })
  const waiting = order.data?.parts.some((part) => part.status !== 'received') ?? false
  useOrderEvents(id, waiting)
  if (order.isPending) return <Loading />
  if (order.isError) return <Failure error={order.error} retry={order.refetch} />
  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/orders" className="link mb-4 text-sm">
        <ArrowLeft className="size-4" />
        Мои заказы
      </Link>
      <h1 className="title mb-2">{waiting ? 'Заказ оплачен' : 'Заказ получен'}</h1>
      <p className="subtle mb-6">
        {waiting
          ? 'Статусы магазинов на этой странице обновляются автоматически.'
          : 'Откройте карточку товара, чтобы оставить отзыв.'}
      </p>
      <div aria-live="polite">
        <OrderInfo order={order.data} mode="detail" />
      </div>
    </div>
  )
}
