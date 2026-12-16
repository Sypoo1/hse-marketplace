import { Gate } from '../../features/account/access'
import { MarketplaceOrders } from '../../features/orders/sales'
import { Workspace } from '../../layouts/workspace'
import { DirectoryList } from './directories'
import { Moderation } from './moderation'
import { BannerSettings } from './banner'

export default function Admin() {
  return (
    <Gate role="admin">
      {() => (
        <Workspace
          title="Управление площадкой"
          sections={[
            {
              id: 'shops',
              label: 'Магазины',
              content: <DirectoryList key="sellers" kind="sellers" />,
            },
            {
              id: 'pickup',
              label: 'Пункты выдачи',
              content: <DirectoryList key="pickup" kind="pickup" />,
            },
            { id: 'products', label: 'Товары', content: <Moderation /> },
            { id: 'orders', label: 'Заказы', content: <MarketplaceOrders /> },
            { id: 'banner', label: 'Баннер', content: <BannerSettings /> },
          ]}
        />
      )}
    </Gate>
  )
}
