import assert from 'node:assert/strict'
import test from 'node:test'

// Используем встроенные Request и Response. Реальные cookie проверяют тесты FastAPI.
globalThis.location = new URL('http://localhost:8080')
const storage = new Map([['polka.session', 'old format']])
Object.defineProperty(globalThis, 'sessionStorage', {
  value: {
    getItem: (key) => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value),
    removeItem: (key) => storage.delete(key),
  },
})
const { authenticatedFetch, changeUser, queries, signIn, signedIn } =
  await import('../src/api/client.ts')

const request = () => new Request(new URL('/api/v1/users/me', location))
const expired = () => Response.json({ detail: 'Войдите заново' }, { status: 401 })
const access = () => Response.json({ access_token: 'fresh', token_type: 'bearer' })

test.afterEach(() => changeUser(null))

test('после входа в хранилище есть только метка вкладки, при выходе кеш очищен', async (t) => {
  assert.equal(storage.has('polka.session'), false)
  let tab
  t.mock.method(globalThis, 'fetch', async (req) => {
    assert.equal(new URL(req.url).pathname, '/api/v1/auth/browser/login')
    tab = req.headers.get('X-Polka-Tab')
    assert.ok(tab)
    return access()
  })
  await signIn({ login: 'user', password: 'sample-password' })
  assert.deepEqual([...storage], [['polka.tab', tab]])
  assert.ok(signedIn())
  storage.set('polka.pickup', '1')
  queries.setQueryData(['cart'], { total_quantity: 5 })
  changeUser(null)
  assert.equal(storage.size, 0)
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
    changeUser({ tab, access: token })
    await Promise.all(Array.from({ length: 5 }, () => authenticatedFetch(request())))
  }
  assert.equal(renewals, 2)
  assert.equal(requests, 15)
})

test('отозванная cookie завершает сеанс, сетевой сбой его сохраняет', async (t) => {
  changeUser({ tab: crypto.randomUUID() })
  const mock = t.mock.method(globalThis, 'fetch', async () => expired())
  mock.mock.mockImplementationOnce(async () => new Response(null, { status: 503 }))
  await assert.rejects(authenticatedFetch(request()), { status: 503 })
  assert.ok(signedIn())
  await assert.rejects(authenticatedFetch(request()), { status: 401 })
  assert.equal(signedIn(), false)
})

test('после смены аккаунта поздний ответ не восстанавливает старую сессию', async (t) => {
  const pending = Promise.withResolvers()
  const mock = t.mock.method(globalThis, 'fetch', () => pending.promise)
  changeUser({ tab: crypto.randomUUID() })
  const result = authenticatedFetch(request())
  const tab = crypto.randomUUID()
  changeUser({ tab, access: 'different' })
  pending.resolve(access())
  await assert.rejects(result, { name: 'AbortError' })
  assert.equal(storage.get('polka.tab'), tab)
  await assert.rejects(authenticatedFetch(new Request('https://example.org')), /Внешний/)
  assert.equal(mock.mock.callCount(), 1)
})
