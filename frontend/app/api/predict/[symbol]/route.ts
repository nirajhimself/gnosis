import { NextResponse } from "next/server"
import { SERVER_API_URL } from "@/lib/api-client"

export async function GET(request: Request, { params }: { params: Promise<{ symbol: string }> }) {
  const { symbol } = await params
  if (!symbol) {
    return NextResponse.json({ error: "Missing stock symbol" }, { status: 400 })
  }

  const months = new URL(request.url).searchParams.get("months") || "1"

  try {
    const backendRes = await fetch(
      `${SERVER_API_URL}/api/v1/prediction/${encodeURIComponent(symbol.toUpperCase())}?months=${encodeURIComponent(months)}`,
      { cache: "no-store" },
    )
    const data = await backendRes.json().catch(() => ({}))
    if (!backendRes.ok) {
      return NextResponse.json(
        { error: data.detail || data.error || "Prediction failed" },
        { status: backendRes.status },
      )
    }
    return NextResponse.json(data)
  } catch (err) {
    console.error("Prediction proxy error:", err)
    return NextResponse.json({ error: "Backend unreachable — is the API server running?" }, { status: 502 })
  }
}
