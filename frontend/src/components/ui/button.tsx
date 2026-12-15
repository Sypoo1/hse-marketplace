import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import type { ComponentProps } from 'react'

export const cn = (...args: ClassValue[]) => twMerge(clsx(args))

const button = cva(
  'inline-flex shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-bold transition-colors disabled:cursor-not-allowed disabled:opacity-55 [&_svg:not([class*=size-])]:size-4.5',
  {
    variants: {
      variant: {
        primary: 'bg-brand text-white hover:bg-strong',
        secondary: 'bg-tint text-strong hover:bg-blue-100',
        muted: 'bg-soft text-ink hover:bg-slate-200',
        outline: 'border border-line bg-white hover:border-slate-300 hover:bg-soft',
        ghost: 'hover:bg-soft hover:text-brand',
        dark: 'bg-ink text-white hover:bg-slate-700',
        danger: 'bg-rose-600 text-white hover:bg-rose-700',
      },
      size: {
        sm: 'h-9 px-3 text-[13px]',
        md: 'h-11 px-4',
        lg: 'h-12 px-5 text-base',
        icon: 'size-10',
      },
    },
    defaultVariants: { variant: 'primary', size: 'md' },
  },
)

type ButtonProps = ComponentProps<'button'> & VariantProps<typeof button> & { asChild?: boolean }

export function Button({ className, variant, size, asChild = false, type, ...props }: ButtonProps) {
  const Component = asChild ? Slot : 'button'
  return (
    <Component
      type={asChild ? undefined : (type ?? 'button')}
      className={cn(button({ variant, size }), className)}
      {...props}
    />
  )
}
