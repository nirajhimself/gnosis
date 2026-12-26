import { Suspense } from "react"
import { StockSearch } from "@/components/dashboard/stock-search"
import { PredictionFormWrapper } from "@/components/predictions/prediction-form-wrapper"
import { PredictionResults } from "@/components/predictions/prediction-results"
import { SERVER_API_URL, type Prediction } from "@/lib/api-client"

async function getFeatured(): Promise<Prediction[] | null> {
  try {
    // /latest does not count toward session stats, unlike /prediction/{ticker}
    const res = await fetch(`${SERVER_API_URL}/api/v1/prediction/latest?months=1`, { cache: "no-store" })
    return res.ok ? await res.json() : null
  } catch {
    return null
  }
}

export default async function PredictionsPage() {
  const featured = await getFeatured()

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Stock Predictions</h1>
          <p className="text-muted-foreground">Forecast any symbol over 1–12 months, with an uncertainty range.</p>
        </div>
        <StockSearch />
      </div>

      <Suspense fallback={<div className="glass rounded-2xl p-6 h-32 animate-pulse" />}>
        <PredictionFormWrapper />
      </Suspense>

      <div>
        <h2 className="text-lg font-semibold text-foreground mb-4">Featured · 1-Month Outlook</h2>
        <PredictionResults
          predictions={featured ?? []}
          emptyMessage={featured === null ? "Backend unreachable — start the API server to see forecasts." : undefined}
        />
      </div>
    </div>
  )
}
