"use client";

import { Bar, BarChart, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";

interface RatingDistributionProps {
    data: Array<{ rating: number; count: number }>;
}

// Gradient colors from light blue to dark blue based on value
const getColor = (value: number, max: number) => {
    const ratio = value / max;
    // From light blue (#93c5fd) to dark blue (#1d4ed8)
    const r = Math.round(147 - ratio * 118);
    const g = Math.round(197 - ratio * 119);
    const b = Math.round(253 - ratio * 37);
    return `rgb(${r}, ${g}, ${b})`;
};

export function RatingDistribution({ data }: RatingDistributionProps) {
    const chartData = (data || []).map((d) => ({ rating: d.rating.toString(), count: d.count }));
    const maxCount = Math.max(...chartData.map((d) => d.count), 1);

    return (
        <div className="h-[300px] w-full">
            <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis dataKey="rating" className="text-xs" tick={{ fill: "hsl(var(--muted-foreground))" }} />
                    <YAxis className="text-xs" tick={{ fill: "hsl(var(--muted-foreground))" }} />
                    <Tooltip
                        contentStyle={{
                            backgroundColor: "#ffffff",
                            border: "1px solid #e5e7eb",
                            borderRadius: "8px",
                            color: "#000000",
                            boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.1)",
                        }}
                        labelStyle={{ color: "#000000", fontWeight: "bold" }}
                        itemStyle={{ color: "#000000" }}
                        formatter={(value: number) => [`${value.toLocaleString()} đánh giá`, "Số lượng"]}
                    />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                        {chartData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={getColor(entry.count, maxCount)} />
                        ))}
                    </Bar>
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
}
