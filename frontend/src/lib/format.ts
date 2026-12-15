import type { Schema } from '../api/client'

const currency = new Intl.NumberFormat('ru-RU', {
  style: 'currency',
  currency: 'RUB',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})
export const money = (price: number) => currency.format(price / 100)
export const date = (value: string) =>
  new Date(value).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })
export const quantity = (value: number) => value + ' ' + plural(value, 'товар', 'товара', 'товаров')

export function plural(count: number, one: string, few: string, many: string) {
  const key = new Intl.PluralRules('ru').select(count)
  return key === 'one' ? one : key === 'few' ? few : many
}

export const statuses: Record<Schema['PartOut']['status'], string> = {
  new: 'Новый',
  ready: 'В пункте выдачи',
  received: 'Получен',
}
