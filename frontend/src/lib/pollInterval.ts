export const FAST_POLL_MS = 3000
export const IDLE_POLL_MS = 30000

// Estados en los que las cifras cambian o van a cambiar solas.
const MOVING_TORRENT = new Set(['downloading', 'checking', 'check_wait', 'download_wait'])
const MOVING_JOB = new Set(['queued', 'started', 'running'])

type Items = ReadonlyArray<{ status: string }> | undefined

const intervalFor =
  (moving: ReadonlySet<string>) =>
  (items: Items): number =>
    Array.isArray(items) && items.some((item) => moving.has(item.status))
      ? FAST_POLL_MS
      : IDLE_POLL_MS

export const torrentsPollInterval = intervalFor(MOVING_TORRENT)
export const jobsPollInterval = intervalFor(MOVING_JOB)
