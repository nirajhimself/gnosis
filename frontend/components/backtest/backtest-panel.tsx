"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import type { BacktestResult, Signal } from "@/lib/api-client"
import { cn } from "@/lib/utils"

const HORIZONS = ["1", "3", "6", "12"]

export function BacktestPanel() {
  const params = useSearchParams()
  const router = useRouter()
  const [symbol, setSymbol] = useState((params.get("symbol") || "AAPL").toUpperCase())
  const [months, setMonths] = useState(HORIZONS.includes(params.get("months") || "") ? params.get("months")! : "1")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<BacktestResult | null>(null)
  const ran = useRef(false)

  const run = useCallback(
    async (sym: string, m: string) => {
      const clean = sym.trim().toUpperCase()
      if (!clean) return setError("Please enter a stock symbol")
      setLoading(true)
      setError(null)
      router.replace(`/backtest?symbol=${encodeURIComponent(clean)}&months=${m}`, { scroll: false })
      try {
        const res = await fetch(`/api/backtest/${encodeURIComponent(clean)}?months=${m}`)
        const data = await res.json()
        if (!res.ok) throw new Error(data.error || "Backtest failed")
        setResult(data)
      } catch (err) {
        setResult(null)
        setError(err instanceof Error ? err.message : "Something went wrong")
      } finally {
        setLoading(false)
      }
    },
    [router],
  )

  useEffect(() => {
    if (!ran.current) {
      ran.current = true
      run(symbol, months)
    }
  }, [run, symbol, months])

  return (
    <div className="flex flex-col gap-6">
      <form
        onSubmit={(e) => {
          e.preventDefault()
          run(symbol, months)
        }}
        className="glass rounded-2xl p-6 flex flex-col lg:flex-row gap-4 items-stretch lg:items-end"
      >
        <div className="flex flex-col gap-2 flex-1">
          <label htmlFor="bt-symbol" className="text-sm text-muted-foreground">
            Stock Symbol
          </label>
          <input
            id="bt-symbol"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
            placeholder="e.g. AAPL, RVNL.NS"
            className="px-4 py-2 rounded-lg bg-input border border-border text-foreground"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label htmlFor="bt-months" className="text-sm text-muted-foreground">
            Forecast Horizon
          </label>
          <select
            id="bt-months"
            value={months}
            onChange={(e) => setMonths(e.target.value)}
            className="px-4 py-2 rounded-lg bg-input border border-border text-foreground"
          >
            {HORIZONS.map((h) => (
              <option key={h} value={h}>
                {h} Month{h === "1" ? "" : "s"}
              </option>
            ))}
          </select>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="px-6 py-2 rounded-lg bg-primary text-primary-foreground font-medium disabled:opacity-60"
        >
          {loading ? "Running..." : "Run Backtest"}
        </button>
      </form>

      {error && (
        <p role="alert" className="text-red-500 text-sm">
          {error}
        </p>
      )}

      {loading && !result && <div className="glass rounded-2xl h-64 animate-pulse" />}

      {result && <BacktestReport r={result} />}
    </div>
  )
}

function BacktestReport({ r }: { r: BacktestResult }) {
  const edge = r.direction_accuracy - r.baseline_accuracy
  const beats = edge > 0
  const coverageOk = Math.abs(r.range_coverage - 90) <= 5

  return (
    <div className={cn("flex flex-col gap-6", "transition-opacity")}>
      <p className="text-sm text-muted-foreground">
        <span className="font-semibold text-foreground">{r.ticker}</span> · {r.months}-month forecasts ·{" "}
        {r.forecasts.toLocaleString()} forecasts, one every {r.step_days} trading days · {r.period.from} to {r.period.to}
      </p>

      {/* Verdict */}
      <div
        className={cn(
          "rounded-xl border p-4 text-sm",
          beats ? "border-green-500/30 bg-green-500/10 text-green-300" : "border-yellow-500/30 bg-yellow-500/10 text-yellow-200",
        )}
      >
        {beats ? (
          <>
            The model called the direction right <b>{r.direction_accuracy}%</b> of the time, beating the no-skill
            baseline (&ldquo;{r.baseline_label}&rdquo;, {r.baseline_accuracy}%) by <b>{edge.toFixed(1)} points</b>.
          </>
        ) : (
          <>
            The model called the direction right <b>{r.direction_accuracy}%</b> of the time, but simply guessing &ldquo;
            {r.baseline_label}&rdquo; would have scored <b>{r.baseline_accuracy}%</b>. For {r.ticker} at this horizon,
            the model has <b>no edge</b> over the baseline.
          </>
        )}
      </div>

      {/* Headline metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Metric
          label="Direction accuracy"
          value={`${r.direction_accuracy}%`}
          note={`Baseline: ${r.baseline_accuracy}% (${r.baseline_label})`}
          tone={beats ? "good" : "warn"}
        />
        <Metric
          label="BUY/SELL accuracy"
          value={r.signal_accuracy === null ? "—" : `${r.signal_accuracy}%`}
          note={`${r.signal_count.toLocaleString()} calls`}
        />
        <Metric
          label="90% range coverage"
          value={`${r.range_coverage}%`}
          note="Should be close to 90%"
          tone={coverageOk ? "good" : "warn"}
        />
        <Metric label="Median price error" value={`${r.median_abs_error_pct}%`} note="Expected vs actual price" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Signals */}
        <div className="glass rounded-xl overflow-hidden">
          <h3 className="px-6 pt-5 pb-3 font-semibold text-foreground">By signal</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-muted-foreground">
                <th className="text-left px-6 py-3 font-medium">Signal</th>
                <th className="text-left px-6 py-3 font-medium">Count</th>
                <th className="text-left px-6 py-3 font-medium">Right</th>
                <th className="text-left px-6 py-3 font-medium">Means</th>
              </tr>
            </thead>
            <tbody>
              {(["BUY", "SELL", "HOLD"] as Signal[]).map((s) => (
                <tr key={s} className="border-b border-border/50 last:border-0">
                  <td
                    className={cn(
                      "px-6 py-3 font-medium",
                      s === "BUY" ? "text-green-400" : s === "SELL" ? "text-red-400" : "text-yellow-400",
                    )}
                  >
                    {s}
                  </td>
                  <td className="px-6 py-3">{r.signals[s].count}</td>
                  <td className="px-6 py-3">{r.signals[s].accuracy === null ? "—" : `${r.signals[s].accuracy}%`}</td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {s === "BUY" ? "price rose" : s === "SELL" ? "price fell" : "stayed in typical range"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Calibration */}
        <div className="glass rounded-xl overflow-hidden">
          <h3 className="px-6 pt-5 pb-1 font-semibold text-foreground">Is the confidence honest?</h3>
          <p className="px-6 pb-3 text-xs text-muted-foreground">
            BUY/SELL calls grouped by stated confidence. Well-calibrated means the two columns roughly match.
          </p>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-muted-foreground">
                <th className="text-left px-6 py-3 font-medium">Confidence</th>
                <th className="text-left px-6 py-3 font-medium">Calls</th>
                <th className="text-left px-6 py-3 font-medium">Stated</th>
                <th className="text-left px-6 py-3 font-medium">Actual</th>
              </tr>
            </thead>
            <tbody>
              {r.calibration.map((b) => (
                <tr key={b.range} className="border-b border-border/50 last:border-0">
                  <td className="px-6 py-3">{b.range}</td>
                  <td className="px-6 py-3">{b.count}</td>
                  <td className="px-6 py-3">{b.avg_confidence === null ? "—" : `${b.avg_confidence}%`}</td>
                  <td
                    className={cn(
                      "px-6 py-3",
                      b.count >= 20 && b.actual_accuracy !== null && b.avg_confidence !== null
                        ? Math.abs(b.actual_accuracy - b.avg_confidence) <= 7
                          ? "text-green-400"
                          : "text-yellow-400"
                        : "text-muted-foreground",
                    )}
                  >
                    {b.actual_accuracy === null ? "—" : `${b.actual_accuracy}%`}
                    {b.count > 0 && b.count < 20 && <span className="ml-1 text-xs">(few calls)</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <p className="text-xs text-muted-foreground leading-relaxed">
        Method: walk-forward. At each test date the model is fitted only on the year of prices before that date, and
        its forecast is compared with the actual price {r.months} month{r.months === 1 ? "" : "s"} later. Consecutive
        forecasts overlap in time, so results are less independent than the forecast count suggests. In the test
        period the price went up over {r.pct_periods_up}% of these windows. Past performance does not guarantee future
        results.
      </p>
    </div>
  )
}

function Metric({ label, value, note, tone }: { label: string; value: string; note?: string; tone?: "good" | "warn" }) {
  return (
    <div className="glass rounded-xl p-5">
      <p className="text-sm text-muted-foreground mb-1">{label}</p>
      <p className={cn("text-3xl font-bold", tone === "good" ? "text-green-400" : tone === "warn" ? "text-yellow-400" : "text-foreground")}>
        {value}
      </p>
      {note && <p className="text-xs text-muted-foreground mt-1">{note}</p>}
    </div>
  )
}
