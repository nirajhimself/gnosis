"use client"

import { useCallback, useEffect, useState } from "react"
import { StockSearch } from "@/components/dashboard/stock-search"
import { AccuracyMeter } from "@/components/dashboard/accuracy-meter"
import { PredictionCard } from "@/components/dashboard/prediction-card"
import { RecentActivity } from "@/components/dashboard/recent-activity"
import {
  EMPTY_STATS,
  PUBLIC_API_URL,
  WS_URL,
  signalToDirection,
  type Prediction,
  type Stats,
} from "@/lib/api-client"

type ApiStatus = "Checking..." | "Live" | "Offline"

export default function DashboardPage() {
  const [latest, setLatest] = useState<Prediction[]>([])
  const [loadingLatest, setLoadingLatest] = useState(true)
  const [stats, setStats] = useState<Stats>(EMPTY_STATS)
  const [apiStatus, setApiStatus] = useState<ApiStatus>("Checking...")
  const [wsConnected, setWsConnected] = useState(false)

  const refreshStats = useCallback(async () => {
    try {
      const res = await fetch(`${PUBLIC_API_URL}/api/v1/prediction/stats`)
      if (res.ok) setStats({ ...EMPTY_STATS, ...(await res.json()) })
    } catch {
      /* ignore */
    }
  }, [])

  // Initial data
  useEffect(() => {
    fetch(`${PUBLIC_API_URL}/health`)
      .then((r) => setApiStatus(r.ok ? "Live" : "Offline"))
      .catch(() => setApiStatus("Offline"))

    refreshStats()

    fetch(`${PUBLIC_API_URL}/api/v1/prediction/latest`)
      .then((r) => (r.ok ? r.json() : []))
      .then(setLatest)
      .catch(() => setLatest([]))
      .finally(() => setLoadingLatest(false))
  }, [refreshStats])

  // Live updates over WebSocket, with backoff reconnect that stops on unmount
  useEffect(() => {
    let ws: WebSocket | null = null
    let retry: ReturnType<typeof setTimeout> | undefined
    let attempts = 0
    let disposed = false

    const connect = () => {
      ws = new WebSocket(WS_URL)
      ws.onopen = () => {
        attempts = 0
        setWsConnected(true)
      }
      ws.onmessage = (event) => {
        let message: { type?: string; data?: Prediction }
        try {
          message = JSON.parse(event.data)
        } catch {
          return
        }
        if (message.type !== "new_prediction" || !message.data) return
        const incoming = message.data
        setLatest((prev) => [incoming, ...prev.filter((p) => p.ticker !== incoming.ticker)].slice(0, 10))
        refreshStats()
      }
      ws.onclose = () => {
        setWsConnected(false)
        if (disposed) return
        attempts += 1
        retry = setTimeout(connect, Math.min(30000, 1000 * 2 ** attempts))
      }
    }

    connect()
    return () => {
      disposed = true
      clearTimeout(retry)
      ws?.close()
    }
  }, [refreshStats])

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Welcome to Gnosis</h1>
          <p className="text-muted-foreground">Statistical price forecasts with live updates.</p>
        </div>
        <StockSearch />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Stat label="Predictions This Session" value={stats.total_predictions} />
        <Stat label="Avg. Confidence" value={`${stats.avg_confidence}%`} highlight />
        <Stat
          label="API Status"
          value={apiStatus}
          tone={apiStatus === "Live" ? "good" : apiStatus === "Offline" ? "bad" : undefined}
        />
        <Stat label="Live Feed" value={wsConnected ? "Connected" : "Reconnecting"} tone={wsConnected ? "good" : "bad"} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <h2 className="text-lg font-semibold mb-4">Latest Predictions</h2>

          {loadingLatest ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="glass rounded-xl h-56 animate-pulse" />
              ))}
            </div>
          ) : latest.length === 0 ? (
            <p className="text-muted-foreground">
              {apiStatus === "Offline" ? "Backend is offline — start the API server." : "No predictions available."}
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {latest.map((p) => (
                <PredictionCard
                  key={p.ticker}
                  symbol={p.ticker}
                  name={p.months ? `${p.months}-month forecast` : p.ticker}
                  currentPrice={p.current_price}
                  predictedPrice={p.predicted_price}
                  confidence={Math.round(p.confidence * 100)}
                  direction={signalToDirection(p.signal)}
                  confidenceBasis={p.confidence_basis}
                  currency={p.currency}
                />
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-col gap-6">
          <AccuracyMeter accuracy={stats.avg_confidence} />
          <RecentActivity
            activities={stats.recent_activity.map((item, index) => ({
              id: `${item.timestamp}-${index}`,
              type: "prediction" as const,
              symbol: item.ticker,
              message: `${item.ticker}: ${item.signal}${item.months ? ` (${item.months}M)` : ""} · ${Math.round(item.confidence * 100)}%`,
              timestamp: new Date(item.timestamp).toLocaleString(),
            }))}
          />
        </div>
      </div>
    </div>
  )
}

function Stat({
  label,
  value,
  highlight,
  tone,
}: {
  label: string
  value: number | string
  highlight?: boolean
  tone?: "good" | "bad"
}) {
  const color = tone === "good" ? "text-green-400" : tone === "bad" ? "text-red-400" : highlight ? "text-primary" : "text-foreground"
  return (
    <div className="glass rounded-xl p-6">
      <p className="text-sm text-muted-foreground mb-1">{label}</p>
      <p className={`text-3xl font-bold ${color}`}>{value}</p>
    </div>
  )
}
