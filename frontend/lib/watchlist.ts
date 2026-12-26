"use client"

import { useCallback, useEffect, useState } from "react"

export interface WatchlistEntry {
  symbol: string
  added_at: string
}

const KEY = "gnosis.watchlist.v1"
const EVENT = "gnosis-watchlist-change"

function read(): WatchlistEntry[] {
  if (typeof window === "undefined") return []
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) || "[]")
    return Array.isArray(parsed) ? parsed.filter((e) => typeof e?.symbol === "string") : []
  } catch {
    return []
  }
}

function write(items: WatchlistEntry[]) {
  localStorage.setItem(KEY, JSON.stringify(items))
  window.dispatchEvent(new Event(EVENT))
}

/** Watchlist stored in this browser's localStorage, synced across tabs/components. */
export function useWatchlist() {
  const [items, setItems] = useState<WatchlistEntry[]>([])
  const [ready, setReady] = useState(false)

  useEffect(() => {
    const sync = () => setItems(read())
    sync()
    setReady(true)
    window.addEventListener(EVENT, sync)
    window.addEventListener("storage", sync)
    return () => {
      window.removeEventListener(EVENT, sync)
      window.removeEventListener("storage", sync)
    }
  }, [])

  const add = useCallback((symbol: string) => {
    const s = symbol.trim().toUpperCase()
    const current = read()
    if (current.some((e) => e.symbol === s)) return false
    write([{ symbol: s, added_at: new Date().toISOString() }, ...current])
    return true
  }, [])

  const remove = useCallback((symbol: string) => {
    write(read().filter((e) => e.symbol !== symbol))
  }, [])

  return { items, ready, add, remove }
}
