"use client"

import { useEffect, useRef, useState } from "react"
import Link from "next/link"
import type { Prediction } from "@/lib/api-client"
import { formatMoney } from "@/lib/format"
import { cn } from "@/lib/utils"

interface PredictionFormProps {
  initialSymbol?: string
}

const SIGNAL_COLOR = { BUY: "text-green-400", SELL: "text-red-400", HOLD: "text-yellow-400" } as const

export function PredictionForm({ initialSymbol }: PredictionFormProps) {
  const [symbol, setSymbol] = useState(initialSymbol || "")
  const [months, setMonths] = useState("1")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [prediction, setPrediction] = useState<Prediction | null>(null)
  const autoRan = useRef(false)

  async function run(sym: string, m: string) {
    const clean = sym.trim().toUpperCase()
    if (!clean) {
      setError("Please enter a stock symbol")
      return
    }
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`/api/predict/${encodeURIComponent(clean)}?months=${m}`)
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || "Prediction failed")
      setPrediction(data)
    } catch (err) {
      setPrediction(null)
      setError(err instanceof Error ? err.message : "Something went wrong")
    } finally {
      setLoading(false)
    }
  }

  // Arriving from search (/predictions?symbol=XYZ) runs the prediction right away
  useEffect(() => {
    if (initialSymbol && !autoRan.current) {
      autoRan.current = true
      run(initialSymbol, months)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSymbol])

  return (
    <div className="glass rounded-2xl p-6">
      <form
        onSubmit={(e) => {
          e.preventDefault()
          run(symbol, months)
        }}
        className="flex flex-col lg:flex-row gap-4 items-stretch lg:items-end"
      >
        <div className="flex flex-col gap-2 flex-1">
          <label htmlFor="pf-symbol" className="text-sm text-muted-foreground">
            Stock Symbol
          </label>
          <input
            id="pf-symbol"
            type="text"
            placeholder="e.g. AAPL, MSFT, RELIANCE.NS"
            value={symbol}
            onChange={(e) => {
              setSymbol(e.target.value.toUpperCase())
              setError(null)
            }}
            className="px-4 py-2 rounded-lg bg-input border border-border text-foreground"
          />
        </div>

        <div className="flex flex-col gap-2">
          <label htmlFor="pf-months" className="text-sm text-muted-foreground">
            Prediction Horizon
          </label>
          <select
            id="pf-months"
            value={months}
            onChange={(e) => setMonths(e.target.value)}
            className="px-4 py-2 rounded-lg bg-input border border-border text-foreground"
          >
            <option value="1">1 Month</option>
            <option value="3">3 Months</option>
            <option value="6">6 Months</option>
            <option value="12">12 Months</option>
          </select>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="px-6 py-2 rounded-lg bg-primary text-primary-foreground font-medium disabled:opacity-60"
        >
          {loading ? "Generating..." : "Generate Prediction"}
        </button>
      </form>

      {error && (
        <p role="alert" className="text-red-500 mt-4 text-sm">
          {error}
        </p>
      )}

      {prediction && !error && (
        <div className="mt-6 p-5 rounded-xl bg-sidebar border border-border">
          <div className="flex items-baseline justify-between mb-4 gap-4 flex-wrap">
            <h3 className="text-lg font-semibold">
              {prediction.ticker}
              <span className="ml-2 text-sm font-normal text-muted-foreground">
                {prediction.months}-month forecast{prediction.as_of ? ` · data as of ${prediction.as_of}` : ""}
              </span>
            </h3>
            <span className={cn("text-xl font-bold", SIGNAL_COLOR[prediction.signal])}>{prediction.signal}</span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <Field label="Current Price" value={formatMoney(prediction.current_price, prediction.currency)} />
            <Field
              label="Expected Price"
              value={formatMoney(prediction.predicted_price, prediction.currency)}
              sub={`${prediction.percent_change >= 0 ? "+" : ""}${prediction.percent_change.toFixed(2)}%`}
              subClass={prediction.percent_change >= 0 ? "text-green-400" : "text-red-400"}
            />
            {prediction.price_range && (
              <Field
                label={`${Math.round(prediction.price_range.interval * 100)}% Range`}
                value={`${formatMoney(prediction.price_range.low, prediction.currency)} – ${formatMoney(prediction.price_range.high, prediction.currency)}`}
              />
            )}
            <Field
              label="Signal Confidence"
              value={`${Math.round(prediction.confidence * 100)}%`}
              sub={prediction.confidence_basis ?? (prediction.prob_up !== undefined ? `P(up) ${Math.round(prediction.prob_up * 100)}%` : undefined)}
            />
            {prediction.annualized_volatility !== undefined && (
              <Field label="Annualized Volatility" value={`${prediction.annualized_volatility.toFixed(1)}%`} />
            )}
          </div>

          <p className="mt-4 text-xs text-muted-foreground">
            {prediction.model ? `Model: ${prediction.model}. ` : ""}
            Forecasts are statistical estimates from past prices, not financial advice.{" "}
            <Link
              href={`/backtest?symbol=${encodeURIComponent(prediction.ticker)}&months=${prediction.months ?? months}`}
              className="text-primary hover:underline"
            >
              How has this model done on {prediction.ticker}? →
            </Link>
          </p>
        </div>
      )}
    </div>
  )
}

function Field({ label, value, sub, subClass }: { label: string; value: string; sub?: string; subClass?: string }) {
  return (
    <div>
      <p className="text-muted-foreground">{label}</p>
      <p className="font-semibold">{value}</p>
      {sub && <p className={cn("text-xs", subClass ?? "text-muted-foreground")}>{sub}</p>}
    </div>
  )
}
