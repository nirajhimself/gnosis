import { Radio, Globe, Newspaper } from "lucide-react"

const features = [
  {
    icon: Radio,
    title: "Live Updates",
    description: "Prices refresh every 30 seconds, and new predictions appear on the dashboard instantly.",
  },
  {
    icon: Globe,
    title: "Global Coverage",
    description: "Track and forecast any ticker Yahoo Finance covers, including US and Indian (NSE) stocks.",
  },
  {
    icon: Newspaper,
    title: "News Sentiment",
    description: "Recent headlines are scored for sentiment and combined with the price forecast.",
  },
]

export function FeaturesSection() {
  return (
    <section className="py-24 relative bg-secondary/30">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <div key={index} className="glass rounded-2xl p-8 hover:border-primary/30 transition-colors">
              <div className="flex items-start gap-4">
                <div className="h-12 w-12 rounded-xl bg-primary/20 flex items-center justify-center flex-shrink-0">
                  <feature.icon className="h-6 w-6 text-primary" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-foreground mb-2">{feature.title}</h3>
                  <p className="text-muted-foreground">{feature.description}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
