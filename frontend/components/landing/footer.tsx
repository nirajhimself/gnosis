import Link from "next/link"
import { TrendingUp } from "lucide-react"

const productLinks = [
  { label: "Dashboard", href: "/dashboard" },
  { label: "Predictions", href: "/predictions" },
  { label: "Watchlist", href: "/watchlist" },
  { label: "Insights", href: "/insights" },
]

export function Footer() {
  return (
    <footer className="border-t border-border py-16">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-10 lg:flex-row lg:justify-between">
          {/* Brand */}
          <div className="max-w-md">
            <Link href="/" className="flex items-center gap-2 mb-4">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
                <TrendingUp className="h-5 w-5 text-primary-foreground" />
              </div>
              <span className="text-xl font-bold text-foreground">Gnosis</span>
            </Link>
            <p className="text-sm text-muted-foreground leading-relaxed">
              Statistical stock forecasts with honest uncertainty. Not financial advice.
            </p>
          </div>

          {/* Product */}
          <nav aria-label="Footer">
            <h4 className="text-sm font-semibold text-foreground mb-4">Product</h4>
            <ul className="flex flex-col gap-3">
              {productLinks.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-sm text-muted-foreground hover:text-foreground transition-colors"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </div>

        <div className="mt-12 pt-8 border-t border-border">
          <p className="text-sm text-muted-foreground text-center">
            &copy; {new Date().getFullYear()} Gnosis. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  )
}
