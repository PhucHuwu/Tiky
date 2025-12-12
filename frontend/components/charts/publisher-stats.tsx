"use client";

import { Bar, BarChart, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";

interface PublisherStatsProps {
    data: Array<{ publisher: string; book_count: number }>;
}

// Gradient colors from light purple to dark purple based on value
const getColor = (value: number, max: number) => {
    const ratio = value / max;
    // From light purple (#ddd6fe) to dark purple (#6d28d9)
    const r = Math.round(221 - ratio * 112);
    const g = Math.round(214 - ratio * 174);
    const b = Math.round(254 - ratio * 37);
    return `rgb(${r}, ${g}, ${b})`;
};

export function PublisherStats({ data }: PublisherStatsProps) {
    const chartData = (data || []).map((d) => ({
        publisher: d.publisher.length > 12 ? d.publisher.substring(0, 12) + "..." : d.publisher,
        fullPublisher: d.publisher,
        count: d.book_count,
    }));
    const maxCount = Math.max(...chartData.map((d) => d.count), 1);

    return (
        <div className="h-[300px] w-full">
            <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 60 }}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis
                        dataKey="publisher"
                        angle={-45}
                        textAnchor="end"
                        height={60}
                        className="text-xs"
                        tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 10 }}
                    />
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
                        formatter={(value: number) => [`${value.toLocaleString()} sách`, "Số lượng"]}
                        labelFormatter={(label) => {
                            const item = chartData.find((d) => d.publisher === label);
                            return item?.fullPublisher || label;
                        }}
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
