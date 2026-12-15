import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { api, read, type ManagedProduct } from '../../api/client'
import { refreshProducts } from '../../api/queries'
import { Failure } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { Inventory } from '../../features/catalog/inventory'
import { Editor } from './editor'

function DeleteButton({ item }: { item: ManagedProduct }) {
  const [confirm, setConfirm] = useState(false)
  const remove = useMutation({
    mutationFn: () =>
      api.DELETE('/api/v1/seller/products/{product_id}', {
        params: { path: { product_id: item.id } },
      }),
    async onSuccess() {
      setConfirm(false)
      await refreshProducts()
    },
  })
  return (
    <>
      <Button
        variant="ghost"
        size="icon"
        aria-label="Удалить товар"
        className="text-rose-700"
        onClick={() => setConfirm(true)}
      >
        <Trash2 />
      </Button>
      {confirm && (
        <Modal
          title="Удалить товар?"
          description={
            '«' + item.name + '» исчезнет из каталога. История уже оплаченных заказов сохранится.'
          }
          close={() => {
            if (!remove.isPending) setConfirm(false)
          }}
        >
          <div className="grid gap-3">
            <Failure error={remove.error} />
            <Button variant="danger" disabled={remove.isPending} onClick={() => remove.mutate()}>
              Удалить
            </Button>
            <Button variant="muted" disabled={remove.isPending} onClick={() => setConfirm(false)}>
              Отмена
            </Button>
          </div>
        </Modal>
      )}
    </>
  )
}

export function ShopProducts() {
  const [active, setActive] = useState<ManagedProduct | 'new' | null>(null)
  const edit = useMutation({
    mutationFn: (product_id: number) =>
      read(api.GET('/api/v1/seller/products/{product_id}', { params: { path: { product_id } } })),
    onSuccess: setActive,
  })
  return (
    <>
      <Failure error={edit.error} />
      <Inventory
        mode="seller"
        create={
          <Button onClick={() => setActive('new')} disabled={edit.isPending}>
            <Plus />
            Новый товар
          </Button>
        }
        actions={(item) => (
          <>
            <Button variant="muted" disabled={edit.isPending} onClick={() => edit.mutate(item.id)}>
              <Pencil />
              Изменить
            </Button>
            <DeleteButton item={item} />
          </>
        )}
      />
      {active && (
        <Editor product={active === 'new' ? undefined : active} close={() => setActive(null)} />
      )}
    </>
  )
}
