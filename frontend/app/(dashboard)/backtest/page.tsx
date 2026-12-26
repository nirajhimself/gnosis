import { Suspense } from "react"
import { BacktestPanel } from "@/components/backtest/backtest-panel"

export default function BacktestPage() {
  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Backtest</h1>
        <p className="text-muted-foreground">
          How the model would have performed on real history, using only data available at each point in time.
        </p>
      </div>
      <Suspense fallback={<div className="glass rounded-2xl p-6 h-32 animate-pulse" />}>
        <BacktestPanel />
      </Suspense>
    </div>
  )
}
