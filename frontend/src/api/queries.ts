import { useSyncExternalStore } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, queries, read, subscribe, sessionId, type Schema } from './client'

export function useSessionId() {
  return useSyncExternalStore(subscribe, sessionId)
}

export function useSession() {
  return !!useSessionId()
}

export function useAccount() {
  const enabled = useSession()
  return useQuery({
    queryKey: ['account'],
    queryFn: () => read(api.GET('/api/v1/users/me')),
    enabled,
  })
}

export function useCategories() {
  return useQuery({
    queryKey: ['categories'],
    queryFn: () => read(api.GET('/api/v1/categories')),
    staleTime: Infinity,
  })
}

export function usePickup({ autoRefresh = false } = {}) {
  return useQuery({
    queryKey: ['pickup'],
    queryFn: () => read(api.GET('/api/v1/pickup-points')),
    staleTime: 0,
    // Следим за новыми пунктами, только пока покупатель выбирает адрес.
    refetchInterval: autoRefresh ? 10_000 : false,
  })
}

export function useCart() {
  const enabled = useSession()
  return useQuery({
    queryKey: ['cart'],
    queryFn: ({ signal }) => read(api.GET('/api/v1/cart', { signal })),
    enabled,
    refetchOnWindowFocus: 'always',
  })
}

export async function update(...keys: string[]) {
  await Promise.all(keys.map((key) => queries.invalidateQueries({ queryKey: [key] })))
}

export async function syncCart(cart?: Schema['CartSummary']) {
  if (!cart) return update('cart', 'cartPage')
  // Первое чтение при входе может завершиться позже добавления товара из гостевого режима.
  await queries.cancelQueries({ queryKey: ['cart'] })
  queries.setQueryData(['cart'], cart)
  await update('cartPage')
}

export function refreshProducts() {
  return update('products', 'product', 'recommendations', 'banner', 'cart', 'cartPage', 'history')
}
