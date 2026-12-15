import { useState } from 'react'
import { useInfiniteQuery, useMutation, useQuery } from '@tanstack/react-query'
import { CheckCircle2 } from 'lucide-react'
import { api, read, type Schema } from '../../api/client'
import { update } from '../../api/queries'
import { Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Field, value } from '../../components/ui/field'
import { Photo } from '../../features/catalog/products'
import { money } from '../../lib/format'

function BannerForm({ initial }: { initial: Schema['BannerSettings'] | null }) {
  const [id, select] = useState(initial?.product_id ?? 0)
  const options = useInfiniteQuery({
    queryKey: ['products', 'banner-options'],
    initialPageParam: 1,
    queryFn: ({ pageParam }) =>
      read(
        api.GET('/api/v1/admin/products', { params: { query: { size: 100, page: pageParam } } }),
      ),
    getNextPageParam: (page) => (page.page * page.size < page.total ? page.page + 1 : undefined),
    staleTime: 0,
  })
  const items = options.data?.pages.flatMap((page) => page.items) ?? []
  const current = items.find((item) => item.id === id)
  const save = useMutation({
    mutationFn: (form: FormData) =>
      api.PUT('/api/v1/admin/promotions/banner', {
        body: { product_id: id, title: value(form, 'title'), is_active: form.has('is_active') },
      }),
    onSuccess: () => update('banner', 'bannerSettings'),
  })
  return (
    <form
      className="panel grid max-w-2xl gap-5"
      onChange={() => save.reset()}
      onSubmit={(event) => {
        event.preventDefault()
        save.mutate(new FormData(event.currentTarget))
      }}
    >
      <h2 className="subtitle">Баннер на главной</h2>
      <Field
        label="Заголовок"
        name="title"
        defaultValue={initial?.title ?? 'Товар недели'}
        maxLength={80}
        error={save.error}
      />
      <label className="grid gap-1.5 text-sm font-bold">
        Товар
        <select
          className="input"
          name="product_id"
          value={id || ''}
          required
          onChange={(event) => select(Number(event.target.value))}
        >
          <option value="" disabled>
            Выберите товар
          </option>
          {id !== 0 && !current && <option value={id}>Товар № {id}</option>}
          {items
            .filter((item) => item.available || item.id === id)
            .map((item) => (
              <option key={item.id} value={item.id}>
                {item.name} · {item.seller.name} · № {item.id}
              </option>
            ))}
        </select>
      </label>
      {options.hasNextPage && (
        <Button
          variant="secondary"
          disabled={options.isFetchingNextPage}
          onClick={() => options.fetchNextPage()}
        >
          Загрузить ещё товары
        </Button>
      )}
      <Failure error={options.error} retry={options.refetch} />
      {current && (
        <div className="flex items-center gap-4 rounded-2xl bg-soft p-3">
          <div className="size-20 shrink-0">
            <Photo product={current} className="mix-blend-multiply" />
          </div>
          <div className="min-w-0">
            <p className="font-bold">{current.name}</p>
            <p className="subtle">
              {current.seller.name} · {money(current.price)}
            </p>
            {!current.available && (
              <p className="text-sm text-rose-700">Товар недоступен. Выберите другой для показа.</p>
            )}
          </div>
        </div>
      )}
      <label className="flex items-center gap-2 text-sm font-bold">
        <input type="checkbox" name="is_active" defaultChecked={initial?.is_active ?? true} />
        Показывать на главной
      </label>
      <p className="subtle">
        Баннер ведёт на карточку и использует её цену и фотографию. При отсутствии товара на складе
        он автоматически исчезнет.
      </p>
      <Failure error={save.error} />
      {save.isSuccess && (
        <p className="flex gap-2 text-sm text-positive" role="status">
          <CheckCircle2 className="size-5" />
          Настройки сохранены
        </p>
      )}
      <Button type="submit" disabled={save.isPending || !id}>
        Сохранить баннер
      </Button>
    </form>
  )
}

export function BannerSettings() {
  const settings = useQuery({
    queryKey: ['bannerSettings'],
    queryFn: () => read(api.GET('/api/v1/admin/promotions/banner')),
    staleTime: 0,
  })
  if (settings.isPending) return <Loading />
  if (settings.isError) return <Failure error={settings.error} retry={settings.refetch} />
  return <BannerForm initial={settings.data} />
}
