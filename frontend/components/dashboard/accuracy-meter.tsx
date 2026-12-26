interface AccuracyMeterProps {
  accuracy: number
}

export function AccuracyMeter({ accuracy }: AccuracyMeterProps) {
  const radius = 60
  const strokeWidth = 8
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (Math.min(100, Math.max(0, accuracy)) / 100) * circumference

  return (
    <div className="glass rounded-2xl p-6">
      <h3 className="text-lg font-semibold text-foreground mb-4">Avg. Confidence</h3>
      <div className="flex items-center justify-center">
        <div className="relative">
          <svg width="140" height="140" className="-rotate-90">
            {/* Background circle */}
            <circle
              cx="70"
              cy="70"
              r={radius}
              fill="none"
              stroke="currentColor"
              strokeWidth={strokeWidth}
              className="text-muted"
            />
            {/* Progress circle */}
            <circle
              cx="70"
              cy="70"
              r={radius}
              fill="none"
              stroke="currentColor"
              strokeWidth={strokeWidth}
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              strokeLinecap="round"
              className="text-primary transition-all duration-1000"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-3xl font-bold text-foreground">{Math.round(accuracy)}%</span>
          </div>
        </div>
      </div>
      <p className="text-sm text-muted-foreground text-center mt-4">Model-estimated, this session</p>
    </div>
  )
}
