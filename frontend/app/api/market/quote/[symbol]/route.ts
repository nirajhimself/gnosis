import { NextResponse } from "next/server"
import { SERVER_API_URL } from "@/lib/api-client"

export async function GET(_: Request, { params }: { params: Promise<{ symbol: string }> }) {
  const { symbol } = await params

  try {
    const res = await fetch(
      `${SERVER_API_URL}/api/v1/market/quote/${encodeURIComponent(symbol.toUpperCase())}`,
      { cache: "no-store" },
    )
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      return NextResponse.json({ error: data.detail || "Price fetch failed" }, { status: res.status })
    }
    return NextResponse.json(data)
  } catch {
    return NextResponse.json({ error: "Backend unreachable" }, { status: 502 })
  }
}
