import {
  createRootRoute,
  createRoute,
  createRouter,
  lazyRouteComponent,
  Link,
} from '@tanstack/react-router'
import { Empty, Loading } from '../components/common/feedback'
import { Button } from '../components/ui/button'
import { Access, Gate } from '../features/account/access'
import { parseFilters } from '../features/catalog/filters'
import { StoreLayout } from '../layouts/store'
import { parseSection } from '../layouts/workspace'
import { Home } from './store/home'
import { Catalog } from './store/catalog'
import { ProductPage } from './store/product'
import { Cart } from './store/cart'
import { Checkout } from './store/checkout'
import { Order, Orders } from './store/orders'
import { Profile } from './store/profile'

const root = createRootRoute({
  component: () => (
    <Access>
      <StoreLayout />
    </Access>
  ),
  notFoundComponent: () => (
    <Empty title="Страница не найдена">
      <Button asChild>
        <Link to="/">На главную</Link>
      </Button>
    </Empty>
  ),
  errorComponent: () => (
    <Empty title="Не удалось открыть страницу">
      <Button onClick={() => location.reload()}>Обновить</Button>
    </Empty>
  ),
})
const getParentRoute = () => root
const home = createRoute({ getParentRoute, path: '/', component: Home })
const catalog = createRoute({
  getParentRoute,
  path: '/catalog',
  validateSearch: parseFilters,
  component: Catalog,
})
const product = createRoute({
  getParentRoute,
  path: '/products/$id',
  component: () => <ProductPage id={Number(product.useParams().id)} />,
})
const cart = createRoute({
  getParentRoute,
  path: '/cart',
  component: () => <Gate>{() => <Cart />}</Gate>,
})
const checkout = createRoute({
  getParentRoute,
  path: '/checkout',
  component: () => <Gate>{(user) => <Checkout user={user} />}</Gate>,
})
const orders = createRoute({
  getParentRoute,
  path: '/orders',
  component: () => <Gate>{() => <Orders />}</Gate>,
})
const order = createRoute({ getParentRoute, path: '/orders/$id', component: OrderPage })
const profile = createRoute({
  getParentRoute,
  path: '/profile',
  component: () => <Gate>{(user) => <Profile user={user} />}</Gate>,
})
const seller = createRoute({
  getParentRoute,
  path: '/seller',
  validateSearch: parseSection,
  component: lazyRouteComponent(() => import('./seller')),
})
const admin = createRoute({
  getParentRoute,
  path: '/admin',
  validateSearch: parseSection,
  component: lazyRouteComponent(() => import('./admin')),
})

function OrderPage() {
  const id = Number(order.useParams().id)
  return <Gate>{() => <Order id={id} />}</Gate>
}

export const router = createRouter({
  routeTree: root.addChildren([
    home,
    catalog,
    product,
    cart,
    checkout,
    orders,
    order,
    profile,
    seller,
    admin,
  ]),
  defaultPendingComponent: Loading,
  scrollRestoration: true,
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}
