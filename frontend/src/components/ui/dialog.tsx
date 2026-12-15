import * as Dialog from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button, cn } from './button'

interface ModalProps {
  title: string
  description?: string
  close: () => void
  children: ReactNode
  wide?: boolean
}

export function Modal({ title, description, close, children, wide }: ModalProps) {
  return (
    <Dialog.Root
      open
      onOpenChange={(open) => {
        if (!open) close()
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-950/35 backdrop-blur-xs" />
        <Dialog.Content
          className={cn(
            'fixed inset-x-0 top-1/2 z-50 mx-auto max-h-[92dvh] w-[94vw] max-w-md -translate-y-1/2 overflow-auto rounded-3xl bg-white p-6 shadow-xl sm:p-8',
            wide && 'max-w-xl',
          )}
          {...(description ? {} : { 'aria-describedby': undefined })}
        >
          <div className="mb-5 flex items-center justify-between gap-3">
            <Dialog.Title className="subtitle">{title}</Dialog.Title>
            <Dialog.Close asChild>
              <Button variant="ghost" size="icon" aria-label="Закрыть">
                <X className="size-5" />
              </Button>
            </Dialog.Close>
          </div>
          {description && (
            <Dialog.Description className="subtle mb-5">{description}</Dialog.Description>
          )}
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
