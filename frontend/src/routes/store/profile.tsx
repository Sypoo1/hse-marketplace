import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { Package } from 'lucide-react'
import { api, read, type User } from '../../api/client'
import { Failure, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Security } from '../../features/account/security'
import { ProductGrid } from '../../features/catalog/products'
import { Workspaces } from '../../layouts/store'

export function Profile({ user }: { user: User }) {
  const history = useQuery({
    queryKey: ['history'],
    queryFn: () => read(api.GET('/api/v1/users/me/views')),
    staleTime: 0,
  })
  return (
    <>
      <h1 className="title mb-6">Мой профиль</h1>
      <div className="panel toolbar mb-10">
        <div className="grid min-w-0 gap-4">
          <div>
            <h2 className="subtitle mb-1">
              {user.first_name} {user.last_name}
            </h2>
            <p className="subtle">@{user.login}</p>
          </div>
          <div className="flex flex-wrap gap-4">
            <Button asChild variant="secondary">
              <Link to="/orders">
                <Package />
                Мои заказы
              </Link>
            </Button>
            <Workspaces />
          </div>
        </div>
        <Security />
      </div>
      <h2 className="subtitle mb-5">Вы смотрели</h2>
      {history.isPending ? (
        <Loading />
      ) : history.isError ? (
        <Failure error={history.error} retry={history.refetch} />
      ) : history.data.length ? (
        <ProductGrid products={history.data.map((view) => view.product)} />
      ) : (
        <p className="subtle">Здесь появятся товары, которые вы открывали после входа.</p>
      )}
    </>
  )
}
