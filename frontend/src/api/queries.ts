import { useSyncExternalStore } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, queries, read, subscribe, signedIn } from './client'

export function useSession() {
  return useSyncExternalStore(subscribe, signedIn)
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

export function usePickup() {
  return useQuery({ queryKey: ['pickup'], queryFn: () => read(api.GET('/api/v1/pickup-points')) })
}

export function useCart() {
  const enabled = useSession()
  return useQuery({
    queryKey: ['cart'],
    queryFn: () => read(api.GET('/api/v1/cart')),
    enabled,
    refetchOnWindowFocus: 'always',
  })
}

export async function update(...keys: string[]) {
  await Promise.all(keys.map((key) => queries.invalidateQueries({ queryKey: [key] })))
}

export function refreshProducts() {
  return update('products', 'product', 'recommendations', 'banner', 'cart', 'cartPage', 'history')
}
