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

// Соседние вкладки получают метку сессии и сами запрашивают актуальную корзину.
const cartChannel =
  typeof BroadcastChannel === 'undefined' ? null : new BroadcastChannel('polka.cart')
let remoteChanges = 0
export const remoteCartRevision = () => remoteChanges

cartChannel?.addEventListener('message', ({ data }) => {
  if (!data || data !== sessionId()) return
  remoteChanges++
  void syncCart()
})

export function notifyCartChange() {
  cartChannel?.postMessage(sessionId())
}

export async function syncCart(cart?: Schema['CartSummary'], revision?: number) {
  // Первое чтение тоже может опоздать. Отменяем его даже при ещё пустом кеше.
  await Promise.all([
    queries.cancelQueries({ queryKey: ['cart'] }),
    queries.cancelQueries({ queryKey: ['cartPage'] }),
  ])
  // Пока шла запись, другая вкладка могла изменить корзину ещё раз.
  if (!cart || revision !== remoteChanges) return update('cart', 'cartPage')
  queries.setQueryData(['cart'], cart)
  await update('cartPage')
}

export function refreshProducts() {
  return update('products', 'product', 'recommendations', 'banner', 'cart', 'cartPage', 'history')
}
