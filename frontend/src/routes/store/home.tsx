import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { ArrowRight, Sparkle } from 'lucide-react'
import { api, read, type Schema } from '../../api/client'
import { Empty, Failure } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { ProductGrid, Photo, Skeleton } from '../../features/catalog/products'
import { money } from '../../lib/format'
import './banner.css'

function Banner({ banner }: { banner: Schema['Banner'] }) {
  const { title, product } = banner
  return (
    <Link
      to="/products/$id"
      params={{ id: String(product.id) }}
      className="hero group mb-8 block sm:mb-10"
    >
      <div className="hero-art" aria-hidden="true">
        <div className="hero-orbit" />
        <div className="hero-orbit hero-orbit--inner" />
        <span className="hero-dot" />
        <span className="hero-dot hero-dot--small" />
        <Photo priority product={product} className="hero-photo" />
      </div>
      <div className="relative flex w-[60%] flex-col items-start gap-3 sm:w-[57%]">
        <span className="flex max-w-full items-center gap-1.5 rounded-full bg-white/80 px-3 py-1.5 text-xs font-extrabold text-strong sm:text-sm">
          <Sparkle className="size-4 fill-current" />
          <span className="truncate">{title}</span>
        </span>
        <p className="line-clamp-2 text-[clamp(1.7rem,4.2vw,3.55rem)] leading-[1.07] font-extrabold tracking-[-.055em]">
          {product.name}
        </p>
        <p className="hidden max-w-[27rem] text-base leading-snug text-slate-700 sm:line-clamp-2">
          {product.description.split(/(?<=\.)\s/)[0]}
        </p>
        <div className="mt-1 flex flex-col-reverse gap-3 sm:mt-3 sm:flex-row sm:items-center sm:gap-6">
          <Button
            asChild
            variant="dark"
            className="h-10 gap-2 rounded-xl px-4 group-hover:bg-strong sm:h-12 sm:px-6 sm:text-base"
          >
            <span>
              Смотреть товар
              <ArrowRight className="transition-transform group-hover:translate-x-1" />
            </span>
          </Button>
          <span className="text-xl font-extrabold tracking-tight sm:text-2xl">
            {money(product.price)}
          </span>
        </div>
      </div>
    </Link>
  )
}

export function Home() {
  const banner = useQuery({
    queryKey: ['banner'],
    staleTime: 0,
    queryFn: () => read(api.GET('/api/v1/promotions')),
  })
  const recommendations = useQuery({
    queryKey: ['recommendations'],
    staleTime: 0,
    queryFn: () => read(api.GET('/api/v1/recommendations')),
  })
  return (
    <>
      <h1 className="sr-only">Полка — маркетплейс</h1>
      {banner.isPending && <div className="mb-9 h-64 animate-pulse rounded-3xl bg-tint" />}
      {banner.data?.[0] && <Banner banner={banner.data[0]} />}
      <section aria-labelledby="recommendations">
        <div className="toolbar mb-5 sm:mb-6">
          <h2 className="title" id="recommendations">
            Рекомендуем вам
          </h2>
          <Link to="/catalog" className="link text-sm sm:text-base">
            <span className="hidden sm:inline">Весь каталог</span>
            <span className="sm:hidden">Каталог</span> <ArrowRight className="size-4 sm:size-5" />
          </Link>
        </div>
        {recommendations.isPending ? (
          <Skeleton />
        ) : recommendations.isError ? (
          <Failure error={recommendations.error} retry={recommendations.refetch} />
        ) : recommendations.data.length ? (
          <ProductGrid products={recommendations.data} />
        ) : (
          <Empty title="Пока нет новых рекомендаций">
            <Button asChild>
              <Link to="/catalog">Перейти в каталог</Link>
            </Button>
          </Empty>
        )}
      </section>
    </>
  )
}
