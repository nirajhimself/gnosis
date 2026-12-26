import { InsightsOverview } from "@/components/insights/insights-overview"
import { PredictionResults } from "@/components/predictions/prediction-results"
import { EMPTY_STATS, SERVER_API_URL, type Prediction, type Stats } from "@/lib/api-client"

async function getJson<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${SERVER_API_URL}${path}`, { cache: "no-store" })
    return res.ok ? ((await res.json()) as T) : null
  } catch {
    return null
  }
}

export default async function InsightsPage() {
  const [outlook, stats] = await Promise.all([
    getJson<Prediction[]>("/api/v1/prediction/latest?months=3"),
    getJson<Stats>("/api/v1/prediction/stats"),
  ])
  const s = { ...EMPTY_STATS, ...(stats ?? {}) }
  const ranked = [...(outlook ?? [])].sort((a, b) => b.percent_change - a.percent_change)

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Insights</h1>
        <p className="text-muted-foreground">Session activity and a 3-month outlook for featured stocks.</p>
      </div>

      <InsightsOverview
        totalPredictions={s.total_predictions}
        upPredictions={s.signals.BUY}
        downPredictions={s.signals.SELL}
        avgConfidence={s.avg_confidence}
      />

      <div>
        <h2 className="text-lg font-semibold text-foreground mb-4">3-Month Outlook (ranked by expected change)</h2>
        <PredictionResults
          predictions={ranked}
          emptyMessage={outlook === null ? "Backend unreachable — start the API server." : "No data available."}
        />
      </div>
    </div>
  )
}
