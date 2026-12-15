import { createContext, useContext, useState, type ReactNode } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api, ApiError, changeUser, read, type Schema, type User } from '../../api/client'
import { useAccount, useSession } from '../../api/queries'
import { Failure, Empty, Loading } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { Field, value } from '../../components/ui/field'

interface Intent {
  description: string
  resume: () => Promise<unknown>
}
const SignIn = createContext<(intent?: Intent) => void>(() => {})
export const useSignIn = () => useContext(SignIn)

export function Access({ children }: { children: ReactNode }) {
  const [dialog, setDialog] = useState<{ intent?: Intent } | null>(null)
  const action = useMutation({ mutationFn: (intent: Intent) => intent.resume() })
  const active = useSession()
  return (
    <SignIn.Provider value={(intent) => setDialog({ intent })}>
      <div key={String(active)} className="flex min-h-dvh flex-col">
        {children}
      </div>
      {dialog && !active && (
        <SignInDialog
          description={dialog.intent?.description}
          close={() => setDialog(null)}
          onLogin={() => {
            setDialog(null)
            if (dialog.intent) action.mutate(dialog.intent)
          }}
        />
      )}
      {action.isError && active && (
        <Modal title="Не удалось продолжить" close={action.reset}>
          <Failure error={action.error} />
        </Modal>
      )}
    </SignIn.Provider>
  )
}

type Credentials = Schema['Credentials']
const examples = [
  ['buyer', 'Покупатель'],
  ['buyer2', 'Покупатель 2'],
  ['tech', 'TechStore'],
  ['urban', 'UrbanShop'],
  ['admin', 'Администратор'],
]

function SignInDialog({
  close,
  description,
  onLogin,
}: {
  close: () => void
  description?: string
  onLogin: () => void
}) {
  const [register, setRegister] = useState(false)
  const login = useMutation({
    mutationFn: async (data: FormData | Credentials) => {
      const body =
        data instanceof FormData
          ? {
              login: value(data, 'login'),
              password: String(data.get('password')),
            }
          : data
      if (register && data instanceof FormData) {
        await api.POST('/api/v1/auth/register', {
          body: {
            ...body,
            first_name: value(data, 'first_name'),
            last_name: value(data, 'last_name'),
          },
        })
      }
      return read(api.POST('/api/v1/auth/login', { body }))
    },
    onSuccess(tokens) {
      changeUser(tokens)
      onLogin()
    },
  })
  const { isPending, error } = login
  return (
    <Modal
      description={description}
      title={register ? 'Регистрация' : 'Вход на Полку'}
      close={() => {
        if (!isPending) close()
      }}
    >
      <form
        className="grid gap-4"
        onSubmit={(event) => {
          event.preventDefault()
          login.mutate(new FormData(event.currentTarget))
        }}
      >
        {register && (
          <div className="grid grid-cols-2 gap-3">
            <Field
              label="Имя"
              name="first_name"
              autoComplete="given-name"
              maxLength={60}
              error={error}
            />
            <Field
              label="Фамилия"
              name="last_name"
              autoComplete="family-name"
              maxLength={60}
              error={error}
            />
          </div>
        )}
        <Field
          label="Логин"
          name="login"
          autoComplete="username"
          minLength={3}
          maxLength={40}
          pattern="[a-zA-Z0-9._\-]+"
          title="От 3 символов. Латинские буквы, цифры, точка, дефис или подчёркивание"
          hint={register ? 'От 3 символов латиницей. Можно использовать цифры и . _ -' : undefined}
          error={error}
        />
        <Field
          label="Пароль"
          type="password"
          autoComplete={register ? 'new-password' : 'current-password'}
          name="password"
          minLength={8}
          maxLength={128}
          placeholder="От 8 символов"
          error={error}
        />
        {register && error instanceof ApiError && error.status === 409 ? (
          <p role="alert" className="text-sm text-rose-700">
            Этот логин уже занят. Выберите другой.
          </p>
        ) : (
          <Failure error={error} />
        )}
        <Button type="submit" disabled={isPending}>
          {isPending ? 'Подождите…' : register ? 'Создать аккаунт' : 'Войти'}
        </Button>
        <button
          type="button"
          className="link justify-center text-sm"
          disabled={isPending}
          onClick={() => {
            login.reset()
            setRegister(!register)
          }}
        >
          {register ? 'Уже есть аккаунт? Войти' : 'Зарегистрироваться'}
        </button>
      </form>
      {!register && import.meta.env.VITE_MARKET_DEMO !== 'false' && (
        <div className="mt-6 border-t border-line pt-5">
          <p className="subtle mb-3">Быстрый вход в демоверсию</p>
          <div className="flex flex-wrap gap-2">
            {examples.map(([name, title]) => (
              <Button
                variant="muted"
                size="sm"
                key={name}
                disabled={isPending}
                onClick={() => login.mutate({ login: name, password: 'market-demo' })}
              >
                {title}
              </Button>
            ))}
          </div>
        </div>
      )}
    </Modal>
  )
}

export function Gate({
  children,
  role,
}: {
  children: (user: User) => ReactNode
  role?: 'admin' | 'seller'
}) {
  const active = useSession()
  const account = useAccount()
  const signIn = useSignIn()
  if (!active)
    return (
      <Empty title="Войдите в аккаунт" hint="После входа здесь появятся ваши данные.">
        <Button onClick={() => signIn()}>Войти или зарегистрироваться</Button>
      </Empty>
    )
  if (account.isError) return <Failure error={account.error} retry={account.refetch} />
  if (!account.data) return <Loading />
  const user = account.data
  if ((role === 'admin' && !user.is_admin) || (role === 'seller' && !user.seller))
    return (
      <Empty title="Нет доступа к кабинету" hint="Проверьте, под каким аккаунтом вы вошли.">
        <Button variant="secondary" onClick={() => account.refetch()}>
          Проверить доступ
        </Button>
      </Empty>
    )
  return children(user)
}
