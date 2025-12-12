"use client"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Bar, BarChart, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts"

interface ModelEvaluationProps {
  models: Array<{
    id: string
    name: string
    metrics: {
      rmse: number
      mae: number
      precision: number
      recall: number
    }
  }>
}

export function ModelEvaluation({ models }: ModelEvaluationProps) {
  // Transform data for comparison chart
  const comparisonData = models.map((model) => ({
    name: model.name.split(" ")[0], // Shorten name
    RMSE: model.metrics.rmse,
    MAE: model.metrics.mae,
    Precision: model.metrics.precision,
    Recall: model.metrics.recall,
  }))

  return (
    <div className="space-y-6">
      {/* Metrics Table */}
      <Card>
        <CardHeader>
          <CardTitle>Bảng So Sánh Metrics</CardTitle>
          <CardDescription>Chi tiết đánh giá từng model</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left p-3 font-semibold">Model</th>
                  <th className="text-center p-3 font-semibold">RMSE</th>
                  <th className="text-center p-3 font-semibold">MAE</th>
                  <th className="text-center p-3 font-semibold">Precision@K</th>
                  <th className="text-center p-3 font-semibold">Recall@K</th>
                </tr>
              </thead>
              <tbody>
                {models.map((model) => (
                  <tr key={model.id} className="border-b border-border hover:bg-muted/50 transition-colors">
                    <td className="p-3 font-medium">{model.name}</td>
                    <td className="p-3 text-center">{model.metrics.rmse.toFixed(3)}</td>
                    <td className="p-3 text-center">{model.metrics.mae.toFixed(3)}</td>
                    <td className="p-3 text-center">{(model.metrics.precision * 100).toFixed(1)}%</td>
                    <td className="p-3 text-center">{(model.metrics.recall * 100).toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Comparison Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Biểu Đồ So Sánh</CardTitle>
          <CardDescription>Visualization các metrics giữa các models</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-[400px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparisonData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                <XAxis dataKey="name" className="text-xs" tick={{ fill: "hsl(var(--muted-foreground))" }} />
                <YAxis className="text-xs" tick={{ fill: "hsl(var(--muted-foreground))" }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "hsl(var(--popover))",
                    border: "1px solid hsl(var(--border))",
                    borderRadius: "var(--radius)",
                  }}
                  labelStyle={{ color: "hsl(var(--popover-foreground))" }}
                />
                <Legend />
                <Bar dataKey="RMSE" fill="hsl(var(--chart-1))" radius={[4, 4, 0, 0]} />
                <Bar dataKey="MAE" fill="hsl(var(--chart-2))" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Precision" fill="hsl(var(--chart-3))" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Recall" fill="hsl(var(--chart-4))" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
