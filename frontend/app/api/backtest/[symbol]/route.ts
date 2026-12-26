import { NextResponse } from "next/server"
import { SERVER_API_URL } from "@/lib/api-client"

export async function GET(request: Request, { params }: { params: Promise<{ symbol: string }> }) {
  const { symbol } = await params
  const months = new URL(request.url).searchParams.get("months") || "1"

  try {
    const res = await fetch(
      `${SERVER_API_URL}/api/v1/backtest/${encodeURIComponent(symbol.toUpperCase())}?months=${encodeURIComponent(months)}`,
      { cache: "no-store" },
    )
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      return NextResponse.json({ error: data.detail || "Backtest failed" }, { status: res.status })
    }
    return NextResponse.json(data)
  } catch {
    return NextResponse.json({ error: "Backend unreachable — is the API server running?" }, { status: 502 })
  }
}
