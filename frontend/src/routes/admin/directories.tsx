import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { MapPin, Plus, Store } from 'lucide-react'
import { api, ApiError, read } from '../../api/client'
import { usePickup, update } from '../../api/queries'
import { Empty, Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { Field, value } from '../../components/ui/field'

type Directory = 'sellers' | 'pickup'

function AddEntry({ kind, close }: { kind: Directory; close: () => void }) {
  const shop = kind === 'sellers'
  const save = useMutation({
    mutationFn: async (data: FormData) => {
      const name = value(data, 'name')
      if (shop)
        await api.POST('/api/v1/admin/sellers', { body: { name, login: value(data, 'login') } })
      else
        await api.POST('/api/v1/admin/pickup-points', {
          body: { name, address: value(data, 'address') },
        })
    },
    async onSuccess() {
      await update(kind, ...(shop ? ['account'] : []))
      close()
    },
  })
  const { isPending, error } = save
  return (
    <Modal
      title={shop ? 'Новый магазин' : 'Новый пункт выдачи'}
      description={
        shop
          ? 'Укажите логин зарегистрированного покупателя. Он получит доступ к кабинету магазина.'
          : undefined
      }
      close={() => {
        if (!isPending) close()
      }}
    >
      <form
        className="grid gap-4"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate(new FormData(event.currentTarget))
        }}
      >
        <Field name="name" label="Название" maxLength={80} error={error} />
        {shop ? (
          <Field
            name="login"
            label="Логин владельца"
            minLength={3}
            maxLength={40}
            autoComplete="off"
            error={error}
          />
        ) : (
          <Field name="address" label="Адрес" maxLength={200} error={error} />
        )}
        {error instanceof ApiError && error.status === 409 ? (
          <p role="alert" className="text-sm text-rose-700">
            {shop
              ? 'У этого покупателя уже есть магазин или название занято.'
              : 'Пункт с таким названием и адресом уже существует.'}
          </p>
        ) : (
          <Failure error={error} />
        )}
        <Button type="submit" disabled={isPending}>
          {shop ? 'Подключить магазин' : 'Сохранить пункт'}
        </Button>
      </form>
    </Modal>
  )
}

export function DirectoryList({ kind }: { kind: Directory }) {
  const [adding, setAdding] = useState(false)
  const shop = kind === 'sellers'
  const sellers = useQuery({
    queryKey: ['sellers'],
    queryFn: () => read(api.GET('/api/v1/admin/sellers')),
    enabled: shop,
    staleTime: 0,
  })
  const pickup = usePickup()
  const list = shop ? sellers : pickup
  const title = shop ? 'Магазины' : 'Пункты выдачи'
  const Icon = shop ? Store : MapPin
  return (
    <section className="max-w-4xl">
      <div className="toolbar mb-5">
        <h2 className="subtitle">{title}</h2>
        <Button onClick={() => setAdding(true)}>
          <Plus />
          {shop ? 'Добавить магазин' : 'Добавить пункт'}
        </Button>
      </div>
      {list.isPending ? (
        <Loading />
      ) : list.isError ? (
        <Failure error={list.error} retry={list.refetch} />
      ) : list.data.length ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {list.data.map((item) => (
            <article key={item.id} className="panel flex min-w-0 items-center gap-4">
              <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-tint text-brand">
                <Icon className="size-5" />
              </span>
              <div className="min-w-0">
                <h3 className="mb-1 text-lg">{item.name}</h3>
                <p className="subtle">
                  {'address' in item && typeof item.address === 'string'
                    ? item.address
                    : 'Магазин № ' + item.id}
                </p>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <Empty title={shop ? 'Магазинов пока нет' : 'Пунктов выдачи пока нет'} />
      )}
      {adding && <AddEntry kind={kind} close={() => setAdding(false)} />}
    </section>
  )
}
