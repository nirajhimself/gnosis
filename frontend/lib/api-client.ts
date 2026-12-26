// Shared config + types for talking to the FastAPI backend.

/** Backend URL for browser code (set NEXT_PUBLIC_API_URL in .env.local). */
export const PUBLIC_API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"

/** Backend URL for server code (route handlers / server components). */
export const SERVER_API_URL = process.env.API_URL || PUBLIC_API_URL

export const WS_URL = PUBLIC_API_URL.replace(/^http/, "ws") + "/ws/live"

export type Signal = "BUY" | "SELL" | "HOLD"

export interface Prediction {
  ticker: string
  current_price: number
  predicted_price: number
  price_range?: { low: number; high: number; interval: number }
  percent_change: number
  prob_up?: number
  signal: Signal
  /** 0–1: model probability that the signal's direction call is right */
  confidence: number
  /** What `confidence` measures, e.g. "P(price rises)" or "P(stays within ±9.7%)" */
  confidence_basis?: string
  hold_band_pct?: number
  annualized_volatility?: number
  months?: number
  prediction_horizon?: string
  as_of?: string
  model?: string
}

export interface Quote {
  symbol: string
  price: number
  currency?: string | null
  previous_close?: number
  change?: number
  change_percent?: number
}

export interface Stats {
  total_predictions: number
  avg_confidence: number
  signals: Record<Signal, number>
  recent_activity: {
    ticker: string
    signal: Signal
    confidence: number
    months?: number
    timestamp: string
  }[]
}

export const EMPTY_STATS: Stats = {
  total_predictions: 0,
  avg_confidence: 0,
  signals: { BUY: 0, SELL: 0, HOLD: 0 },
  recent_activity: [],
}

export function signalToDirection(signal: Signal): "up" | "down" | "neutral" {
  return signal === "BUY" ? "up" : signal === "SELL" ? "down" : "neutral"
}

export async function apiClient<T>(endpoint: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${PUBLIC_API_URL}${endpoint}`, init)
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || error.error || `Request failed (${response.status})`)
  }
  return response.json()
}
