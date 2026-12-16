import { Link, Outlet, useLocation, useNavigate, useSearch } from '@tanstack/react-router'
import {
  BookOpen,
  Dumbbell,
  Grid2x2,
  Headphones,
  House,
  Package,
  Search,
  ShieldCheck,
  ShoppingBag,
  ShoppingCart,
  Sparkles,
  Store,
  UserRound,
} from 'lucide-react'
import { useAccount, useCart, useCategories, useSession } from '../api/queries'
import { Button } from '../components/ui/button'
import { value } from '../components/ui/field'
import { useSignIn } from '../features/account/access'
import { PickupLink } from '../features/cart/pickup'

const icons: Record<string, typeof Headphones> = {
  Электроника: Headphones,
  Дом: House,
  Аксессуары: ShoppingBag,
  Спорт: Dumbbell,
  Канцелярия: BookOpen,
  Красота: Sparkles,
}

function Brand() {
  return (
    <Link
      to="/"
      className="flex shrink-0 items-center gap-2 text-[26px] font-extrabold tracking-[-.065em] sm:text-[30px]"
      aria-label="Полка — на главную"
    >
      <img alt="" src="/polka.svg" className="size-8 sm:size-9.5" />
      Полка
    </Link>
  )
}

function SearchBox() {
  const navigate = useNavigate()
  const search = useSearch({ strict: false })
  const query = typeof search.q === 'string' ? search.q : ''
  return (
    <form
      role="search"
      className="order-last col-span-full flex h-11 min-w-0 items-center rounded-[14px] border-2 border-brand bg-white p-0.5 focus-within:ring-4 focus-within:ring-tint sm:h-12 md:order-none md:col-span-1"
      onSubmit={(event) => {
        event.preventDefault()
        const q = value(new FormData(event.currentTarget), 'query')
        void navigate({ to: '/catalog', search: q ? { q } : {} })
      }}
    >
      <input
        type="search"
        placeholder="Найти на Полке"
        name="query"
        aria-label="Поиск товаров"
        className="h-full min-w-0 flex-1 px-3 text-base outline-none placeholder:text-muted focus-visible:outline-none"
        key={query}
        defaultValue={query}
        maxLength={120}
      />
      <Button type="submit" className="h-full rounded-[10px] px-4 sm:px-5" aria-label="Найти">
        <Search className="size-5.5" />
      </Button>
    </form>
  )
}

function AccountLinks() {
  const { data: user } = useAccount()
  const active = useSession()
  const open = useSignIn()
  const cart = useCart()
  const count = cart.data?.total_quantity ?? 0
  const item =
    'relative grid max-w-24 justify-items-center gap-1 text-[11px] font-bold transition-colors hover:text-brand sm:text-xs [&.active]:text-brand'
  return (
    <div className="col-end-[-1] ml-auto flex items-center justify-end gap-3 sm:gap-6 lg:gap-8">
      {!active ? (
        <button type="button" onClick={() => open()} className={item}>
          <UserRound className="size-5.5 sm:size-6" />
          Войти
        </button>
      ) : (
        <Link to="/profile" className={item}>
          <UserRound className="size-5.5 sm:size-6" />
          <span className="max-w-16 truncate sm:max-w-20">{user?.first_name || 'Профиль'}</span>
        </Link>
      )}
      <Link to="/orders" className={item}>
        <Package className="size-5.5 sm:size-6" />
        Заказы
      </Link>
      <Link to="/cart" className={item}>
        <ShoppingCart className="size-5.5 sm:size-6" />
        Корзина
        {count > 0 && (
          <span className="absolute -top-2 -right-0.5 min-w-5 rounded-full bg-brand px-1 text-center text-xs leading-5 text-white ring-2 ring-white">
            {count > 99 ? '99+' : count}
          </span>
        )}
      </Link>
    </div>
  )
}

export function Workspaces() {
  const { data: user } = useAccount()
  return (
    <>
      {user?.seller && (
        <Link className="link shrink-0 gap-1.5 text-sm" to="/seller">
          <Store className="size-4" />
          Мой магазин
        </Link>
      )}
      {user?.is_admin && (
        <Link className="link shrink-0 gap-1.5 text-sm" to="/admin">
          <ShieldCheck className="size-4" />
          Управление
        </Link>
      )}
    </>
  )
}

function Navigation() {
  const categories = useCategories()
  return (
    <nav
      className="wrap grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-2 pt-1 pb-4 text-sm font-semibold md:flex md:gap-7 lg:gap-8"
      aria-label="Каталог и пункты выдачи"
    >
      <Link to="/catalog" className="link w-fit shrink-0 md:hidden">
        <Grid2x2 className="size-4" />
        Каталог
      </Link>
      <div className="scroller order-last col-span-full flex min-w-0 items-center gap-5 py-1 md:order-none md:gap-7 lg:gap-8">
        <Workspaces />
        {categories.data?.map((item) => {
          const Icon = icons[item.name] ?? Grid2x2
          return (
            <Link
              key={item.id}
              to="/catalog"
              search={{ category_id: item.id }}
              className="flex shrink-0 items-center gap-1.5 text-slate-600 hover:text-brand [&.active]:text-brand"
            >
              <Icon className="size-4.5" strokeWidth={1.8} />
              {item.name}
            </Link>
          )
        })}
      </div>
      <div className="ml-auto shrink-0">
        <PickupLink />
      </div>
    </nav>
  )
}

export function StoreLayout() {
  const workspace = useLocation({
    select: ({ pathname }) => pathname === '/seller' || pathname === '/admin',
  })
  return (
    <>
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-md">
        <div className="wrap grid grid-cols-[auto_1fr] items-center gap-x-3 gap-y-3 py-4 sm:py-5 md:grid-cols-[auto_auto_minmax(0,1fr)_auto] lg:gap-5">
          <Brand />
          <Button asChild size="lg" className="hidden md:inline-flex lg:ml-3">
            <Link to="/catalog">
              <Grid2x2 className="size-5" />
              Каталог
            </Link>
          </Button>
          {!workspace && <SearchBox />}
          <AccountLinks />
        </div>
      </header>
      {!workspace && <Navigation />}
      <main className="wrap flex-1 pt-2 pb-14">
        <Outlet />
      </main>
      <footer className="border-t border-line">
        <div className="wrap toolbar py-7">
          <Brand />
          <nav className="flex flex-wrap gap-5 text-sm font-semibold text-muted">
            <Link className="hover:text-brand" to="/catalog">
              Каталог
            </Link>
            <Link className="hover:text-brand" to="/orders">
              Мои заказы
            </Link>
            <Link className="hover:text-brand" to="/profile">
              Профиль
            </Link>
            <Workspaces />
          </nav>
        </div>
      </footer>
    </>
  )
}
