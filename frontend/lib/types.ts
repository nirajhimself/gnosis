export interface Profile {
  id: string
  name: string | null
  email: string | null
  avatar_url: string | null
  created_at: string
}

export interface WatchlistItem {
  id: string
  user_id: string
  symbol: string
  company_name: string | null
  added_at: string
}

export interface Prediction {
  id: string
  user_id: string
  symbol: string
  prediction_date: string
  predicted_price: number | null
  confidence: number | null
  direction: "up" | "down" | "neutral"
  created_at: string
}

export interface StockData {
  symbol: string
  name: string
  price: number
  change: number
  changePercent: number
}
