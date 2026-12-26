"use client"

import { AddToWatchlist } from "@/components/watchlist/add-to-watchlist"
import { WatchlistGrid } from "@/components/watchlist/watchlist-grid"
import { useWatchlist } from "@/lib/watchlist"

export default function WatchlistPage() {
  const { items, ready, add, remove } = useWatchlist()

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Watchlist</h1>
          <p className="text-muted-foreground">Live prices refresh every 30 seconds. Saved in this browser.</p>
        </div>
        <AddToWatchlist onAdd={add} />
      </div>

      {ready ? (
        <WatchlistGrid watchlist={items} onRemove={remove} />
      ) : (
        <div className="glass rounded-xl h-40 animate-pulse" />
      )}
    </div>
  )
}
