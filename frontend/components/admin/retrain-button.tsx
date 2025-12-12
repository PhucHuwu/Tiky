"use client"

import { Button } from "@/components/ui/button"
import { RefreshCw } from "lucide-react"
import { useState } from "react"

interface RetrainButtonProps {
  modelId: string
  isTraining?: boolean
}

export function RetrainButton({ modelId, isTraining = false }: RetrainButtonProps) {
  const [loading, setLoading] = useState(false)

  const handleRetrain = async () => {
    setLoading(true)
    try {
      // TODO: Call API to retrain model
      console.log(`Retraining model: ${modelId}`)
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 2000))
      alert(`Model ${modelId} đang được retrain. Quá trình này có thể mất vài phút.`)
    } catch (error) {
      console.error("Error retraining model:", error)
      alert("Có lỗi xảy ra khi retrain model")
    } finally {
      setLoading(false)
    }
  }

  return (
    <Button onClick={handleRetrain} disabled={loading || isTraining} className="w-full gap-2">
      <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
      {loading ? "Đang Khởi Động..." : isTraining ? "Đang Training..." : "Retrain Model"}
    </Button>
  )
}
