import Link from "next/link"
import { Button } from "@/components/ui/button"
import { ArrowRight, TrendingUp } from "lucide-react"

export function HeroSection() {
  return (
    <section className="relative min-h-screen flex items-center justify-center overflow-hidden pt-16">
      {/* Background gradient */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-primary/20 via-background to-background" />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8 py-24">
        <div className="text-center">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-4 py-1.5 mb-8">
            <span className="text-sm text-primary">Statistical Forecasts · Live Market Data</span>
          </div>

          {/* Headline */}
          <h1 className="text-4xl sm:text-5xl lg:text-7xl font-bold tracking-tight text-foreground mb-6">
            See Where Stocks
            <br />
            <span className="text-primary">Could Be Headed</span>
          </h1>

          {/* Subtext */}
          <p className="mx-auto max-w-2xl text-lg text-muted-foreground mb-10 leading-relaxed">
            Forecasts built from each stock&apos;s own price history, with an honest range of outcomes and a confidence
            figure that says exactly what it measures. A research aid, not financial advice.
          </p>

          {/* Buttons */}
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Button asChild size="lg" className="bg-primary text-primary-foreground hover:bg-primary/90">
              <Link href="/predictions">
                Start Predicting
                <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
            <Button
              asChild
              size="lg"
              variant="outline"
              className="border-border text-foreground hover:bg-secondary bg-transparent"
            >
              <Link href="/dashboard">Explore Demo</Link>
            </Button>
          </div>
        </div>

        {/* Floating Stock Cards */}
        <div className="absolute top-1/4 left-8 hidden lg:block animate-pulse">
          <div className="glass rounded-xl p-4 flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-green-500/20 flex items-center justify-center">
              <TrendingUp className="h-5 w-5 text-green-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">AAPL</p>
              <p className="text-xs text-muted-foreground">3-month forecast</p>
            </div>
          </div>
        </div>

        <div className="absolute top-1/3 right-8 hidden lg:block animate-pulse" style={{ animationDelay: "0.5s" }}>
          <div className="glass rounded-xl p-4 flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-green-500/20 flex items-center justify-center">
              <TrendingUp className="h-5 w-5 text-green-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">NVDA</p>
              <p className="text-xs text-muted-foreground">90% price range</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
