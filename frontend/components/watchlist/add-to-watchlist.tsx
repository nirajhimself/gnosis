"use client"

import type React from "react"
import { useState } from "react"
import { Plus, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

interface AddToWatchlistProps {
  onAdd: (symbol: string) => boolean
}

export function AddToWatchlist({ onAdd }: AddToWatchlistProps) {
  const [symbol, setSymbol] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const s = symbol.trim().toUpperCase()
    if (!s) return

    setIsLoading(true)
    setError(null)
    try {
      // Validate the symbol against the market data before saving it
      const res = await fetch(`/api/market/quote/${encodeURIComponent(s)}`)
      if (!res.ok) throw new Error(res.status === 502 ? "Backend unreachable" : `No market data for ${s}`)
      if (!onAdd(s)) throw new Error(`${s} is already in your watchlist`)
      setSymbol("")
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add to watchlist")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-wrap items-center gap-2">
      <Input
        type="text"
        aria-label="Stock symbol"
        placeholder="Add symbol (e.g., AAPL)"
        value={symbol}
        onChange={(e) => {
          setSymbol(e.target.value.toUpperCase())
          setError(null)
        }}
        className="w-56 bg-input border-border text-foreground"
      />
      <Button
        type="submit"
        size="icon"
        aria-label="Add to watchlist"
        className="bg-primary text-primary-foreground hover:bg-primary/90"
        disabled={isLoading || !symbol.trim()}
      >
        {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
      </Button>
      {error && (
        <span role="alert" className="text-sm text-destructive">
          {error}
        </span>
      )}
    </form>
  )
}
