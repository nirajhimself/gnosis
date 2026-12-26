import { CalendarRange, Ruler, Globe } from "lucide-react"

const stats = [
  {
    icon: CalendarRange,
    value: "1–12 mo",
    label: "Forecast horizons",
  },
  {
    icon: Ruler,
    value: "90%",
    label: "Price range shown with every forecast",
  },
  {
    icon: Globe,
    value: "Global",
    label: "Any Yahoo Finance ticker, e.g. AAPL or RELIANCE.NS",
  },
]

export function StatsSection() {
  return (
    <section className="py-24 relative">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {stats.map((stat, index) => (
            <div key={index} className="glass rounded-2xl p-8 text-center hover:border-primary/30 transition-colors">
              <div className="mx-auto mb-4 h-12 w-12 rounded-xl bg-primary/20 flex items-center justify-center">
                <stat.icon className="h-6 w-6 text-primary" />
              </div>
              <p className="text-4xl font-bold text-foreground mb-2">{stat.value}</p>
              <p className="text-sm text-muted-foreground">{stat.label}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
