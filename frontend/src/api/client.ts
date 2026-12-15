import createClient from 'openapi-fetch'
import { QueryClient } from '@tanstack/react-query'
import type { components, paths } from './schema'

export type Schema = components['schemas']
export type Product = Schema['ProductOut']
export type ManagedProduct = Schema['ManagedProduct']
export type User = Schema['Profile']
type Tokens = Schema['Tokens']

export const queries = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 20_000, refetchOnWindowFocus: true } },
})

const key = 'polka.session'
let tokens: Tokens | null = JSON.parse(sessionStorage.getItem(key) ?? 'null')
let session = 0
const listeners = new Set<() => void>()

export const signedIn = () => !!tokens

export function subscribe(callback: () => void) {
  listeners.add(callback)
  return () => {
    listeners.delete(callback)
  }
}

export function changeUser(next: Tokens | null) {
  ++session
  refreshing = undefined
  queries.clear()
  tokens = next
  if (next) sessionStorage.setItem(key, JSON.stringify(next))
  else sessionStorage.removeItem(key)
  listeners.forEach((fn) => fn())
}

type FailureBody = Schema['ApiProblem'] | Schema['CheckoutConflict']

export class ApiError extends Error {
  constructor(
    public status: number,
    public fields: string[],
    message: string,
    public cart?: Schema['CartSummary'],
  ) {
    super(message)
  }
}

async function ensureSuccess(response: Response) {
  if (response.ok) return response
  const body: FailureBody = await response.json().catch(() => ({}))
  const detail = typeof body.detail === 'string' ? body.detail : body.detail?.message
  const message =
    response.status === 413
      ? 'Файл слишком большой'
      : detail || 'Не удалось выполнить запрос. Попробуйте ещё раз'
  const fields = ('fields' in body && body.fields) || []
  const cart = typeof body.detail === 'object' ? body.detail?.cart : undefined
  throw new ApiError(response.status, fields, message, cart)
}

let refreshing: Promise<void> | undefined
async function renew(previous: Tokens) {
  const res = await fetch('/api/v1/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: previous.refresh_token }),
  })
  if (tokens !== previous) return
  if (!res.ok) {
    if (res.status === 401) changeUser(null)
    await ensureSuccess(res)
    return
  }
  const next: Tokens = await res.json()
  if (tokens !== previous) return
  tokens = next
  sessionStorage.setItem(key, JSON.stringify(next))
}

export async function authenticatedFetch(request: Request) {
  const startedBy = session
  const previous = tokens
  const url = new URL(request.url)
  if (!previous || ['/api/v1/auth/login', '/api/v1/auth/register'].includes(url.pathname)) {
    return ensureSuccess(await fetch(request))
  }
  request.headers.set('Authorization', 'Bearer ' + previous.access_token)
  const response = await fetch(request.clone())
  if (session !== startedBy) throw new DOMException('Сессия изменена', 'AbortError')
  if (response.status !== 401) return ensureSuccess(response)

  // Несколько запросов со старым JWT обменивают одноразовый токен только один раз.
  if (tokens === previous) {
    refreshing ??= renew(previous).finally(() => {
      if (session === startedBy) refreshing = undefined
    })
    await refreshing
  }
  if (session !== startedBy || !tokens) return ensureSuccess(response)
  request.headers.set('Authorization', 'Bearer ' + tokens.access_token)
  const retry = await fetch(request)
  if (session !== startedBy) throw new DOMException('Сессия изменена', 'AbortError')
  return ensureSuccess(retry)
}

export const api = createClient<paths>({ baseUrl: location.origin, fetch: authenticatedFetch })

export async function read<T>(request: Promise<{ data?: T }>) {
  const result = await request
  if (result.data === undefined) throw new Error('Не удалось получить данные')
  return result.data
}

export function errorText(error: unknown) {
  if (error instanceof ApiError) return error.message
  return 'Не удалось связаться с магазином. Проверьте соединение и повторите попытку.'
}
