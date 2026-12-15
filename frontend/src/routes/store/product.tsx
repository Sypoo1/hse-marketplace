import { useEffect } from 'react'
import { Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { ChevronRight, MapPin, Store } from 'lucide-react'
import { api, read, ApiError } from '../../api/client'
import { update, useSession } from '../../api/queries'
import { Empty, Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Photo, Rating } from '../../features/catalog/products'
import { Reviews } from '../../features/catalog/reviews'
import { CartButton } from '../../features/cart/quantity'
import { money } from '../../lib/format'

export function ProductPage({ id }: { id: number }) {
  const active = useSession()
  const details = useQuery({
    queryKey: ['product', id],
    queryFn: () =>
      read(api.GET('/api/v1/products/{product_id}', { params: { path: { product_id: id } } })),
    staleTime: 0,
    refetchOnWindowFocus: false,
  })
  useEffect(() => {
    if (active && details.dataUpdatedAt) void update('history', 'recommendations')
  }, [active, details.dataUpdatedAt])
  if (details.isPending) return <Loading />
  if (details.error instanceof ApiError && [404, 422].includes(details.error.status)) {
    return (
      <Empty title="Товар недоступен" hint="Возможно, продавец снял его с продажи.">
        <Button asChild>
          <Link to="/catalog">В каталог</Link>
        </Button>
      </Empty>
    )
  }
  if (details.isError) return <Failure error={details.error} retry={details.refetch} />
  const p = details.data
  return (
    <>
      <nav className="subtle mb-6 flex items-center gap-2" aria-label="Категории">
        <Link to="/catalog" className="hover:text-brand">
          Каталог
        </Link>
        <ChevronRight className="size-4" />
        <Link to="/catalog" search={{ category_id: p.category.id }} className="hover:text-brand">
          {p.category.name}
        </Link>
      </nav>
      <div className="grid gap-6 md:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] lg:gap-12">
        <div className="grid aspect-[1.25] max-h-[480px] place-items-center rounded-3xl bg-soft p-5 md:aspect-auto">
          <Photo
            product={p}
            priority
            className="max-h-[min(65vw,430px)] min-h-0 mix-blend-multiply"
          />
        </div>
        <div className="flex max-w-xl flex-col items-start gap-5 py-1 md:justify-center md:py-6">
          <h1 className="title">{p.name}</h1>
          <div className="flex max-w-full flex-wrap gap-4">
            <a href="#reviews">
              <Rating product={p} />
            </a>
            <Link
              to="/catalog"
              search={{ seller_id: p.seller.id }}
              className="link max-w-full text-sm"
            >
              <Store className="size-4" />
              <span className="truncate">{p.seller.name}</span>
            </Link>
          </div>
          <div className="grid w-full max-w-sm gap-4">
            <div className="toolbar">
              <strong className="text-3xl font-extrabold tracking-tight">{money(p.price)}</strong>
              <span className={p.available ? 'text-sm font-bold text-positive' : 'subtle'}>
                {p.available ? 'В наличии · ' + p.stock + ' шт.' : 'Нет в наличии'}
              </span>
            </div>
            <CartButton product={p} large />
            <p className="subtle flex items-center gap-1.5">
              <MapPin className="size-4" />
              Бесплатно в пункт выдачи
            </p>
          </div>
          <div className="w-full border-t border-line pt-5">
            <h2 className="mb-2 text-lg">Описание</h2>
            <p className="leading-relaxed whitespace-pre-line">{p.description}</p>
          </div>
        </div>
      </div>
      <Reviews id={p.id} key={p.id} />
    </>
  )
}
