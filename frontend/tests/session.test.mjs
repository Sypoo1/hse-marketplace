import assert from 'node:assert/strict'
import test from 'node:test'

// Используем встроенные Request и Response. Реальные cookie проверяют тесты FastAPI.
globalThis.location = new URL('http://localhost:8080')
function storageFor(map) {
  return {
    getItem: (key) => map.get(key) ?? null,
    setItem: (key, value) => map.set(key, value),
    removeItem: (key) => map.delete(key),
  }
}
const storage = new Map()
const perTab = new Map([
  ['polka.session', 'old format'],
  ['polka.tab', 'old tab'],
])
Object.defineProperty(globalThis, 'localStorage', { value: storageFor(storage) })
Object.defineProperty(globalThis, 'sessionStorage', { value: storageFor(perTab) })
const events = new EventTarget()
globalThis.addEventListener = events.addEventListener.bind(events)
function storageChanged(key = 'polka.browser') {
  events.dispatchEvent(Object.assign(new Event('storage'), { key }))
}

// В Node 22 нет Web Locks. В тесте выдаём одну блокировку в порядке запросов.
let queue = Promise.resolve()
Object.defineProperty(navigator, 'locks', {
  value: {
    request(name, callback) {
      assert.equal(name, 'polka.refresh')
      const pending = queue.then(callback)
      queue = pending.catch(() => {})
      return pending
    },
  },
})
const { api, authenticatedFetch, changeUser, queries, signIn, sessionId } =
  await import('../src/api/client.ts')

const request = () => new Request(new URL('/api/v1/users/me', location))
const expired = () => Response.json({ detail: 'Войдите заново' }, { status: 401 })
const access = () => Response.json({ access_token: 'fresh', token_type: 'bearer' })

test.afterEach(() => changeUser(null))

test('ошибка входа не сохраняет пароль и не запускает обмен cookie', async (t) => {
  const mock = t.mock.method(globalThis, 'fetch', async () => expired())
  await assert.rejects(signIn({ login: 'user', password: 'wrong-password' }), { status: 401 })
  assert.equal(mock.mock.callCount(), 1)
  assert.equal(sessionId(), null)
  assert.equal(storage.size, 0)
})

test('ошибка от прокси сохраняет код ответа даже без JSON-объекта', async (t) => {
  const mock = t.mock.method(
    globalThis,
    'fetch',
    async () => new Response('Error', { status: 502 }),
  )
  mock.mock.mockImplementationOnce(async () => Response.json(null, { status: 503 }))
  await assert.rejects(authenticatedFetch(request()), { status: 503 })
  await assert.rejects(authenticatedFetch(request()), { status: 502 })
})

test('после входа в хранилище есть только метка сессии, при выходе кеш очищен', async (t) => {
  assert.equal(perTab.size, 0)
  let tab
  t.mock.method(globalThis, 'fetch', async (req) => {
    assert.equal(new URL(req.url).pathname, '/api/v1/auth/browser/login')
    tab = req.headers.get('X-Polka-Tab')
    assert.ok(tab)
    return access()
  })
  await signIn({ login: 'user', password: 'sample-password' })
  assert.deepEqual([...storage], [['polka.browser', tab]])
  assert.ok(sessionId())
  perTab.set('polka.pickup', '1')
  queries.setQueryData(['cart'], { total_quantity: 5 })
  changeUser(null)
  assert.equal(storage.size, 0)
  assert.equal(perTab.size, 0)
  assert.equal(queries.getQueryData(['cart']), undefined)
})

test('перезагрузка и параллельные 401 требуют одного обмена на группу запросов', async (t) => {
  let renewals = 0
  let requests = 0
  const tab = crypto.randomUUID()
  t.mock.method(globalThis, 'fetch', async (req, options) => {
    if (req === '/api/v1/auth/browser/refresh') {
      assert.equal(options.headers['X-Polka-Tab'], tab)
      assert.equal(options.body, undefined)
      renewals++
      return access()
    }
    requests++
    if (req.headers.get('Authorization') === 'Bearer expired') return expired()
    assert.equal(req.headers.get('Authorization'), 'Bearer fresh')
    return Response.json({})
  })
  for (const token of [undefined, 'expired']) {
    changeUser({ id: tab, access: token })
    await Promise.all(Array.from({ length: 5 }, () => authenticatedFetch(request())))
  }
  assert.equal(renewals, 2)
  assert.equal(requests, 15)
})

test('отозванная cookie завершает сеанс, сетевой сбой его сохраняет', async (t) => {
  changeUser({ id: crypto.randomUUID() })
  const mock = t.mock.method(globalThis, 'fetch', async () => expired())
  mock.mock.mockImplementationOnce(async () => new Response(null, { status: 503 }))
  await assert.rejects(authenticatedFetch(request()), { status: 503 })
  assert.ok(sessionId())
  await assert.rejects(authenticatedFetch(request()), { status: 401 })
  assert.equal(sessionId(), null)
})

test('после смены аккаунта поздний ответ не восстанавливает старую сессию', async (t) => {
  const pending = Promise.withResolvers()
  const started = Promise.withResolvers()
  const mock = t.mock.method(globalThis, 'fetch', () => {
    started.resolve()
    return pending.promise
  })
  changeUser({ id: crypto.randomUUID() })
  const result = authenticatedFetch(request())
  await started.promise
  const tab = crypto.randomUUID()
  changeUser({ id: tab, access: 'different' })
  pending.resolve(access())
  await assert.rejects(result, { name: 'AbortError' })
  assert.equal(storage.get('polka.browser'), tab)
  await assert.rejects(authenticatedFetch(new Request('https://example.org')), /Внешний/)
  assert.equal(mock.mock.callCount(), 1)
})

test('при обновлении сессии заказ повторяется с прежним ключом и телом', async (t) => {
  const key = crypto.randomUUID()
  const body = { pickup_point_id: 1, cart_version: 'a'.repeat(64), recipient: 'Покупатель' }
  const sent = []
  changeUser({ id: crypto.randomUUID(), access: 'expired' })
  t.mock.method(globalThis, 'fetch', async (req) => {
    if (req === '/api/v1/auth/browser/refresh') return access()
    assert.equal(new URL(req.url).pathname, '/api/v1/orders')
    assert.equal(req.method, 'POST')
    assert.equal(req.headers.get('Idempotency-Key'), key)
    assert.deepEqual(await req.json(), body)
    sent.push(req.headers.get('Authorization'))
    return sent.length === 1 ? expired() : Response.json({ id: 1 }, { status: 201 })
  })
  const result = await api.POST('/api/v1/orders', {
    params: { header: { 'idempotency-key': key } },
    body,
  })
  assert.equal(result.data.id, 1)
  assert.deepEqual(sent, ['Bearer expired', 'Bearer fresh'])
})

test('вход, смена пользователя и выход в соседней вкладке сбрасывают данные', () => {
  const id = crypto.randomUUID()
  storage.set('polka.browser', id)
  storageChanged()
  assert.equal(sessionId(), id)
  queries.setQueryData(['account'], { id: 1 })
  storageChanged()
  assert.deepEqual(queries.getQueryData(['account']), { id: 1 })

  perTab.set('polka.pickup', '2')
  const other = crypto.randomUUID()
  storage.set('polka.browser', other)
  storageChanged()
  assert.equal(sessionId(), other)
  assert.equal(queries.getQueryData(['account']), undefined)
  assert.equal(perTab.size, 0)

  storage.clear()
  storageChanged(null)
  assert.equal(sessionId(), null)
})

test('несколько вкладок обновляют общую cookie по очереди', async (t) => {
  const id = crypto.randomUUID()
  changeUser({ id })
  const other = await import('../src/api/client.ts?other')
  assert.equal(other.sessionId(), id)
  let refreshing = false
  let calls = 0
  t.mock.method(globalThis, 'fetch', async (req, options) => {
    if (req !== '/api/v1/auth/browser/refresh') {
      assert.equal(req.headers.get('Authorization'), 'Bearer fresh')
      return Response.json({})
    }
    assert.equal(options.headers['X-Polka-Tab'], id)
    assert.equal(refreshing, false)
    refreshing = true
    calls++
    await new Promise((resolve) => setImmediate(resolve))
    refreshing = false
    return access()
  })
  await Promise.all([authenticatedFetch(request()), other.authenticatedFetch(request())])
  assert.equal(calls, 2)
  changeUser(null)
  storageChanged()
  assert.equal(other.sessionId(), null)
})

test('поздний 401 не сбрасывает другой вход даже до события storage', async (t) => {
  changeUser({ id: crypto.randomUUID(), access: 'old' })
  const pending = Promise.withResolvers()
  t.mock.method(globalThis, 'fetch', () => pending.promise)
  const result = authenticatedFetch(request())
  const next = crypto.randomUUID()
  storage.set('polka.browser', next)
  pending.resolve(expired())
  await assert.rejects(result, { name: 'AbortError' })
  assert.equal(storage.get('polka.browser'), next)
  events.dispatchEvent(new Event('pageshow'))
  assert.equal(sessionId(), next)
})
