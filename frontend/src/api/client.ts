import createClient from 'openapi-fetch'
import { QueryClient } from '@tanstack/react-query'
import type { components, paths } from './schema'

export type Schema = components['schemas']
export type Product = Schema['ProductOut']
export type ManagedProduct = Schema['ManagedProduct']
export type User = Schema['Profile']

export const queries = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 20_000, refetchOnWindowFocus: true } },
})

// Общий для вкладок идентификатор выбирает HttpOnly cookie. Токены в Web Storage не пишем.
const sessionKey = 'polka.browser'
sessionStorage.removeItem('polka.session')
sessionStorage.removeItem('polka.tab')

interface Session {
  id: string
  access?: string
  renewal?: Promise<void>
}

function storedId() {
  const id = localStorage.getItem(sessionKey)
  return id && /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id) ? id : null
}

const saved = storedId()
let session: Session | null = saved ? { id: saved } : null
const listeners = new Set<() => void>()

export const sessionId = () => session?.id ?? null

export function subscribe(callback: () => void) {
  listeners.add(callback)
  return () => {
    listeners.delete(callback)
  }
}

function applySession(next: Session | null) {
  if (session || !next) sessionStorage.removeItem('polka.pickup')
  session = next
  queries.clear()
  listeners.forEach((fn) => fn())
}

function syncSession() {
  // Читаем последнее значение, даже если события входа и выхода пришли с задержкой.
  const id = storedId()
  if (id !== sessionId()) applySession(id ? { id } : null)
}

addEventListener('storage', (event) => {
  if (event.key === sessionKey || event.key === null) syncSession()
})
addEventListener('pageshow', syncSession)

export function changeUser(next: Session | null) {
  if (next) localStorage.setItem(sessionKey, next.id)
  else if (sessionId() === storedId()) localStorage.removeItem(sessionKey)
  else return syncSession()
  applySession(next)
}

type FailureBody = Schema['ApiProblem'] | Schema['CheckoutConflict']

export class ApiError extends Error {
  readonly status: number
  readonly fields: string[]
  readonly cart?: Schema['CartSummary']

  constructor(status: number, fields: string[], message: string, cart?: Schema['CartSummary']) {
    super(message)
    this.status = status
    this.fields = fields
    this.cart = cart
  }
}

async function ensureSuccess(response: Response) {
  if (response.ok) return response
  const parsed = await response.json().catch(() => null)
  const body: Partial<FailureBody> = parsed && typeof parsed === 'object' ? parsed : {}
  const detail = typeof body.detail === 'string' ? body.detail : body.detail?.message
  const message =
    response.status === 413
      ? 'Файл слишком большой'
      : detail || 'Не удалось выполнить запрос. Попробуйте ещё раз'
  const fields = 'fields' in body && Array.isArray(body.fields) ? body.fields : []
  const cart = typeof body.detail === 'object' ? body.detail?.cart : undefined
  throw new ApiError(response.status, fields, message, cart)
}

function requireCurrent(started: Session | null) {
  if (session !== started || storedId() !== sessionId())
    throw new DOMException('Сессия изменена', 'AbortError')
}

async function renew(started: Session) {
  // После каждого обмена сервер заменяет cookie. Следующая вкладка должна получить новую.
  await navigator.locks.request('polka.refresh', async () => {
    requireCurrent(started)
    const res = await fetch('/api/v1/auth/browser/refresh', {
      method: 'POST',
      headers: { 'X-Polka-Tab': started.id },
    })
    requireCurrent(started)
    if (res.status === 401) changeUser(null)
    await ensureSuccess(res)
    const next: Schema['AccessToken'] = await res.json()
    requireCurrent(started)
    started.access = next.access_token
  })
}

// Параллельные запросы одной страницы ждут один и тот же обмен.
function refreshOnce(started: Session) {
  started.renewal ??= renew(started).finally(() => {
    started.renewal = undefined
  })
  return started.renewal
}

export async function authenticatedFetch(request: Request) {
  const started = session
  const url = new URL(request.url)
  if (url.origin !== location.origin) throw new Error('Внешний адрес API')
  if (!started || ['/api/v1/auth/browser/login', '/api/v1/auth/register'].includes(url.pathname)) {
    return ensureSuccess(await fetch(request))
  }
  if (!started.access) await refreshOnce(started)
  requireCurrent(started)
  const previous = started.access
  request.headers.set('Authorization', 'Bearer ' + previous)
  if (url.pathname.startsWith('/api/v1/auth/')) request.headers.set('X-Polka-Tab', started.id)
  const response = await fetch(request.clone())
  requireCurrent(started)
  if (response.status !== 401) return ensureSuccess(response)

  if (started.access === previous) await refreshOnce(started)
  requireCurrent(started)
  request.headers.set('Authorization', 'Bearer ' + started.access)
  const retry = await fetch(request)
  requireCurrent(started)
  if (retry.status === 401) changeUser(null)
  return ensureSuccess(retry)
}

export const api = createClient<paths>({ baseUrl: location.origin, fetch: authenticatedFetch })

export async function signIn(body: Schema['Credentials']) {
  const id = crypto.randomUUID()
  const previous = session
  const result = await read(
    api.POST('/api/v1/auth/browser/login', {
      params: { header: { 'X-Polka-Tab': id } },
      body,
    }),
  )
  requireCurrent(previous)
  changeUser({ id, access: result.access_token })
}

export async function read<T>(request: Promise<{ data?: T }>) {
  const result = await request
  if (result.data === undefined) throw new Error('Не удалось получить данные')
  return result.data
}

export function errorText(error: unknown) {
  if (error instanceof ApiError) return error.message
  return 'Не удалось связаться с магазином. Проверьте соединение и повторите попытку.'
}
