import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Star } from 'lucide-react'
import { api, read, type Schema } from '../../api/client'
import { refreshProducts, update } from '../../api/queries'
import { Loading, Failure } from '../../components/common/feedback'
import { Button, cn } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { value } from '../../components/ui/field'
import { date } from '../../lib/format'

const scores = [1, 2, 3, 4, 5]

function Score({ stars }: { stars: number }) {
  return (
    <span aria-label={'Оценка ' + stars + ' из 5'} className="flex gap-0.5">
      {scores.map((score) => (
        <Star
          key={score}
          className={cn(
            'size-4 fill-current',
            score <= stars ? 'text-amber-400' : 'text-slate-200',
          )}
        />
      ))}
    </span>
  )
}

function ReviewForm({
  id,
  mine,
  close,
}: {
  id: number
  mine?: Schema['ReviewOut']
  close: () => void
}) {
  const [stars, setStars] = useState(mine?.stars ?? 5)
  const save = useMutation({
    mutationFn: async (text: string) => {
      const payload = { params: { path: { product_id: id } }, body: { text, stars } }
      if (mine) await api.PATCH('/api/v1/products/{product_id}/reviews/me', payload)
      else await api.POST('/api/v1/products/{product_id}/reviews', payload)
    },
    async onSuccess() {
      await Promise.all([update('reviews'), refreshProducts()])
      close()
    },
  })
  return (
    <Modal
      title={mine ? 'Изменить отзыв' : 'Оставить отзыв'}
      close={() => {
        if (!save.isPending) close()
      }}
    >
      <form
        className="grid gap-5"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate(value(new FormData(event.currentTarget), 'text'))
        }}
      >
        <fieldset>
          <legend className="mb-1 text-sm font-bold">Ваша оценка</legend>
          <div className="flex gap-1">
            {scores.map((score) => (
              <label key={score} className="relative cursor-pointer py-1">
                <input
                  className="peer sr-only"
                  type="radio"
                  name="stars"
                  aria-label={score + ' из 5'}
                  value={score}
                  checked={score === stars}
                  onChange={() => setStars(score)}
                />
                <Star
                  className={cn(
                    'size-8 fill-current peer-focus-visible:outline-2 peer-focus-visible:outline-brand',
                    score <= stars ? 'text-amber-400' : 'text-slate-200',
                  )}
                />
              </label>
            ))}
          </div>
        </fieldset>
        <label className="grid gap-2 text-sm font-bold">
          Отзыв
          <textarea
            name="text"
            className="input"
            defaultValue={mine?.text}
            maxLength={1500}
            placeholder="Расскажите о покупке"
            rows={5}
            required
          />
        </label>
        <Failure error={save.error} />
        <Button type="submit" disabled={save.isPending}>
          {mine ? 'Сохранить изменения' : 'Опубликовать'}
        </Button>
      </form>
    </Modal>
  )
}

export function Reviews({ id }: { id: number }) {
  const [edit, setEdit] = useState(false)
  const reviews = useQuery({
    queryKey: ['reviews', id],
    queryFn: () =>
      read(
        api.GET('/api/v1/products/{product_id}/reviews', { params: { path: { product_id: id } } }),
      ),
    staleTime: 0,
  })
  if (reviews.isPending) return <Loading />
  if (reviews.isError) return <Failure error={reviews.error} retry={reviews.refetch} />
  const { items, my_review_id, eligible } = reviews.data
  const mine = items.find((r) => r.id === my_review_id)
  return (
    <section id="reviews" className="mt-10 max-w-3xl">
      <div className="toolbar mb-5">
        <h2 className="subtitle">
          Отзывы <span className="text-muted">{items.length}</span>
        </h2>
        {eligible && (
          <Button variant="secondary" onClick={() => setEdit(true)}>
            {mine ? 'Изменить отзыв' : 'Оставить отзыв'}
          </Button>
        )}
      </div>
      {!eligible && (
        <p className="subtle pb-3">
          Отзыв можно оставить после получения товара. Продавцы не оценивают свои товары.
        </p>
      )}
      {items.map((item) => (
        <article key={item.id} className="border-t border-line py-5">
          <div className="toolbar">
            <p className="font-bold">
              {item.author}
              {item.id === my_review_id && (
                <span className="ml-2 text-xs text-brand">Ваш отзыв</span>
              )}
            </p>
            <time className="subtle" dateTime={item.created_at}>
              {date(item.created_at)}
            </time>
          </div>
          <div className="mt-2 mb-3">
            <Score stars={item.stars} />
          </div>
          <p className="whitespace-pre-line">{item.text}</p>
        </article>
      ))}
      {edit && <ReviewForm mine={mine} id={id} close={() => setEdit(false)} />}
    </section>
  )
}
