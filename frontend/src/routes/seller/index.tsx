import { Gate } from '../../features/account/access'
import { Sales } from '../../features/orders/sales'
import { Workspace } from '../../layouts/workspace'
import { ShopProducts } from './products'

export default function Seller() {
  return (
    <Gate role="seller">
      {(user) => (
        <Workspace
          title={user.seller?.name ?? 'Мой магазин'}
          sections={[
            { id: 'products', label: 'Товары', content: <ShopProducts /> },
            { id: 'orders', label: 'Заказы', content: <Sales /> },
          ]}
        />
      )}
    </Gate>
  )
}
