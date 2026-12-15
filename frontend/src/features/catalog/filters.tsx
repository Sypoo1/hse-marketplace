import { useState } from 'react'
import { SlidersHorizontal, X } from 'lucide-react'
import type { paths } from '../../api/schema'
import { useCategories } from '../../api/queries'
import { Button } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { Field, value } from '../../components/ui/field'

type Params = NonNullable<paths['/api/v1/products']['get']['parameters']['query']>
export type Filters = Omit<Params, 'size'>
type Sort = NonNullable<Filters['sort']>

const sortNames: Record<Sort, string> = {
  new: 'Сначала новые',
  rating: 'По рейтингу',
  price_asc: 'Сначала дешевле',
  price_desc: 'Сначала дороже',
}
function isSort(key: unknown): key is Sort {
  return typeof key === 'string' && Object.hasOwn(sortNames, key)
}

export function parseFilters(raw: Record<string, unknown>): Filters {
  const filters: Filters = {}
  if (typeof raw.q === 'string' && raw.q.trim()) filters.q = raw.q.trim().slice(0, 120)
  if (isSort(raw.sort)) filters.sort = raw.sort
  if (raw.in_stock === true) filters.in_stock = true
  for (const key of ['page', 'seller_id', 'category_id', 'min_price', 'max_price'] as const) {
    const value = raw[key]
    const price = key === 'min_price' || key === 'max_price'
    const max = price ? 100_000_000 : key === 'page' ? 1_000_000 : 2147483647
    if (
      typeof value === 'number' &&
      Number.isInteger(value) &&
      value >= (price ? 0 : 1) &&
      value <= max
    )
      filters[key] = value
  }
  if (typeof raw.min_rating === 'number' && raw.min_rating > 0 && raw.min_rating <= 5)
    filters.min_rating = raw.min_rating
  return filters
}

interface FilterProps {
  filters: Filters
  change: (next: Filters) => void
}

export function Sorting({ filters, change }: FilterProps) {
  return (
    <select
      aria-label="Сортировка"
      className="input w-auto"
      value={filters.sort ?? 'new'}
      onChange={(event) => {
        const sort = event.target.value
        if (isSort(sort)) change({ ...filters, sort, page: undefined })
      }}
    >
      {Object.entries(sortNames).map(([v, label]) => (
        <option key={v} value={v}>
          {label}
        </option>
      ))}
    </select>
  )
}

function price(data: FormData, key: string) {
  const text = value(data, key)
  return text ? Math.round(Number(text) * 100) : undefined
}

export function FilterForm({
  filters,
  change,
}: {
  filters: Filters
  change: (next: Filters) => void
}) {
  const categories = useCategories()
  const [invalid, setInvalid] = useState(false)
  return (
    <form
      className="grid gap-5"
      onSubmit={(event) => {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        const min_price = price(data, 'min_price')
        const max_price = price(data, 'max_price')
        if (min_price != null && max_price != null && max_price < min_price) {
          setInvalid(true)
          return
        }
        change({
          ...filters,
          page: undefined,
          min_price,
          max_price,
          category_id: Number(data.get('category')) || undefined,
          min_rating: Number(data.get('rating')) || undefined,
          in_stock: data.has('stock') || undefined,
        })
      }}
    >
      <label className="grid gap-2 text-sm font-bold">
        Категория
        <select
          name="category"
          className="input"
          defaultValue={filters.category_id ?? ''}
          key={categories.data?.length}
        >
          <option value="">Все категории</option>
          {categories.data?.map((item) => (
            <option value={item.id} key={item.id}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      <div className="grid grid-cols-2 gap-3">
        <Field
          type="number"
          label="Цена от, ₽"
          name="min_price"
          min="0"
          max="1000000"
          step="0.01"
          required={false}
          defaultValue={filters.min_price != null ? filters.min_price / 100 : ''}
        />
        <Field
          type="number"
          label="Цена до, ₽"
          name="max_price"
          min="0"
          max="1000000"
          step="0.01"
          required={false}
          defaultValue={filters.max_price != null ? filters.max_price / 100 : ''}
        />
      </div>
      {invalid && (
        <p role="alert" className="text-sm text-rose-700">
          Верхняя граница цены меньше нижней
        </p>
      )}
      <label className="grid gap-2 text-sm font-bold">
        Рейтинг
        <select name="rating" defaultValue={filters.min_rating ?? ''} className="input">
          <option value="">Любой</option>
          {[3, 4, 4.5, 4.8, 5].map((n) => (
            <option value={n} key={n}>
              {n === 5 ? 'Только 5' : 'От ' + n.toLocaleString('ru-RU')}
            </option>
          ))}
        </select>
      </label>
      <label className="flex items-center gap-2 text-sm font-semibold">
        <input name="stock" type="checkbox" defaultChecked={filters.in_stock} />
        Только в наличии
      </label>
      <Button type="submit">Применить</Button>
    </form>
  )
}

export function CatalogTools({ filters, change }: FilterProps) {
  const [open, setOpen] = useState(false)
  const filtered =
    filters.category_id ||
    filters.seller_id ||
    filters.min_rating ||
    filters.in_stock ||
    filters.min_price != null ||
    filters.max_price != null
  return (
    <div className="toolbar mb-6">
      <div className="flex flex-wrap gap-2">
        <Button variant="muted" onClick={() => setOpen(true)}>
          <SlidersHorizontal />
          Фильтры
        </Button>
        {filtered && (
          <Button variant="secondary" onClick={() => change({ q: filters.q, sort: filters.sort })}>
            Сбросить
            <X />
          </Button>
        )}
      </div>
      <Sorting filters={filters} change={change} />
      {open && (
        <Modal title="Фильтры" close={() => setOpen(false)}>
          <FilterForm
            filters={filters}
            change={(next) => {
              change(next)
              setOpen(false)
            }}
          />
        </Modal>
      )}
    </div>
  )
}
