import { TrendingUp, TrendingDown, BarChart3, Target } from "lucide-react"

interface InsightsOverviewProps {
  totalPredictions: number
  upPredictions: number
  downPredictions: number
  avgConfidence: number
}

export function InsightsOverview({
  totalPredictions,
  upPredictions,
  downPredictions,
  avgConfidence,
}: InsightsOverviewProps) {
  const stats = [
    {
      icon: BarChart3,
      label: "Total Predictions",
      value: totalPredictions.toString(),
      color: "text-primary",
      bgColor: "bg-primary/20",
    },
    {
      icon: TrendingUp,
      label: "Bullish Predictions",
      value: upPredictions.toString(),
      color: "text-green-400",
      bgColor: "bg-green-500/20",
    },
    {
      icon: TrendingDown,
      label: "Bearish Predictions",
      value: downPredictions.toString(),
      color: "text-red-400",
      bgColor: "bg-red-500/20",
    },
    {
      icon: Target,
      label: "Avg Confidence",
      value: `${avgConfidence.toFixed(1)}%`,
      color: "text-primary",
      bgColor: "bg-primary/20",
    },
  ]

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {stats.map((stat, index) => (
        <div key={index} className="glass rounded-xl p-6">
          <div className="flex items-center gap-4">
            <div className={`h-12 w-12 rounded-xl ${stat.bgColor} flex items-center justify-center`}>
              <stat.icon className={`h-6 w-6 ${stat.color}`} />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">{stat.label}</p>
              <p className="text-2xl font-bold text-foreground">{stat.value}</p>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
