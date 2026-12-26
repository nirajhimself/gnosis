const formatters = new Map<string, Intl.NumberFormat>()

/** Format a price in its trading currency, e.g. ₹183.50 or $345.67. Falls back to USD. */
export function formatMoney(value: number | null | undefined, currency?: string | null): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—"
  const code = (currency || "USD").toUpperCase()
  let fmt = formatters.get(code)
  if (!fmt) {
    try {
      fmt = new Intl.NumberFormat(code === "INR" ? "en-IN" : "en-US", {
        style: "currency",
        currency: code,
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })
    } catch {
      // Unknown currency code: show the code itself
      return `${code} ${value.toFixed(2)}`
    }
    formatters.set(code, fmt)
  }
  return fmt.format(value)
}
