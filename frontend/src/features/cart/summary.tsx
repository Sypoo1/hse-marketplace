import { Link } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import type { Schema } from '../../api/client'
import { Empty } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { money, quantity } from '../../lib/format'

export function EmptyCart() {
  return (
    <Empty title="Корзина пока пуста" hint="Добавьте товары из каталога, чтобы оформить заказ.">
      <Button asChild>
        <Link to="/catalog">В каталог</Link>
      </Button>
    </Empty>
  )
}

export function Summary({ cart, children }: { cart: Schema['CartSummary']; children: ReactNode }) {
  return (
    <aside className="panel grid gap-5 lg:sticky lg:top-28">
      <h2 className="subtitle">Вся корзина</h2>
      <div className="grid gap-3">
        <div className="toolbar">
          <span className="subtle">{quantity(cart.total_quantity)}</span>
          <strong>{money(cart.cart_total)}</strong>
        </div>
        <div className="toolbar">
          <span className="subtle">Доставка в пункт выдачи</span>
          <strong className="text-sm text-positive">Бесплатно</strong>
        </div>
      </div>
      <div className="toolbar border-t border-line pt-4 text-xl font-extrabold">
        <span>Итого</span>
        <span>{money(cart.cart_total)}</span>
      </div>
      {cart.checkout_ready ? (
        children
      ) : (
        <p role="alert" className="text-sm text-rose-700">
          В корзине есть недоступные позиции. Исправьте количество или уберите их перед оплатой. Они
          не входят в сумму.
        </p>
      )}
    </aside>
  )
}
