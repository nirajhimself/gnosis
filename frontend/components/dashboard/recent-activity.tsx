import { TrendingUp, Star, Search } from "lucide-react"

type Activity = {
  id: string
  type: "prediction" | "watchlist" | "search"
  symbol: string
  message: string
  timestamp: string
}

interface RecentActivityProps {
  activities: Activity[]
}

export function RecentActivity({ activities }: RecentActivityProps) {
  if (!activities || activities.length === 0) {
    return (
      <div className="glass rounded-xl p-6">
        <p className="text-muted-foreground text-sm">
          No recent activity
        </p>
      </div>
    )
  }

  return (
    <div className="glass rounded-xl p-6">
      <h3 className="text-sm font-semibold mb-4 text-foreground">
        Recent Activity
      </h3>

      <div className="space-y-4">
        {activities.map((activity) => (
          <div
            key={activity.id}
            className="flex items-start gap-3"
          >
            <div className="mt-1">
              {activity.type === "prediction" && (
                <TrendingUp className="h-4 w-4 text-primary" />
              )}
              {activity.type === "watchlist" && (
                <Star className="h-4 w-4 text-primary" />
              )}
              {activity.type === "search" && (
                <Search className="h-4 w-4 text-primary" />
              )}
            </div>

            <div className="flex-1">
              <p className="text-sm text-foreground">
                {activity.message}
              </p>
              <p className="text-xs text-muted-foreground">
                {activity.timestamp}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
