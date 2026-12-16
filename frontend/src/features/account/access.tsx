import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api, ApiError, signIn, type User } from '../../api/client'
import { useAccount, useSession, useSessionId } from '../../api/queries'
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
  const active = useSessionId()
  useEffect(() => {
    if (active) setDialog(null)
  }, [active])
  return (
    <SignIn.Provider value={(intent) => setDialog({ intent })}>
      <div key={active ?? 'guest'} className="flex min-h-dvh flex-col">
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
  const [created, setCreated] = useState(false)
  const login = useMutation({
    gcTime: 0,
    mutationFn: async (data: FormData) => {
      const body = { login: value(data, 'login'), password: String(data.get('password')) }
      if (register) {
        await api.POST('/api/v1/auth/register', {
          body: {
            ...body,
            first_name: value(data, 'first_name'),
            last_name: value(data, 'last_name'),
          },
        })
        setCreated(true)
        setRegister(false)
      }
      await signIn(body)
    },
    onSuccess: onLogin,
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
          pattern={register ? '.*\\S.*' : undefined}
          title={register ? 'Пароль не может состоять только из пробелов' : undefined}
          placeholder="От 8 символов"
          error={error}
        />
        {created && error != null && (
          <p role="status" className="text-sm">
            Аккаунт создан. Повторите вход.
          </p>
        )}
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
            setCreated(false)
            setRegister(!register)
          }}
        >
          {register ? 'Уже есть аккаунт? Войти' : 'Зарегистрироваться'}
        </button>
      </form>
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
