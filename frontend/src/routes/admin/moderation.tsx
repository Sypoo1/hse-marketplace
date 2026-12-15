import { useMutation } from '@tanstack/react-query'
import { Eye, EyeOff } from 'lucide-react'
import { api, type ManagedProduct } from '../../api/client'
import { refreshProducts } from '../../api/queries'
import { Failure } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Inventory } from '../../features/catalog/inventory'

function Visibility({ item }: { item: ManagedProduct }) {
  const toggle = useMutation({
    mutationFn: () =>
      api.PATCH('/api/v1/admin/products/{product_id}', {
        params: { path: { product_id: item.id } },
        body: { is_hidden: !item.is_hidden },
      }),
    onSuccess: refreshProducts,
  })
  return (
    <div className="grid gap-1">
      <Button
        variant={item.is_hidden ? 'secondary' : 'muted'}
        disabled={toggle.isPending}
        onClick={() => toggle.mutate()}
      >
        {item.is_hidden ? (
          <>
            <Eye />
            Снять ограничение
          </>
        ) : (
          <>
            <EyeOff />
            Скрыть товар
          </>
        )}
      </Button>
      <Failure error={toggle.error} />
    </div>
  )
}

export function Moderation() {
  return <Inventory mode="admin" actions={(item) => <Visibility item={item} />} />
}
