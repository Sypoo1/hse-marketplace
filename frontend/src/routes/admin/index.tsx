import { Gate } from '../../features/account/access'
import { MarketplaceOrders } from '../../features/orders/sales'
import { Workspace } from '../../layouts/workspace'
import { DirectoryList } from './directories'

export default function Admin() {
  return (
    <Gate role="admin">
      {() => (
        <Workspace
          title="Управление площадкой"
          sections={{
            Магазины: <DirectoryList key="sellers" kind="sellers" />,
            'Пункты выдачи': <DirectoryList key="pickup" kind="pickup" />,
            Заказы: <MarketplaceOrders />,
          }}
        />
      )}
    </Gate>
  )
}
