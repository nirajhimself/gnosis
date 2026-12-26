import { Sigma, LineChart, Shield } from "lucide-react"

const features = [
  {
    icon: Sigma,
    title: "Transparent Model",
    description: "Forecasts come from a drift-and-volatility model fitted to the past year of daily prices. No black box.",
  },
  {
    icon: LineChart,
    title: "Real Market Data",
    description: "Every forecast starts from live prices and up-to-date history, and shows the date its data runs to.",
  },
  {
    icon: Shield,
    title: "Uncertainty Up Front",
    description:
      "Each forecast shows a 90% price range and the stock's volatility, so the downside is never hidden.",
  },
]

export function WhyChooseSection() {
  return (
    <section className="py-24 relative">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-16">
          <h2 className="text-3xl sm:text-4xl font-bold text-foreground mb-4">Why Choose Gnosis</h2>
          <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
            Clear numbers, real data, and no promises the model can't keep
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <div
              key={index}
              className="glass rounded-2xl p-8 hover:border-primary/30 transition-all hover:-translate-y-1"
            >
              <div className="mb-6 h-14 w-14 rounded-xl bg-primary/20 flex items-center justify-center">
                <feature.icon className="h-7 w-7 text-primary" />
              </div>
              <h3 className="text-xl font-semibold text-foreground mb-3">{feature.title}</h3>
              <p className="text-muted-foreground leading-relaxed">{feature.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
