import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight } from 'lucide-react'
import { api, read, type Schema } from '../../api/client'
import { useCart } from '../../api/queries'
import { Empty, Failure, Loading, Paging } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { CartButton, RemoveItem } from '../../features/cart/quantity'
import { Summary, EmptyCart } from '../../features/cart/summary'
import { Photo } from '../../features/catalog/products'
import { money, quantity } from '../../lib/format'

type Line = Schema['CartLine']

function CartItem({ line }: { line: Line }) {
  const { product, product_id, issue, subtotal } = line
  return (
    <article className="grid grid-cols-[80px_1fr_auto] items-center gap-x-4 gap-y-3 border-b border-line py-5 sm:grid-cols-[96px_minmax(0,1fr)_138px_auto]">
      {product ? (
        <Link
          to="/products/$id"
          params={{ id: String(product.id) }}
          className="aspect-square overflow-hidden rounded-xl bg-soft p-2"
        >
          <Photo product={product} className="mix-blend-multiply" />
        </Link>
      ) : (
        <div className="aspect-square rounded-xl bg-soft" />
      )}
      <div className="min-w-0">
        {product ? (
          <>
            <Link
              to="/products/$id"
              params={{ id: String(product.id) }}
              className="font-bold wrap-anywhere hover:text-brand"
            >
              {product.name}
            </Link>
            <p className="subtle mt-1">{product.seller.name}</p>
            <p className="mt-1 text-sm font-bold">{money(product.price)} за шт.</p>
          </>
        ) : (
          <span>Товар № {product_id}</span>
        )}
        {issue && <p className="mt-1 text-sm text-rose-700">{issue}</p>}
      </div>
      <div className="col-start-3 row-start-1 sm:col-start-4">
        <RemoveItem id={product_id} />
      </div>
      {product && (
        <div className="col-span-full flex items-center justify-between gap-3 sm:col-span-1 sm:col-start-3 sm:row-start-1 sm:grid">
          <div className="w-[138px]">
            <CartButton product={product} allowRemove={false} />
          </div>
          {!issue && <strong className="text-lg sm:text-center">{money(subtotal)}</strong>}
        </div>
      )}
    </article>
  )
}

interface Filters {
  seller_id?: number
  category_id?: number
  page: number
}

function choices(lines: Line[], key: 'seller' | 'category', selected?: number) {
  const options = new Map<number, string>()
  for (const line of lines) {
    const option = line.product?.[key]
    if (option) options.set(option.id, option.name)
  }
  return {
    value: selected !== undefined && options.has(selected) ? selected : undefined,
    options: [...options].map(([id, name]) => (
      <option key={id} value={id}>
        {name}
      </option>
    )),
  }
}

function CartList({ cart }: { cart: Schema['CartSummary'] }) {
  const [filters, set] = useState<Filters>({ page: 1 })
  const seller = choices(cart.items, 'seller', filters.seller_id)
  const category = choices(cart.items, 'category', filters.category_id)
  // Удалённая позиция может вернуться, но старый фильтр не должен включаться снова.
  if (seller.value !== filters.seller_id || category.value !== filters.category_id) {
    set({ seller_id: seller.value, category_id: category.value, page: 1 })
  }
  const filtered = !!filters.category_id || !!filters.seller_id
  const { data, error, isPending, isError, refetch } = useQuery({
    queryKey: ['cartPage', filters],
    refetchOnWindowFocus: 'always',
    queryFn: ({ signal }) =>
      read(api.GET('/api/v1/cart/items', { signal, params: { query: { ...filters, size: 6 } } })),
  })
  return (
    <div className="min-w-0">
      <div className="mb-4 flex flex-wrap gap-2">
        <select
          aria-label="Магазин"
          className="input w-auto max-w-full"
          value={filters.seller_id ?? ''}
          onChange={(event) =>
            set({ ...filters, seller_id: Number(event.target.value) || undefined, page: 1 })
          }
        >
          <option value="">Все магазины</option>
          {seller.options}
        </select>
        <select
          aria-label="Категория"
          className="input w-auto max-w-full"
          value={filters.category_id ?? ''}
          onChange={(event) =>
            set({ ...filters, category_id: Number(event.target.value) || undefined, page: 1 })
          }
        >
          <option value="">Все категории</option>
          {category.options}
        </select>
        {filtered && (
          <Button variant="ghost" onClick={() => set({ page: 1 })}>
            Сбросить
          </Button>
        )}
      </div>
      {isPending ? (
        <Loading />
      ) : isError ? (
        <Failure error={error} retry={refetch} />
      ) : (
        <>
          {filtered && (
            <p className="subtle">
              Сумма по фильтру — <strong>{money(data.filtered_total)}</strong>. К оплате пойдёт вся
              корзина.
            </p>
          )}
          {data.items.length ? (
            data.items.map((line) => <CartItem key={line.product_id} line={line} />)
          ) : (
            <Empty title="Здесь больше нет товаров">
              <Button variant="secondary" onClick={() => set({ page: 1 })}>
                Показать всю корзину
              </Button>
            </Empty>
          )}
          <Paging
            {...data}
            onChange={(page) => {
              set({ ...filters, page })
              window.scrollTo(0, 0)
            }}
          />
        </>
      )}
    </div>
  )
}

export function Cart() {
  const cart = useCart()
  if (cart.isPending) return <Loading />
  if (cart.isError) return <Failure error={cart.error} retry={cart.refetch} />
  if (!cart.data.items.length) return <EmptyCart />
  return (
    <>
      <div className="mb-7 flex items-baseline gap-3">
        <h1 className="title">Корзина</h1>
        <span className="subtle">{quantity(cart.data.total_quantity)}</span>
      </div>
      <div className="side-layout">
        <CartList cart={cart.data} />
        <Summary cart={cart.data}>
          <Button asChild size="lg">
            <Link to="/checkout">
              К оформлению
              <ArrowRight />
            </Link>
          </Button>
        </Summary>
      </div>
    </>
  )
}
