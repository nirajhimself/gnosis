"use client"

import { TrendingUp, TrendingDown, Minus } from "lucide-react"
import { cn } from "@/lib/utils"
import { useLiveQuote } from "@/hooks/useLivePrice"
import { formatMoney } from "@/lib/format"

interface PredictionCardProps {
  symbol: string
  name: string
  currentPrice: number
  predictedPrice: number
  confidence: number
  direction: "up" | "down" | "neutral"
  confidenceBasis?: string
  currency?: string | null
}

export function PredictionCard({
  symbol,
  name,
  currentPrice,
  predictedPrice,
  confidence,
  direction,
  confidenceBasis,
  currency,
}: PredictionCardProps) {
  // 🔥 LIVE PRICE (auto refresh)
  const quote = useLiveQuote(symbol)
  const livePrice = quote?.price ?? null
  const cur = currency ?? quote?.currency

  // Use live price if available, otherwise fallback
  const price = livePrice ?? currentPrice

  const change = ((predictedPrice - price) / price) * 100

  return (
    <div className="glass rounded-xl p-6 hover:border-primary/30 transition-colors">
      {/* HEADER */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-foreground">
            {symbol}
          </h3>
          <p className="text-sm text-muted-foreground">
            {name}
          </p>
        </div>

        <div
          className={cn(
            "h-10 w-10 rounded-lg flex items-center justify-center",
            direction === "up" && "bg-green-500/20",
            direction === "down" && "bg-red-500/20",
            direction === "neutral" && "bg-yellow-500/20"
          )}
        >
          {direction === "up" && (
            <TrendingUp className="h-5 w-5 text-green-400" />
          )}
          {direction === "down" && (
            <TrendingDown className="h-5 w-5 text-red-400" />
          )}
          {direction === "neutral" && (
            <Minus className="h-5 w-5 text-yellow-400" />
          )}
        </div>
      </div>

      {/* PRICES */}
      <div className="flex flex-col gap-2">
        <div className="flex justify-between text-sm">
          <span className="text-muted-foreground">Current</span>
          <span className="text-foreground font-medium">
            {formatMoney(price, cur)}
          </span>
        </div>

        <div className="flex justify-between text-sm">
          <span className="text-muted-foreground">Predicted</span>
          <span className="text-foreground font-medium">
            {formatMoney(predictedPrice, cur)}
          </span>
        </div>

        <div className="flex justify-between text-sm">
          <span className="text-muted-foreground">Change</span>
          <span
            className={cn(
              "font-medium",
              change >= 0 ? "text-green-400" : "text-red-400"
            )}
          >
            {change >= 0 ? "+" : ""}
            {change.toFixed(2)}%
          </span>
        </div>
      </div>

      {/* CONFIDENCE */}
      <div className="mt-4 pt-4 border-t border-border">
        <div className="flex items-center justify-between text-sm">
          <span className="text-muted-foreground">
            Confidence
            {confidenceBasis && <span className="ml-1 text-xs">· {confidenceBasis}</span>}
          </span>
          <span className="text-primary font-medium">
            {confidence}%
          </span>
        </div>

        <div className="mt-2 h-2 rounded-full bg-muted overflow-hidden">
          <div
            className="h-full bg-primary rounded-full transition-all"
            style={{ width: `${confidence}%` }}
          />
        </div>
      </div>
    </div>
  )
}
