import { useEffect } from 'react'
import { authenticatedFetch, queries } from '../../api/client'

async function listen(id: number, signal: AbortSignal) {
  // Нативный EventSource не принимает заголовок Authorization.
  const url = new URL('/api/v1/orders/' + id + '/events', location.origin)
  const response = await authenticatedFetch(
    new Request(url, { signal, headers: { Accept: 'text/event-stream' } }),
  )
  if (!response.body) return
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let pending = ''
  try {
    while (!signal.aborted) {
      const chunk = await reader.read()
      if (chunk.done) return
      const events = (pending + chunk.value).split(/\r?\n\r?\n/)
      pending = events.pop() ?? ''
      if (events.some((event) => /^event: (sync|changed)$/m.test(event))) {
        await queries.invalidateQueries({ queryKey: ['order', id] })
        void queries.invalidateQueries({ queryKey: ['orders'] })
      }
    }
  } finally {
    reader.releaseLock()
  }
}

export function useOrderEvents(id: number, enabled: boolean) {
  useEffect(() => {
    if (!enabled) return
    const controller = new AbortController()
    let timer: number | undefined
    const connect = async () => {
      try {
        await listen(id, controller.signal)
      } catch {
        if (controller.signal.aborted) return
        void queries.invalidateQueries({ queryKey: ['order', id] })
      }
      if (!controller.signal.aborted) timer = window.setTimeout(connect, 3000)
    }
    void connect()
    return () => {
      controller.abort()
      window.clearTimeout(timer)
    }
  }, [id, enabled])
}
