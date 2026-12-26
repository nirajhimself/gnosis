"use client"

import type { WatchlistEntry } from "@/lib/watchlist"
import { WatchlistCard } from "./watchlist-card"

interface WatchlistGridProps {
  watchlist: WatchlistEntry[]
  onRemove: (symbol: string) => void
}

export function WatchlistGrid({ watchlist, onRemove }: WatchlistGridProps) {
  if (watchlist.length === 0) {
    return (
      <div className="glass rounded-xl p-12 text-center">
        <p className="text-muted-foreground mb-2">Your watchlist is empty</p>
        <p className="text-sm text-muted-foreground">Add stocks using the input above to start tracking.</p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {watchlist.map((item) => (
        <WatchlistCard key={item.symbol} item={item} onRemove={onRemove} />
      ))}
    </div>
  )
}
