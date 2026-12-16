import { expect, test } from '@playwright/test'

// Сценарии меняют демоданные на отдельном стенде.
const baseURL = 'http://127.0.0.1:58080'
test.use({ baseURL, locale: 'ru-RU' })

const button = (root, name) => root.getByRole('button', { name, exact: true })
const profile = (page) => page.locator('header a[href="/profile"]')

async function submitLogin(page, login) {
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Логин').fill(login)
  await dialog.getByLabel('Пароль', { exact: true }).fill('market-demo')
  await button(dialog, 'Войти').click()
  await expect(dialog).toBeHidden()
  await expect(profile(page)).toBeVisible()
}

async function signIn(page, login) {
  await page.goto('/')
  await button(page.locator('header'), 'Войти').click()
  await submitLogin(page, login)
}

test('Вход, параллельная перезагрузка, выход и смена роли во всех вкладках', async ({
  context,
  page,
}) => {
  const cart = await context.newPage()
  await cart.goto('/cart')
  await expect(cart.getByText('Войдите в аккаунт')).toBeVisible()

  await signIn(page, 'buyer')
  await expect(profile(cart)).toHaveText('Алексей')
  const [product] = await Promise.all([
    context.waitForEvent('page'),
    page.locator('a.hero').click({ button: 'middle' }),
  ])
  await expect(product).toHaveURL(/\/products\/\d+$/)
  await expect(profile(product)).toHaveText('Алексей')

  const tabs = [page, cart, product]
  await Promise.all(tabs.map((tab) => tab.reload()))
  for (const tab of tabs) await expect(profile(tab)).toHaveText('Алексей')

  await profile(product).click()
  await button(product, 'Выйти').click()
  for (const tab of tabs) await expect(button(tab.locator('header'), 'Войти')).toBeVisible()
  await expect(cart.getByText('Войдите в аккаунт')).toBeVisible()
  await signIn(cart, 'tech')
  for (const tab of tabs) await expect(profile(tab)).toHaveText('Илья')
})

test('Все разделы админки видны на телефоне, выбор сохраняется при перезагрузке', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 740 })
  await signIn(page, 'admin')
  await page.goto('/admin')
  const navigation = page.getByRole('group', { name: 'Разделы кабинета' })
  for (const name of ['Магазины', 'Пункты выдачи', 'Товары', 'Заказы', 'Баннер']) {
    await expect(button(navigation, name)).toBeInViewport({ ratio: 1 })
  }
  await button(navigation, 'Баннер').click()
  await expect(page).toHaveURL(/section=banner/)
  await page.reload()
  await expect(button(navigation, 'Баннер')).toHaveAttribute('aria-pressed', 'true')
})

test('У продавца один поиск по своим товарам, кнопка «Назад» возвращает к заказам', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 740 })
  await signIn(page, 'tech')
  await page.goto('/seller?section=orders')
  const navigation = page.getByRole('group', { name: 'Разделы кабинета' })
  await button(navigation, 'Товары').click()
  const search = page.getByRole('searchbox')
  await expect(search).toHaveCount(1)
  await search.fill('AirPods Max')
  await button(page, 'Поиск в кабинете').click()
  await expect(page.locator('main article h3')).toHaveText(['Apple AirPods Max'])
  await page.goBack()
  await expect(button(navigation, 'Заказы')).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('main details').first()).toBeVisible()
})

test('После входа товар в корзине, новый ПВЗ не сбрасывает выбор при оформлении', async ({
  browser,
  page,
}) => {
  test.setTimeout(45000)
  await page.goto('/products/14')
  await button(page, 'В корзину').click()
  await submitLogin(page, 'buyer2')
  await expect(button(page, 'Увеличить количество')).toBeVisible()
  await page.locator('header a[href="/cart"]').click()
  const remove = button(page, 'Удалить из корзины')
  const minus = button(page, 'Уменьшить количество')
  await expect(remove).toHaveCount(1)
  await expect(minus).toBeDisabled()
  await button(page, 'Увеличить количество').click()
  const quantity = page.locator('main article [aria-live="polite"]')
  await expect(quantity).toHaveText('2 шт.')
  await minus.click()
  await expect(quantity).toHaveText('1 шт.')
  await expect(minus).toBeDisabled()
  await page.getByRole('link', { name: 'К оформлению' }).click()
  const selected = page.getByRole('radio', { name: /На Ордынке/ })
  await selected.check()
  const recipient = page.getByLabel('Имя и фамилия')
  await recipient.fill('Тестовый покупатель')

  const name = 'У библиотеки ' + crypto.randomUUID().slice(0, 8)
  const admin = await browser.newPage({ baseURL })
  try {
    await signIn(admin, 'admin')
    await admin.goto('/admin?section=pickup')
    await button(admin, 'Добавить пункт').click()
    const form = admin.getByRole('dialog')
    await form.getByLabel('Название').fill(name)
    await form.getByLabel('Адрес').fill('Учебный город, Университетская улица, 9')
    await button(form, 'Сохранить пункт').click()
    await expect(form).toBeHidden()
  } finally {
    await admin.close()
  }
  await page.bringToFront()
  await expect(page.getByRole('radio', { name })).toBeVisible({ timeout: 15000 })
  await expect(selected).toBeChecked()
  await expect(recipient).toHaveValue('Тестовый покупатель')
  await page.getByRole('link', { name: 'В корзину', exact: true }).click()
  await remove.click()
  await expect(page.getByText('Корзина пока пуста')).toBeVisible()
})

test('Оформление следит за корзиной во второй вкладке и сохраняет получателя и ПВЗ', async ({
  page,
  context,
}) => {
  await signIn(page, 'buyer')
  await page.goto('/products/13')
  await button(page, 'В корзину').click()
  await expect(button(page, 'Увеличить количество')).toBeVisible()
  const header = page.locator('header a[href="/cart"]')
  await header.click()
  await page.getByRole('link', { name: 'К оформлению' }).click()
  const point = page.getByRole('radio', { name: /На Ордынке/ })
  await point.check()
  const recipient = page.getByLabel('Имя и фамилия')
  await recipient.fill('Тестовый покупатель')
  const pay = page.getByRole('button', { name: /^Оплатить/ })
  await expect(pay).toHaveText('Оплатить 5 000 ₽')
  await expect(pay).toBeEnabled()

  const other = await context.newPage()
  await other.goto('/products/14')
  await button(other, 'В корзину').click()
  await expect(header).toContainText('2')
  await expect(page.getByText('Клавиатура Apple Wireless')).toBeVisible()
  await expect(pay).toHaveText('Оплатить 8 000 ₽')
  await expect(pay).toBeDisabled()
  await expect(recipient).toHaveValue('Тестовый покупатель')
  await expect(point).toBeChecked()
  await button(page, 'Всё верно').click()
  await expect(pay).toBeEnabled()

  await button(other, 'Увеличить количество').click()
  await expect(pay).toHaveText('Оплатить 11 000 ₽')
  await expect(pay).toBeDisabled()
  await other.locator('header a[href="/cart"]').click()
  const keyboard = other.getByRole('article').filter({ hasText: 'Клавиатура Apple Wireless' })
  await button(keyboard, 'Удалить из корзины').click()
  await expect(pay).toHaveText('Оплатить 5 000 ₽')
  await expect(page.getByText('Клавиатура Apple Wireless')).toHaveCount(0)
  await expect(recipient).toHaveValue('Тестовый покупатель')
  await expect(point).toBeChecked()
  await button(other, 'Удалить из корзины').click()
  await expect(page.getByText('Корзина пока пуста')).toBeVisible()
  await expect(pay).toHaveCount(0)
})

async function holdCartResponse(page, path) {
  const ready = Promise.withResolvers()
  const release = Promise.withResolvers()
  await page.route(
    '**/api/v1/' + path,
    async (route) => {
      const response = await route.fetch()
      ready.resolve()
      await release.promise
      await route.fulfill({ response })
    },
    { times: 1 },
  )
  return { ready: ready.promise, release: release.resolve }
}

test('Поздние ответы не возвращают старую корзину после правки в соседней вкладке', async ({
  page,
  context,
}) => {
  await signIn(page, 'buyer')
  await page.goto('/products/13')
  await button(page, 'В корзину').click()
  const plus = button(page, 'Увеличить количество')
  await expect(plus).toBeEnabled()

  const other = await context.newPage()
  const firstRead = await holdCartResponse(other, 'cart')
  await other.goto('/checkout')
  await firstRead.ready
  await plus.click()
  const pay = other.getByRole('button', { name: /^Оплатить/ })
  await expect(pay).toHaveText('Оплатить 10 000 ₽')
  firstRead.release()

  await other.goto('/products/14')
  const delayedChange = await holdCartResponse(page, 'cart/items/13')
  await plus.click()
  await delayedChange.ready
  await button(other, 'В корзину').click()
  const header = page.locator('header a[href="/cart"]')
  await expect(header).toContainText('4')
  delayedChange.release()
  await expect(plus).toBeEnabled()
  await expect(header).toContainText('4')

  await header.click()
  const headphones = page.getByRole('article').filter({ hasText: 'Apple AirPods Max' })
  await button(headphones, 'Удалить из корзины').click()
  await expect(headphones).toHaveCount(0)
  await button(page, 'Удалить из корзины').click()
  await expect(page.getByText('Корзина пока пуста')).toBeVisible()
})

async function addToCart(page, id) {
  await page.goto('/products/' + id)
  await button(page, 'В корзину').click()
  await expect(button(page, 'Увеличить количество')).toBeEnabled()
}

test('Корзина сбрасывает только исчезнувший фильтр и не возвращает его при добавлении', async ({
  page,
  context,
}) => {
  await signIn(page, 'buyer2')
  for (const id of [3, 5, 28]) await addToCart(page, id)
  await page.goto('/cart')
  const shop = page.getByLabel('Магазин', { exact: true })
  const category = page.getByLabel('Категория', { exact: true })
  const items = page.getByRole('article')
  await shop.selectOption({ label: 'UrbanShop' })
  await category.selectOption({ label: 'Аксессуары' })
  await expect(items).toContainText('Городской рюкзак Cloud')
  await button(page, 'Удалить из корзины').click()
  await expect(category).toHaveValue('')
  await expect(items).toContainText('Настольная лампа Lumi')
  await expect(shop.locator('option:checked')).toHaveText('UrbanShop')

  await category.selectOption({ label: 'Дом' })
  const other = await context.newPage()
  await other.goto('/products/5')
  await button(other, 'Удалить из корзины').click()
  await expect(shop).toHaveValue('')
  await expect(items).toContainText('Погружной блендер Mix')
  await expect(category.locator('option:checked')).toHaveText('Дом')

  await button(other, 'В корзину').click()
  await expect(items).toHaveCount(2)
  await expect(shop).toHaveValue('')
  await button(other, 'Удалить из корзины').click()
  await expect(items).toHaveCount(1)
  await button(page, 'Удалить из корзины').click()
  await expect(page.getByText('Корзина пока пуста')).toBeVisible()
})

async function setKeyboardPrice(seller, price) {
  await button(seller, 'Изменить').click()
  const form = seller.getByRole('dialog')
  await form.getByLabel('Цена, ₽').fill(String(price))
  await button(form, 'Сохранить товар').click()
  await expect(form).toBeHidden()
}

test('Обе вкладки видят новую цену, возврат исходной корзины снимает предупреждение', async ({
  browser,
  page,
  context,
}) => {
  await signIn(page, 'buyer')
  await addToCart(page, 14)
  const other = await context.newPage()
  const pay = (tab) => tab.getByRole('button', { name: /^Оплатить/ })
  for (const tab of [page, other]) {
    await tab.goto('/checkout')
    await tab.getByRole('radio', { name: /На Ордынке/ }).check()
    await expect(pay(tab)).toHaveText('Оплатить 3 000 ₽')
    await expect(pay(tab)).toBeEnabled()
  }
  const seller = await browser.newPage({ baseURL })
  try {
    await signIn(seller, 'tech')
    await seller.goto('/seller')
    await seller.getByRole('searchbox').fill('Клавиатура Apple Wireless')
    await button(seller, 'Поиск в кабинете').click()
    await expect(seller.locator('main article h3')).toHaveText(['Клавиатура Apple Wireless'])
    await setKeyboardPrice(seller, 3300)
    try {
      const order = page.waitForResponse('**/api/v1/orders')
      await pay(page).click()
      expect((await order).status()).toBe(409)
      for (const tab of [page, other]) {
        await expect(pay(tab)).toHaveText('Оплатить 3 300 ₽')
        await expect(pay(tab)).toBeDisabled()
        await expect(button(tab, 'Всё верно')).toBeVisible()
      }
    } finally {
      await setKeyboardPrice(seller, 3000)
    }
  } finally {
    await seller.close()
  }

  await other.goto('/cart')
  await button(other, 'Увеличить количество').click()
  await expect(pay(page)).toHaveText('Оплатить 6 000 ₽')
  await button(other, 'Уменьшить количество').click()
  await expect(pay(page)).toHaveText('Оплатить 3 000 ₽')
  await expect(pay(page)).toBeEnabled()
  await expect(page.getByRole('alert')).toHaveCount(0)
  await button(other, 'Удалить из корзины').click()
  await expect(page.getByText('Корзина пока пуста')).toBeVisible()
})

test('Конфликт ключа оплаты остаётся видимым и не требует подтверждать корзину', async ({
  page,
}) => {
  await signIn(page, 'buyer')
  await addToCart(page, 14)
  await page.goto('/checkout')
  await page.getByRole('radio', { name: /На Ордынке/ }).check()
  const detail = 'Этим ключом уже оформлена другая покупка'
  await page.route('**/api/v1/orders', (route) => route.fulfill({ status: 409, json: { detail } }))
  await page.getByRole('button', { name: /^Оплатить/ }).click()
  await expect(page.getByRole('alert')).toHaveText(detail)
  await expect(button(page, 'Всё верно')).toHaveCount(0)
  await page.getByRole('link', { name: 'В корзину', exact: true }).click()
  await button(page, 'Удалить из корзины').click()
  await expect(page.getByText('Корзина пока пуста')).toBeVisible()
})
