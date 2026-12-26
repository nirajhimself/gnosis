"use client"

import Link from "next/link"
import { Trash2, TrendingUp, LineChart } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useLiveQuote } from "@/hooks/useLivePrice"
import type { WatchlistEntry } from "@/lib/watchlist"

interface WatchlistCardProps {
  item: WatchlistEntry
  onRemove: (symbol: string) => void
}

export function WatchlistCard({ item, onRemove }: WatchlistCardProps) {
  const quote = useLiveQuote(item.symbol)
  const change = quote?.change_percent
  const isPositive = (change ?? 0) >= 0
  const currency = quote?.currency === "INR" ? "₹" : quote?.currency && quote.currency !== "USD" ? `${quote.currency} ` : "$"

  return (
    <div className="glass rounded-xl p-6 hover:border-primary/30 transition-colors">
      <div className="flex items-start justify-between mb-4">
        <h3 className="text-lg font-semibold text-foreground">{item.symbol}</h3>
        <div className={`h-10 w-10 rounded-lg flex items-center justify-center ${isPositive ? "bg-green-500/20" : "bg-red-500/20"}`}>
          <TrendingUp className={`h-5 w-5 ${isPositive ? "text-green-400" : "text-red-400 rotate-180"}`} />
        </div>
      </div>

      <div className="mb-4 min-h-14">
        {quote ? (
          <>
            <p className="text-2xl font-bold text-foreground">
              {currency}
              {quote.price.toFixed(2)}
            </p>
            {change !== undefined && (
              <p className={`text-sm ${isPositive ? "text-green-400" : "text-red-400"}`}>
                {isPositive ? "+" : ""}
                {change.toFixed(2)}% today
              </p>
            )}
          </>
        ) : (
          <div className="h-14 w-32 rounded bg-muted/40 animate-pulse" />
        )}
      </div>

      <div className="flex items-center gap-2">
        <Button asChild variant="outline" size="sm" className="flex-1 border-border text-foreground hover:bg-secondary bg-transparent">
          <Link href={`/predictions?symbol=${encodeURIComponent(item.symbol)}`}>
            <LineChart className="h-4 w-4 mr-2" />
            Predict
          </Link>
        </Button>
        <Button
          variant="outline"
          size="icon"
          aria-label={`Remove ${item.symbol}`}
          className="border-border text-destructive hover:bg-destructive/10 hover:text-destructive bg-transparent"
          onClick={() => onRemove(item.symbol)}
        >
          <Trash2 className="h-4 w-4" />
        </Button>
      </div>

      <p className="text-xs text-muted-foreground mt-4">Added {new Date(item.added_at).toLocaleDateString()}</p>
    </div>
  )
}
