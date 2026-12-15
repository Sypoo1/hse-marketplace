import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { api, read } from '../../api/client'
import { useCategories } from '../../api/queries'
import { Empty, Failure, Paging } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { ProductGrid, Skeleton } from '../../features/catalog/products'
import { CatalogTools, type Filters } from '../../features/catalog/filters'
import { quantity } from '../../lib/format'

export function Catalog() {
  const filters: Filters = useSearch({ from: '/catalog' })
  const navigate = useNavigate()
  const change = (next: Filters) => navigate({ to: '/catalog', search: next })
  const categories = useCategories()
  const { isPending, isError, error, data, refetch } = useQuery({
    queryKey: ['products', filters],
    queryFn: () =>
      read(api.GET('/api/v1/products', { params: { query: { ...filters, size: 24 } } })),
  })
  const category = categories.data?.find((i) => i.id === filters.category_id)
  const shop = filters.seller_id && data?.items[0]?.seller.name
  const title = filters.q ? 'Поиск «' + filters.q + '»' : category?.name || shop || 'Каталог'
  return (
    <>
      <div className="mb-6 flex flex-wrap items-baseline gap-3">
        <h1 className="title">{title}</h1>
        {data && <span className="subtle">{quantity(data.total)}</span>}
        {category && category.name !== title && <span className="subtle">{category.name}</span>}
        {shop && shop !== title && <span className="subtle">{shop}</span>}
      </div>
      <CatalogTools filters={filters} change={change} />
      {isPending ? (
        <Skeleton />
      ) : isError ? (
        <Failure error={error} retry={refetch} />
      ) : (
        <>
          {data.items.length ? (
            <ProductGrid products={data.items} />
          ) : (
            <Empty title="Товары не найдены" hint="Попробуйте другой запрос или сбросьте фильтры.">
              <Button asChild>
                <Link to="/catalog" search={{}}>
                  Все товары
                </Link>
              </Button>
            </Empty>
          )}
          <Paging {...data} onChange={(page) => change({ ...filters, page })} />
        </>
      )}
    </>
  )
}
