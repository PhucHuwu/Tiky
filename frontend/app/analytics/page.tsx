"use client";

import { useState, useEffect } from "react";
import { RatingDistribution } from "@/components/charts/rating-distribution";
import { TopBooksChart } from "@/components/charts/top-books-chart";
import { PublisherStats } from "@/components/charts/publisher-stats";
import { YearlyTrends } from "@/components/charts/yearly-trends";
import { RatingByYearHeatmap } from "@/components/charts/rating-year-heatmap";
import { UserLeaderboard } from "@/components/charts/user-leaderboard";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { BarChart3, TrendingUp, Users, BookOpen, Loader2 } from "lucide-react";

interface ApiResponse {
    summary: {
        books: { total: number };
        ratings: { total: number };
        users: { total: number };
        rating_distribution: { mean?: number };
    };
    rating_distribution: { labels: number[]; values: number[] };
    top_books: Array<{ isbn: string; title: string; author: string; avg_rating: number; rating_count: number }>;
    top_publishers: Array<{ publisher: string; book_count: number }>;
    yearly_stats: { years: number[]; counts: number[] };
    rating_by_year_heatmap?: { data: Array<{ year: number; rating: number; count: number }> };
    user_activity_heatmap?: { data: Array<{ activity_level: string; avg_rating: number; user_count: number }> };
}

export default function AnalyticsPage() {
    const [data, setData] = useState<ApiResponse | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchData = async () => {
            try {
                setLoading(true);
                const response = await fetch("http://localhost:8000/api/analytics/charts");
                if (response.ok) {
                    const result = await response.json();
                    setData(result);
                }
            } catch (err) {
                console.error("Failed to fetch analytics:", err);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    // Transform API data for charts
    const ratingDistData =
        data?.rating_distribution?.labels?.map((rating, i) => ({
            rating,
            count: data.rating_distribution.values[i] || 0,
        })) || [];

    const yearlyData =
        data?.yearly_stats?.years?.map((year, i) => ({
            year,
            count: data.yearly_stats.counts[i] || 0,
        })) || [];

    const totalPublishers = data?.top_publishers?.length || 0;

    if (loading) {
        return (
            <div className="container mx-auto px-4 py-8 flex justify-center items-center min-h-[60vh]">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
        );
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="space-y-8">
                {/* Header */}
                <div className="space-y-2">
                    <h1 className="text-4xl font-bold">Thống Kê & Phân Tích</h1>
                    <p className="text-muted-foreground">Khám phá xu hướng và thống kê về sách, đánh giá và nhà xuất bản</p>
                </div>

                {/* Stats Overview */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Tổng Số Sách</CardTitle>
                            <BookOpen className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{data?.summary?.books?.total?.toLocaleString() || 0}</div>
                            <p className="text-xs text-muted-foreground">Trong hệ thống</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Tổng Đánh Giá</CardTitle>
                            <Users className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{data?.summary?.ratings?.total?.toLocaleString() || 0}</div>
                            <p className="text-xs text-muted-foreground">Từ {data?.summary?.users?.total?.toLocaleString() || 0} người dùng</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Đánh Giá Trung Bình</CardTitle>
                            <TrendingUp className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{data?.summary?.rating_distribution?.mean?.toFixed(1) || "N/A"}</div>
                            <p className="text-xs text-muted-foreground">Điểm trung bình</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Nhà Xuất Bản</CardTitle>
                            <BarChart3 className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{totalPublishers.toLocaleString()}</div>
                            <p className="text-xs text-muted-foreground">Top NXB</p>
                        </CardContent>
                    </Card>
                </div>

                {/* Charts Grid */}
                <div className="grid lg:grid-cols-2 gap-6">
                    {/* Rating Distribution */}
                    <Card>
                        <CardHeader>
                            <CardTitle>Phân Bố Đánh Giá</CardTitle>
                            <CardDescription>Histogram hiển thị phân bố rating từ 1-10</CardDescription>
                        </CardHeader>
                        <CardContent>
                            <RatingDistribution data={ratingDistData} />
                        </CardContent>
                    </Card>

                    {/* Top Books */}
                    <Card>
                        <CardHeader>
                            <CardTitle>Top 10 Sách Theo Rating</CardTitle>
                            <CardDescription>Các cuốn sách có đánh giá cao nhất</CardDescription>
                        </CardHeader>
                        <CardContent>
                            <TopBooksChart data={data?.top_books || []} />
                        </CardContent>
                    </Card>

                    {/* Publisher Stats */}
                    <Card>
                        <CardHeader>
                            <CardTitle>Thống Kê Nhà Xuất Bản</CardTitle>
                            <CardDescription>Top 10 nhà xuất bản có nhiều sách nhất</CardDescription>
                        </CardHeader>
                        <CardContent>
                            <PublisherStats data={data?.top_publishers || []} />
                        </CardContent>
                    </Card>

                    {/* Yearly Trends */}
                    <Card>
                        <CardHeader>
                            <CardTitle>Xu Hướng Theo Năm</CardTitle>
                            <CardDescription>Số lượng sách xuất bản theo năm</CardDescription>
                        </CardHeader>
                        <CardContent>
                            <YearlyTrends data={yearlyData} />
                        </CardContent>
                    </Card>
                </div>

                {/* Heatmaps Section */}
                <div className="space-y-6">
                    <div className="grid lg:grid-cols-2 gap-6">
                        <Card>
                            <CardHeader>
                                <CardTitle>Heatmap Rating Theo Năm</CardTitle>
                                <CardDescription>Phân bố đánh giá theo năm xuất bản sách</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <RatingByYearHeatmap data={data?.rating_by_year_heatmap?.data || []} />
                            </CardContent>
                        </Card>

                        {/* User Leaderboard */}
                        <Card>
                            <CardHeader>
                                <CardTitle>Bảng Xếp Hạng Users</CardTitle>
                                <CardDescription>Top users theo số lượng đánh giá sách</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <UserLeaderboard />
                            </CardContent>
                        </Card>
                    </div>
                </div>
            </div>
        </div>
    );
}
