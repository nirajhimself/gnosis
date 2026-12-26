"use client"

import { useEffect, useState } from "react"
import type { Quote } from "@/lib/api-client"

/** Polls the quote proxy every `intervalMs` (default 30s). Returns null until loaded. */
export function useLiveQuote(symbol: string, intervalMs = 30000): Quote | null {
  const [quote, setQuote] = useState<Quote | null>(null)

  useEffect(() => {
    let cancelled = false

    async function load() {
      try {
        const res = await fetch(`/api/market/quote/${encodeURIComponent(symbol)}`)
        if (!res.ok) return
        const data: Quote = await res.json()
        if (!cancelled) setQuote(data)
      } catch {
        /* keep last known quote */
      }
    }

    load()
    const id = setInterval(load, intervalMs)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [symbol, intervalMs])

  return quote
}

export function useLivePrice(symbol: string): number | null {
  return useLiveQuote(symbol)?.price ?? null
}
