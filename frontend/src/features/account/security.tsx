import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { KeyRound, LogOut } from 'lucide-react'
import { api, changeUser } from '../../api/client'
import { Failure } from '../../components/common/feedback'
import { Button } from '../../components/ui/button'
import { Modal } from '../../components/ui/dialog'
import { Field } from '../../components/ui/field'

export function Security() {
  const [open, setOpen] = useState(false)
  const logout = useMutation({
    mutationFn: () => api.POST('/api/v1/auth/logout'),
    onSuccess: () => changeUser(null),
  })
  const password = useMutation({
    gcTime: 0,
    mutationFn: (form: FormData) =>
      api.POST('/api/v1/auth/change-password', {
        body: {
          current_password: String(form.get('current_password')),
          new_password: String(form.get('new_password')),
        },
      }),
    onSuccess: () => changeUser(null),
  })
  return (
    <>
      <div className="flex flex-wrap gap-2">
        <Button variant="muted" onClick={() => setOpen(true)} disabled={logout.isPending}>
          <KeyRound />
          Сменить пароль
        </Button>
        <Button variant="ghost" onClick={() => logout.mutate()} disabled={logout.isPending}>
          <LogOut />
          Выйти
        </Button>
      </div>
      <Failure error={logout.error} />
      {open && (
        <Modal
          title="Сменить пароль"
          description="После смены пароля войдите заново на всех устройствах."
          close={() => {
            if (!password.isPending) {
              password.reset()
              setOpen(false)
            }
          }}
        >
          <form
            className="grid gap-4"
            onSubmit={(e) => {
              e.preventDefault()
              password.mutate(new FormData(e.currentTarget))
            }}
          >
            <Field
              label="Текущий пароль"
              type="password"
              name="current_password"
              autoComplete="current-password"
              minLength={8}
              maxLength={128}
              error={password.error}
            />
            <Field
              label="Новый пароль"
              type="password"
              name="new_password"
              autoComplete="new-password"
              pattern=".*\S.*"
              title="Пароль не может состоять только из пробелов"
              minLength={8}
              maxLength={128}
              hint="Минимум 8 символов"
              error={password.error}
            />
            <Failure error={password.error} />
            <Button type="submit" disabled={password.isPending}>
              Сохранить и выйти
            </Button>
          </form>
        </Modal>
      )}
    </>
  )
}
