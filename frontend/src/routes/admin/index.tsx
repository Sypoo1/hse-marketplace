import { Gate } from '../../features/account/access'
import { MarketplaceOrders } from '../../features/orders/sales'
import { Workspace } from '../../layouts/workspace'

export default function Admin() {
  return (
    <Gate role="admin">
      {() => (
        <Workspace title="Управление площадкой" sections={{ Заказы: <MarketplaceOrders /> }} />
      )}
    </Gate>
  )
}
