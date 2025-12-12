"use client";

import { Bar, BarChart, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";

interface TopBooksChartProps {
    data: Array<{ isbn: string; title: string; author: string; avg_rating: number; rating_count: number }>;
}

// Custom tick component for single-line text
const CustomYAxisTick = ({ x, y, payload }: { x: number; y: number; payload: { value: string } }) => {
    return (
        <text x={x} y={y} dy={4} textAnchor="end" fill="hsl(var(--muted-foreground))" fontSize={11} style={{ whiteSpace: "nowrap" }}>
            {payload.value}
        </text>
    );
};

// Gradient colors from light orange to dark orange based on rating
const getColor = (rating: number) => {
    // Rating 0-10, map to color gradient
    const ratio = rating / 10;
    // From light orange (#fed7aa) to dark orange (#c2410c)
    const r = Math.round(254 - ratio * 60);
    const g = Math.round(215 - ratio * 150);
    const b = Math.round(170 - ratio * 158);
    return `rgb(${r}, ${g}, ${b})`;
};

export function TopBooksChart({ data }: TopBooksChartProps) {
    const chartData = (data || []).map((d) => ({
        title: d.title.length > 18 ? d.title.substring(0, 18) + "..." : d.title,
        fullTitle: d.title,
        rating: d.avg_rating,
    }));

    return (
        <div className="h-[380px] w-full">
            <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} layout="vertical" margin={{ top: 5, right: 30, left: 5, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis type="number" domain={[0, 10]} className="text-xs" tick={{ fill: "hsl(var(--muted-foreground))" }} />
                    <YAxis dataKey="title" type="category" width={130} tick={CustomYAxisTick} interval={0} />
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
                        formatter={(value: number) => [`${value.toFixed(1)}`, "Rating"]}
                        labelFormatter={(label) => {
                            const item = chartData.find((d) => d.title === label);
                            return item?.fullTitle || label;
                        }}
                    />
                    <Bar dataKey="rating" radius={[0, 4, 4, 0]}>
                        {chartData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={getColor(entry.rating)} />
                        ))}
                    </Bar>
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
}
