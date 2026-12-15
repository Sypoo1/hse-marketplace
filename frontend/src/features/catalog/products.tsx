import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { ImageOff, Star } from 'lucide-react'
import type { Product } from '../../api/client'
import { cn } from '../../components/ui/button'
import { money, plural } from '../../lib/format'
import { CartButton } from '../cart/quantity'

export function Photo({
  product,
  className,
  priority = false,
}: {
  product: Pick<Product, 'image_url' | 'name'>
  className?: string
  priority?: boolean
}) {
  const [failed, setFailed] = useState<string>()
  if (!product.image_url || failed === product.image_url)
    return (
      <div
        className={cn('grid place-items-center text-slate-400', className)}
        title="Фото пока нет"
      >
        <ImageOff className="size-8" />
      </div>
    )
  const url = product.image_url
  return (
    <img
      alt={product.name}
      src={url}
      onError={() => setFailed(url)}
      loading={priority ? 'eager' : 'lazy'}
      className={cn('size-full object-contain', className)}
    />
  )
}

export function Rating({ product }: { product: Product }) {
  const reviews = product.review_count
  return (
    <span className="flex items-center gap-1 text-[13px]">
      <Star
        className={cn('size-4 fill-current', reviews ? 'text-amber-400' : 'text-slate-300')}
        strokeWidth={1.5}
      />
      {reviews > 0 && (
        <strong>{product.rating.toLocaleString('ru-RU', { minimumFractionDigits: 1 })}</strong>
      )}
      <span className="text-muted">
        {reviews ? reviews + ' ' + plural(reviews, 'отзыв', 'отзыва', 'отзывов') : 'Нет отзывов'}
      </span>
    </span>
  )
}

export function ProductCard({ product }: { product: Product }) {
  return (
    <article className="flex min-w-0 flex-col gap-2">
      <Link
        to="/products/$id"
        params={{ id: String(product.id) }}
        className="group flex flex-1 flex-col gap-1.5 rounded-2xl"
      >
        <div className="mb-1.5 aspect-square overflow-hidden rounded-[18px] bg-soft p-2.5 sm:p-3">
          <Photo
            product={product}
            className="mix-blend-multiply transition-transform duration-300 group-hover:scale-105"
          />
        </div>
        <p className="text-xl leading-tight font-extrabold tracking-tight sm:text-[22px]">
          {money(product.price)}
        </p>
        <p className="line-clamp-2 text-sm leading-5 font-semibold group-hover:text-brand sm:text-[15px]">
          {product.name}
        </p>
      </Link>
      <div className="grid gap-1 pb-1">
        <Rating product={product} />
        <Link
          to="/catalog"
          search={{ seller_id: product.seller.id }}
          className="w-fit max-w-full truncate text-xs text-muted hover:text-brand"
        >
          {product.seller.name}
        </Link>
      </div>
      <CartButton product={product} />
    </article>
  )
}

export function ProductGrid({ products }: { products: Product[] }) {
  return (
    <div className="item-grid">
      {products.map((product) => (
        <ProductCard key={product.id} product={product} />
      ))}
    </div>
  )
}

export function Skeleton() {
  return (
    <div aria-label="Загружаем товары" role="status" className="item-grid animate-pulse">
      {Array.from({ length: 6 }, (_, i) => (
        <div key={i} className="grid gap-3">
          <div className="aspect-square rounded-2xl bg-soft" />
          <div className="h-5 w-3/5 rounded bg-soft" />
          <div className="h-4 rounded bg-soft" />
        </div>
      ))}
    </div>
  )
}
