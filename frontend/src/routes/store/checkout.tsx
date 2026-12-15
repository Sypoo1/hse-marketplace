import { useRef, useState } from 'react'
import { Link, useNavigate } from '@tanstack/react-router'
import { useMutation } from '@tanstack/react-query'
import { ArrowLeft, Store } from 'lucide-react'
import { api, ApiError, queries, read, type Schema, type User } from '../../api/client'
import { useCart, update, refreshProducts, usePickup, syncCart } from '../../api/queries'
import { Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Field, value } from '../../components/ui/field'
import { PickupSelect, usePointId } from '../../features/cart/pickup'
import { Summary, EmptyCart } from '../../features/cart/summary'
import { Photo } from '../../features/catalog/products'
import { money } from '../../lib/format'

function Contents({ lines }: { lines: Schema['CartLine'][] }) {
  const shops = new Map<number, Schema['CartLine'][]>()
  for (const line of lines) {
    const id = line.product?.seller.id ?? 0
    const group = shops.get(id) ?? []
    group.push(line)
    shops.set(id, group)
  }
  return (
    <div className="grid gap-4">
      {[...shops].map(([id, items]) => (
        <section key={id} className="panel grid gap-4">
          <h2 className="flex items-center gap-2 text-lg">
            <Store className="size-5 text-brand" />
            {items[0].product?.seller.name ?? 'Снято с продажи'}
          </h2>
          {items.map(({ product, product_id, quantity, subtotal, issue }) => (
            <div key={product_id} className="flex items-center gap-3">
              {product && (
                <div className="size-16 shrink-0 rounded-xl bg-soft p-1">
                  <Photo product={product} className="mix-blend-multiply" />
                </div>
              )}
              <div className="min-w-0 flex-1">
                <p>{product?.name ?? 'Товар № ' + product_id}</p>
                {issue ? (
                  <p className="text-sm text-rose-700">{issue}</p>
                ) : (
                  <p className="subtle">{quantity} шт.</p>
                )}
              </div>
              {!issue && <strong>{money(subtotal)}</strong>}
            </div>
          ))}
        </section>
      ))}
    </div>
  )
}

type Preview = Schema['CartSummary']

function Payment({ user, initial }: { user: User; initial: Preview }) {
  const navigate = useNavigate()
  // Покупатель подтверждает именно показанную сумму, даже если кеш обновился в фоне.
  const [cart, setCart] = useState(initial)
  const key = useRef<string | null>(null)
  const pickup = usePointId()
  const points = usePickup()
  const validPoint = points.data?.some((p) => p.id === pickup)
  const recipient = user.first_name + ' ' + user.last_name
  const payment = useMutation({
    mutationFn: (form: FormData) => {
      key.current ??= crypto.randomUUID()
      return read(
        api.POST('/api/v1/orders', {
          params: { header: { 'idempotency-key': key.current } },
          body: {
            pickup_point_id: pickup,
            cart_version: cart.cart_version,
            recipient: value(form, 'recipient'),
          },
        }),
      )
    },
    async onSuccess(order) {
      queries.setQueryData(['order', order.id], order)
      await Promise.all([
        navigate({ to: '/orders/$id', params: { id: String(order.id) }, replace: true }),
        update('orders'),
        refreshProducts(),
      ])
    },
    async onError(error) {
      if (error instanceof ApiError && error.status === 409) {
        key.current = null
        if (error.cart) setCart(error.cart)
        await syncCart(error.cart)
      }
    },
  })
  return (
    <>
      <Link to="/cart" className="link mb-4 text-sm">
        <ArrowLeft className="size-4" />В корзину
      </Link>
      <h1 className="title mb-7">Оформление заказа</h1>
      <form
        className="side-layout"
        onSubmit={(event) => {
          event.preventDefault()
          if (validPoint && cart.checkout_ready && !payment.isPending)
            payment.mutate(new FormData(event.currentTarget))
        }}
      >
        <div className="grid min-w-0 gap-6">
          <section className="panel grid gap-5">
            <h2 className="subtitle">Получатель</h2>
            <Field
              name="recipient"
              label="Имя и фамилия"
              autoComplete="name"
              defaultValue={recipient.length <= 120 ? recipient : ''}
              hint={
                recipient.length > 120 ? 'Укажите имя и фамилию в пределах 120 символов' : undefined
              }
              minLength={2}
              maxLength={120}
              error={payment.error}
            />
            <h2 className="subtitle">Пункт выдачи</h2>
            <PickupSelect />
          </section>
          <Contents lines={cart.items} />
        </div>
        <div className="grid min-w-0 gap-4 lg:sticky lg:top-28">
          <Failure error={payment.error} />
          <Summary cart={cart}>
            <Button size="lg" type="submit" disabled={!validPoint || payment.isPending}>
              {payment.isPending ? 'Оформляем…' : 'Оплатить ' + money(cart.cart_total)}
            </Button>
            <p className="subtle">
              {!validPoint ? 'Выберите пункт выдачи. ' : ''}Учебная оплата. Деньги с карты не
              списываются.
            </p>
          </Summary>
          {!cart.checkout_ready && (
            <Button asChild variant="secondary">
              <Link to="/cart">Вернуться в корзину</Link>
            </Button>
          )}
        </div>
      </form>
    </>
  )
}

export function Checkout({ user }: { user: User }) {
  const cart = useCart()
  if (cart.isPending) return <Loading />
  if (cart.isError) return <Failure error={cart.error} retry={cart.refetch} />
  if (!cart.data.items.length) return <EmptyCart />
  return <Payment user={user} initial={cart.data} />
}
