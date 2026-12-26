import { TrendingUp, TrendingDown, Minus } from "lucide-react"
import Link from "next/link"
import type { Prediction } from "@/lib/api-client"
import { cn } from "@/lib/utils"
import { formatMoney } from "@/lib/format"

export type PredictionResult = Prediction

interface PredictionResultsProps {
  predictions: Prediction[]
  emptyMessage?: string
}

const STYLE = {
  BUY: { bg: "bg-green-500/20", text: "text-green-400", Icon: TrendingUp },
  SELL: { bg: "bg-red-500/20", text: "text-red-400", Icon: TrendingDown },
  HOLD: { bg: "bg-yellow-500/20", text: "text-yellow-400", Icon: Minus },
} as const

export function PredictionResults({ predictions, emptyMessage }: PredictionResultsProps) {
  if (!predictions || predictions.length === 0) {
    return (
      <div className="glass rounded-xl p-8 text-center">
        <p className="text-muted-foreground">{emptyMessage ?? "No predictions yet. Generate your first prediction above."}</p>
      </div>
    )
  }

  const headers = ["Symbol", "Current", "Expected", "Change", "Signal", "Confidence"]

  return (
    <div className="glass rounded-xl overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border">
              {headers.map((h) => (
                <th key={h} className="text-left px-6 py-4 text-sm font-medium text-muted-foreground">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {predictions.map((p, index) => {
              const pct = Math.round(p.confidence * 100)
              const s = STYLE[p.signal] ?? STYLE.HOLD
              return (
                <tr key={`${p.ticker}-${index}`} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                  <td className="px-6 py-4 font-semibold text-foreground">
                    <Link href={`/predictions?symbol=${encodeURIComponent(p.ticker)}`} className="hover:text-primary">
                      {p.ticker}
                    </Link>
                  </td>
                  <td className="px-6 py-4 text-foreground">{formatMoney(p.current_price, p.currency)}</td>
                  <td className="px-6 py-4 text-foreground">{formatMoney(p.predicted_price, p.currency)}</td>
                  <td className={cn("px-6 py-4", p.percent_change >= 0 ? "text-green-400" : "text-red-400")}>
                    {p.percent_change >= 0 ? "+" : ""}
                    {p.percent_change.toFixed(2)}%
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2">
                      <div className={cn("h-6 w-6 rounded flex items-center justify-center", s.bg)}>
                        <s.Icon className={cn("h-3 w-3", s.text)} />
                      </div>
                      <span className={cn("text-sm font-medium", s.text)}>{p.signal}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2" title={p.confidence_basis}>
                      <div className="w-20 h-2 rounded-full bg-muted overflow-hidden">
                        <div className="h-full bg-primary rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="text-sm text-foreground">{pct}%</span>
                      {p.confidence_basis && (
                        <span className="hidden xl:inline text-xs text-muted-foreground">{p.confidence_basis}</span>
                      )}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
