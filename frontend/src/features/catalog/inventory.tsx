import { useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { api, read, type ManagedProduct } from '../../api/client'
import { Empty, Failure, Loading, Paging } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { value } from '../../components/ui/field'
import { money } from '../../lib/format'
import { CatalogTools, type Filters } from './filters'
import { Photo } from './products'

type Scope = 'seller' | 'admin'
interface Props {
  mode: Scope
  create?: ReactNode
  actions: (item: ManagedProduct) => ReactNode
}

function StockStatus({ item }: { item: ManagedProduct }) {
  if (item.is_hidden) return <span className="text-rose-700">Скрыт площадкой</span>
  if (!item.is_published) return <span>Черновик</span>
  if (!item.stock) return <span className="text-amber-800">Нет в наличии</span>
  return <span className="text-positive">В продаже</span>
}

function loadInventory(mode: Scope, filters: Filters) {
  const params = { query: { ...filters, size: 10 } }
  if (mode === 'seller') return read(api.GET('/api/v1/seller/products', { params }))
  return read(api.GET('/api/v1/admin/products', { params }))
}

export function Inventory({ mode, create, actions }: Props) {
  const [filters, set] = useState<Filters>({})
  const list = useQuery({
    queryKey: ['products', mode, filters],
    queryFn: () => loadInventory(mode, filters),
    staleTime: 0,
  })
  return (
    <section>
      <div className="toolbar mb-5">
        <h2 className="subtitle">
          Товары {list.data && <span className="text-muted">{list.data.total}</span>}
        </h2>
        {create}
      </div>
      <form
        role="search"
        aria-label="Поиск по товарам кабинета"
        className="mb-3 flex max-w-lg gap-2"
        onSubmit={(event) => {
          event.preventDefault()
          const q = value(new FormData(event.currentTarget), 'q')
          set({ ...filters, q: q || undefined, page: 1 })
        }}
      >
        <input
          className="input"
          type="search"
          name="q"
          maxLength={120}
          key={filters.q}
          aria-label="Название или описание"
          defaultValue={filters.q}
          placeholder={mode === 'seller' ? 'Мои товары' : 'Поиск товаров'}
        />
        <Button type="submit" variant="secondary" aria-label="Поиск в кабинете">
          <Search />
          Найти
        </Button>
      </form>
      <CatalogTools filters={filters} change={set} />
      {list.isPending ? (
        <Loading />
      ) : list.isError ? (
        <Failure error={list.error} retry={list.refetch} />
      ) : (
        <>
          {list.data.items.length ? (
            <div className="divide-y divide-line border-y border-line">
              {list.data.items.map((item) => (
                <article
                  key={item.id}
                  className="grid items-center gap-3 py-4 sm:grid-cols-[minmax(0,1fr)_auto] lg:grid-cols-[minmax(0,1fr)_minmax(170px,22%)_auto]"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="size-18 shrink-0 rounded-xl bg-soft p-2">
                      <Photo product={item} className="mix-blend-multiply" />
                    </div>
                    <div className="grid min-w-0 gap-1">
                      <h3 className="text-base tracking-tight">{item.name}</h3>
                      <p className="subtle">
                        {item.seller.name} · {item.category.name} · № {item.id}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-sm sm:grid">
                    <p>
                      <strong>{money(item.price)}</strong> · {item.stock} шт.
                    </p>
                    <p className="font-bold text-muted">
                      <StockStatus item={item} />
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 sm:col-span-2 lg:col-span-1">
                    {actions(item)}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <Empty title="Здесь пока нет товаров">
              <Button variant="secondary" onClick={() => set({})}>
                Сбросить поиск
              </Button>
            </Empty>
          )}
          <Paging
            {...list.data}
            onChange={(page) => {
              set({ ...filters, page })
              window.scrollTo(0, 0)
            }}
          />
        </>
      )}
    </section>
  )
}
