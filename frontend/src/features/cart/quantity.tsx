import { useMutation } from '@tanstack/react-query'
import { Minus, Plus, ShoppingCart, Trash2 } from 'lucide-react'
import { api, read, queries, type Product } from '../../api/client'
import { useCart, useSession, update } from '../../api/queries'
import { Failure } from '../../components/common/feedback'
import { Button, cn } from '../../components/ui/button'
import { useSignIn } from '../account/access'

async function saveQuantity(product_id: number, quantity: number, add: boolean) {
  const params = { path: { product_id } }
  if (!quantity) {
    await api.DELETE('/api/v1/cart/items/{product_id}', { params })
    return
  }
  if (add) return read(api.POST('/api/v1/cart/items', { body: { product_id, quantity } }))
  return read(api.PATCH('/api/v1/cart/items/{product_id}', { params, body: { quantity } }))
}

function useQuantity(id: number, current: number) {
  return useMutation({
    mutationFn: (next: number) => saveQuantity(id, next, current === 0),
    scope: { id: 'cart' },
    async onSuccess(cart) {
      if (cart) queries.setQueryData(['cart'], cart)
      await update('cartPage', ...(cart ? [] : ['cart']))
    },
    onError: () => update('cart', 'cartPage', 'products', 'product'),
  })
}

export function RemoveItem({ id }: { id: number }) {
  const remove = useQuantity(id, 1)
  return (
    <>
      <Button
        variant="ghost"
        size="icon"
        aria-label="Удалить из корзины"
        title="Удалить"
        disabled={remove.isPending}
        onClick={() => remove.mutate(0)}
      >
        <Trash2 />
      </Button>
      <Failure error={remove.error} />
    </>
  )
}

export function CartButton({ product, large = false }: { product: Product; large?: boolean }) {
  const signIn = useSignIn()
  const active = useSession()
  const cart = useCart()
  const count = cart.data?.items.find((i) => i.product_id === product.id)?.quantity ?? 0
  const change = useQuantity(product.id, count)
  const pending = change.isPending || (active && cart.isPending)
  const limit = Math.min(99, product.stock)
  return (
    <div className="grid gap-1">
      {count === 0 ? (
        <Button
          size={large ? 'lg' : 'md'}
          className="w-full"
          disabled={pending || !product.available}
          onClick={() =>
            active
              ? change.mutate(1)
              : signIn({
                  description: 'После входа добавим «' + product.name + '» в корзину.',
                  resume: () => change.mutateAsync(1),
                })
          }
        >
          <ShoppingCart />
          {product.available ? 'В корзину' : 'Нет в наличии'}
        </Button>
      ) : (
        <div
          className={cn(
            'flex items-center justify-between rounded-xl bg-tint p-0.5 text-strong',
            large && 'p-1',
          )}
          role="group"
          aria-label={'Количество · ' + product.name}
        >
          <Button
            variant="secondary"
            size="icon"
            aria-label="Уменьшить количество"
            disabled={pending}
            onClick={() => change.mutate(Math.min(count - 1, limit))}
          >
            {count === 1 || limit === 0 ? <Trash2 /> : <Minus />}
          </Button>
          <span aria-live="polite" className="text-sm font-extrabold tabular-nums">
            {count} шт.
          </span>
          <Button
            variant="secondary"
            size="icon"
            aria-label="Увеличить количество"
            disabled={pending || count >= limit}
            onClick={() => change.mutate(count + 1)}
          >
            <Plus />
          </Button>
        </div>
      )}
      <Failure error={change.error} />
    </div>
  )
}
