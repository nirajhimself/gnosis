"use client"

import { useSearchParams } from "next/navigation"
import { PredictionForm } from "./prediction-form"

export function PredictionFormWrapper() {
  const searchParams = useSearchParams()
  const symbol = searchParams.get("symbol") || undefined

  return <PredictionForm initialSymbol={symbol} />
}
