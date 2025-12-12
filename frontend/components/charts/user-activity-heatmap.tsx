"use client";

interface UserActivityHeatmapProps {
    data: Array<{ activity_level: string; avg_rating: number; user_count: number }>;
}

// Color scale from light to dark based on user count
const getColor = (count: number, maxCount: number) => {
    const ratio = Math.min(count / maxCount, 1);
    // From light blue (#dbeafe) to dark blue (#1e40af)
    const r = Math.round(219 - ratio * 189);
    const g = Math.round(234 - ratio * 170);
    const b = Math.round(254 - ratio * 79);
    return `rgb(${r}, ${g}, ${b})`;
};

export function UserActivityHeatmap({ data }: UserActivityHeatmapProps) {
    if (!data || data.length === 0) {
        return <div className="text-center text-muted-foreground py-8">Không có dữ liệu</div>;
    }

    // Define activity levels order
    const activityLevels = ["1-5", "6-10", "11-20", "21-50", "50+"];
    const ratings = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

    // Create lookup map
    const dataMap = new Map<string, number>();
    let maxCount = 1;
    data.forEach((d) => {
        const key = `${d.activity_level}-${d.avg_rating}`;
        dataMap.set(key, d.user_count);
        if (d.user_count > maxCount) maxCount = d.user_count;
    });

    return (
        <div className="w-full overflow-x-auto">
            <div className="min-w-[500px]">
                {/* Header row - ratings */}
                <div className="flex mb-1">
                    <div className="w-24 text-xs text-muted-foreground text-right pr-2">Số ratings</div>
                    {ratings.map((rating) => (
                        <div key={rating} className="flex-1 text-center text-xs font-medium">
                            {rating}
                        </div>
                    ))}
                </div>

                {/* Data rows */}
                {activityLevels.map((level) => (
                    <div key={level} className="flex mb-0.5">
                        <div className="w-24 text-xs text-muted-foreground text-right pr-2 flex items-center justify-end">{level}</div>
                        {ratings.map((rating) => {
                            const count = dataMap.get(`${level}-${rating}`) || 0;
                            return (
                                <div
                                    key={`${level}-${rating}`}
                                    className="flex-1 h-8 mx-0.5 rounded-sm cursor-pointer transition-transform hover:scale-110"
                                    style={{ backgroundColor: count > 0 ? getColor(count, maxCount) : "#f3f4f6" }}
                                    title={`Users với ${level} ratings, avg rating ${rating}: ${count.toLocaleString()} users`}
                                />
                            );
                        })}
                    </div>
                ))}

                {/* Legend */}
                <div className="flex items-center justify-end mt-4 gap-2">
                    <span className="text-xs text-muted-foreground">Ít users</span>
                    <div className="flex gap-0.5">
                        {[0.1, 0.3, 0.5, 0.7, 1].map((ratio, i) => (
                            <div key={i} className="w-4 h-4 rounded-sm" style={{ backgroundColor: getColor(ratio * maxCount, maxCount) }} />
                        ))}
                    </div>
                    <span className="text-xs text-muted-foreground">Nhiều users</span>
                </div>
            </div>
        </div>
    );
}
