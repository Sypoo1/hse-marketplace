import { useState, useRef, useEffect } from 'react'
import { useMutation } from '@tanstack/react-query'
import { ImagePlus } from 'lucide-react'
import { api, authenticatedFetch, read, type ManagedProduct, type Schema } from '../../api/client'
import { refreshProducts, useCategories } from '../../api/queries'
import { Failure } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Field, value } from '../../components/ui/field'
import { Modal } from '../../components/ui/dialog'

function productData(data: FormData): Schema['ProductCreate'] {
  return {
    name: value(data, 'name'),
    description: value(data, 'description'),
    price: Math.round(Number(data.get('price')) * 100),
    stock: Number(data.get('stock')),
    category_id: Number(data.get('category_id')),
    is_published: data.has('is_published'),
  }
}

async function upload(id: number, file: File) {
  const body = new FormData()
  body.set('file', file)
  const url = new URL('/api/v1/seller/products/' + id + '/image', location.origin)
  await authenticatedFetch(new Request(url, { method: 'PUT', body }))
}

function ImageInput({ current }: { current?: string | null }) {
  const [file, setFile] = useState<File>()
  const [preview, setPreview] = useState<string>()
  useEffect(() => {
    if (!file) {
      setPreview(undefined)
      return
    }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])
  const source = preview || current
  return (
    <div className="flex items-center gap-4">
      <div className="grid size-16 shrink-0 place-items-center overflow-hidden rounded-xl bg-soft">
        {source ? (
          <img alt="Предпросмотр товара" className="size-full object-contain" src={source} />
        ) : (
          <ImagePlus className="text-muted" />
        )}
      </div>
      <label className="grid min-w-0 flex-1 gap-1 text-sm font-bold">
        Фото товара
        <input
          type="file"
          name="file"
          accept="image/png,image/jpeg,image/webp"
          className="min-w-0 text-xs font-medium text-muted file:mr-2 file:cursor-pointer file:rounded-lg file:bg-tint file:px-3 file:py-2 file:font-bold file:text-brand"
          onChange={(event) => {
            const file = event.target.files?.[0]
            event.target.setCustomValidity(
              file && file.size > 5 * 1024 * 1024 ? 'Размер файла не должен превышать 5 МБ' : '',
            )
            setFile(file)
          }}
        />
        <span className="text-xs font-medium text-muted">JPEG, PNG или WebP до 5 МБ</span>
      </label>
    </div>
  )
}

// При неудачной загрузке фото повторное сохранение продолжит работу с тем же черновиком.
function useProductSave(initial: ManagedProduct | undefined, close: () => void) {
  const current = useRef(initial)
  const save = useMutation({
    mutationFn: async (data: FormData) => {
      const fields = productData(data)
      if (!current.current) {
        current.current = await read(
          api.POST('/api/v1/seller/products', { body: { ...fields, is_published: false } }),
        )
      }
      const saved = current.current
      const file = data.get('file')
      if (file instanceof File && file.size) await upload(saved.id, file)
      const changes = changedFields(saved, fields)
      if (Object.keys(changes).length) {
        await api.PATCH('/api/v1/seller/products/{product_id}', {
          params: { path: { product_id: saved.id } },
          body: changes,
        })
      }
    },
    onSuccess: close,
    onSettled: refreshProducts,
  })
  return { save, hasDraft: !initial && !!current.current }
}

function changedFields(original: ManagedProduct, fields: Schema['ProductCreate']) {
  // Оставляем фактический остаток, если за время редактирования прошла покупка.
  const patch: Schema['ProductPatch'] = {}
  if (original.name !== fields.name) patch.name = fields.name
  if (original.description !== fields.description) patch.description = fields.description
  if (original.price !== fields.price) patch.price = fields.price
  if (original.stock !== fields.stock) patch.stock = fields.stock
  if (original.category.id !== fields.category_id) patch.category_id = fields.category_id
  if (original.is_published !== fields.is_published) patch.is_published = fields.is_published
  return patch
}

export function Editor({ product, close }: { product?: ManagedProduct; close: () => void }) {
  const categories = useCategories()
  const { save, hasDraft } = useProductSave(product, close)
  const { error, isPending } = save
  return (
    <Modal
      title={product ? 'Редактировать товар' : 'Новый товар'}
      close={() => {
        if (!isPending) close()
      }}
      wide
    >
      <form
        className="grid gap-4"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate(new FormData(event.currentTarget))
        }}
      >
        <Field
          name="name"
          label="Название"
          maxLength={120}
          defaultValue={product?.name}
          error={error}
        />
        <label className="grid gap-1.5 text-sm font-bold">
          Категория
          <select
            required
            name="category_id"
            className="input"
            key={categories.data?.length}
            defaultValue={product?.category.id ?? ''}
          >
            <option value="" disabled>
              Выберите категорию
            </option>
            {categories.data?.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <Failure error={categories.error} retry={categories.refetch} />
        <label className="grid gap-1.5 text-sm font-bold">
          Описание
          <textarea
            className="input"
            name="description"
            rows={3}
            required
            maxLength={4000}
            defaultValue={product?.description}
          />
        </label>
        <div className="grid grid-cols-2 gap-3">
          <Field
            name="price"
            type="number"
            label="Цена, ₽"
            min="0.01"
            max="1000000"
            step="0.01"
            defaultValue={product ? product.price / 100 : ''}
            error={error}
          />
          <Field
            name="stock"
            type="number"
            label="Остаток, шт."
            min="0"
            max="1000000"
            defaultValue={product?.stock ?? 0}
            error={error}
          />
        </div>
        <ImageInput current={product?.image_url} />
        <label className="flex items-center gap-2 text-sm font-bold">
          <input
            type="checkbox"
            name="is_published"
            defaultChecked={product?.is_published ?? true}
          />
          Опубликовать на витрине
        </label>
        {product?.is_hidden && (
          <p className="subtle">
            Администратор скрыл товар. Изменения сохранятся, но карточка останется скрытой.
          </p>
        )}
        {hasDraft && error && (
          <p className="subtle">Черновик сохранён. Повторная попытка обновит эту же карточку.</p>
        )}
        <Failure error={error} />
        <Button type="submit" disabled={isPending}>
          {isPending ? 'Сохраняем…' : 'Сохранить товар'}
        </Button>
      </form>
    </Modal>
  )
}
