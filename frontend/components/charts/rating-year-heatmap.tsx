"use client";

interface RatingByYearHeatmapProps {
    data: Array<{ year: number; rating: number; count: number }>;
}

// Color scale from light to dark based on count
const getColor = (count: number, maxCount: number) => {
    const ratio = Math.min(count / maxCount, 1);
    // From light green (#d1fae5) to dark green (#047857)
    const r = Math.round(209 - ratio * 205);
    const g = Math.round(250 - ratio * 130);
    const b = Math.round(229 - ratio * 142);
    return `rgb(${r}, ${g}, ${b})`;
};

export function RatingByYearHeatmap({ data }: RatingByYearHeatmapProps) {
    if (!data || data.length === 0) {
        return <div className="text-center text-muted-foreground py-8">Không có dữ liệu</div>;
    }

    // Get unique years and ratings
    const years = [...new Set(data.map((d) => d.year))].sort((a, b) => a - b);
    const ratings = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

    // Create lookup map
    const dataMap = new Map<string, number>();
    let maxCount = 1;
    data.forEach((d) => {
        const key = `${d.year}-${d.rating}`;
        dataMap.set(key, d.count);
        if (d.count > maxCount) maxCount = d.count;
    });

    // Take last 15 years if too many
    const displayYears = years.slice(-15);

    return (
        <div className="w-full overflow-x-auto">
            <div className="min-w-[600px]">
                {/* Header row - ratings */}
                <div className="flex mb-1">
                    <div className="w-16 text-xs text-muted-foreground text-right pr-2">Năm/Rating</div>
                    {ratings.map((rating) => (
                        <div key={rating} className="flex-1 text-center text-xs font-medium">
                            {rating}
                        </div>
                    ))}
                </div>

                {/* Data rows */}
                {displayYears.map((year) => (
                    <div key={year} className="flex mb-0.5">
                        <div className="w-16 text-xs text-muted-foreground text-right pr-2 flex items-center justify-end">{year}</div>
                        {ratings.map((rating) => {
                            const count = dataMap.get(`${year}-${rating}`) || 0;
                            return (
                                <div
                                    key={`${year}-${rating}`}
                                    className="flex-1 h-6 mx-0.5 rounded-sm cursor-pointer transition-transform hover:scale-110"
                                    style={{ backgroundColor: count > 0 ? getColor(count, maxCount) : "#f3f4f6" }}
                                    title={`Năm ${year}, Rating ${rating}: ${count.toLocaleString()} đánh giá`}
                                />
                            );
                        })}
                    </div>
                ))}

                {/* Legend */}
                <div className="flex items-center justify-end mt-4 gap-2">
                    <span className="text-xs text-muted-foreground">Ít</span>
                    <div className="flex gap-0.5">
                        {[0.1, 0.3, 0.5, 0.7, 1].map((ratio, i) => (
                            <div key={i} className="w-4 h-4 rounded-sm" style={{ backgroundColor: getColor(ratio * maxCount, maxCount) }} />
                        ))}
                    </div>
                    <span className="text-xs text-muted-foreground">Nhiều</span>
                </div>
            </div>
        </div>
    );
}
