"use client"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { RetrainButton } from "./retrain-button"

interface ModelCardProps {
  model: {
    id: string
    name: string
    description: string
    status: "trained" | "training" | "not-trained"
    metrics: {
      rmse: number
      mae: number
      precision: number
      recall: number
    } | null
    lastTrained: string | null
  }
}

export function ModelCard({ model }: ModelCardProps) {
  const getStatusBadge = () => {
    switch (model.status) {
      case "trained":
        return <Badge variant="default">Trained</Badge>
      case "training":
        return <Badge variant="secondary">Training</Badge>
      case "not-trained":
        return <Badge variant="outline">Not Trained</Badge>
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="space-y-1">
            <CardTitle>{model.name}</CardTitle>
            <CardDescription>{model.description}</CardDescription>
          </div>
          {getStatusBadge()}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {model.metrics ? (
          <>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <div className="text-sm text-muted-foreground">RMSE</div>
                <div className="text-2xl font-bold">{model.metrics.rmse.toFixed(2)}</div>
              </div>
              <div className="space-y-1">
                <div className="text-sm text-muted-foreground">MAE</div>
                <div className="text-2xl font-bold">{model.metrics.mae.toFixed(2)}</div>
              </div>
              <div className="space-y-1">
                <div className="text-sm text-muted-foreground">Precision@K</div>
                <div className="text-2xl font-bold">{(model.metrics.precision * 100).toFixed(1)}%</div>
              </div>
              <div className="space-y-1">
                <div className="text-sm text-muted-foreground">Recall@K</div>
                <div className="text-2xl font-bold">{(model.metrics.recall * 100).toFixed(1)}%</div>
              </div>
            </div>
            {model.lastTrained && (
              <div className="text-sm text-muted-foreground">
                Cập nhật: {new Date(model.lastTrained).toLocaleString("vi-VN")}
              </div>
            )}
          </>
        ) : (
          <div className="flex items-center justify-center py-8">
            <div className="text-center space-y-3">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
              <p className="text-sm text-muted-foreground">Model đang training...</p>
            </div>
          </div>
        )}
        <RetrainButton modelId={model.id} isTraining={model.status === "training"} />
      </CardContent>
    </Card>
  )
}
