"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Star, TrendingUp, Sparkles } from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";
import { RecommendationRow } from "@/components/recommendation-row";
import { useUser } from "@/lib/user-context";

interface Book {
    isbn: string;
    title: string;
    author: string;
    avg_rating?: number;
    rating_count?: number;
    image_url?: string;
    predicted_rating?: number;
}

export function RecommendationSection() {
    const [topBooks, setTopBooks] = useState<Book[]>([]);
    const [loading, setLoading] = useState(true);
    const { user, isLoggedIn } = useUser();

    useEffect(() => {
        const fetchData = async () => {
            try {
                setLoading(true);

                // Fetch top books for trending section
                const topResponse = await fetch("http://localhost:8000/api/books/top?limit=5&min_ratings=100");
                if (topResponse.ok) {
                    const topData = await topResponse.json();
                    setTopBooks(topData);
                }
            } catch (err) {
                console.error("Failed to fetch data:", err);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    if (loading) {
        return (
            <div className="space-y-8">
                <div className="animate-pulse">
                    {/* ... Skeleton Loading ... */}
                    <div className="h-8 bg-muted rounded w-48 mb-6" />
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        {[1, 2, 3].map((i) => (
                            <Card key={i}>
                                <CardContent className="p-4">
                                    <div className="flex gap-4">
                                        <div className="w-24 h-36 bg-muted rounded" />
                                        <div className="flex-1 space-y-2">
                                            <div className="h-4 bg-muted rounded" />
                                            <div className="h-3 bg-muted rounded w-2/3" />
                                        </div>
                                    </div>
                                </CardContent>
                            </Card>
                        ))}
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="space-y-12">
            {/* 1. Personalized Recommendations (Hybrid) */}
            {isLoggedIn && user ? (
                <>
                    <RecommendationRow
                        title="Gợi Ý Dành Riêng Cho Bạn"
                        model="hybrid"
                        endpoint={`/api/recommendations/${user.user_id}`}
                        icon="sparkles"
                        description="Được tuyển chọn bởi Hybrid AI tối ưu nhất cho sở thích của bạn"
                    />

                    {/* 2. User-Based CF */}
                    <RecommendationRow
                        title="Cộng Đồng Có Gu Giống Bạn"
                        model="user_based_cf"
                        endpoint={`/api/recommendations/${user.user_id}`}
                        icon="users"
                        description="Những cuốn sách được yêu thích bởi người đọc có cùng sở thích với bạn"
                    />
                </>
            ) : (
                <div className="p-6 bg-muted/30 rounded-lg text-center border-dashed border-2">
                    <Sparkles className="h-12 w-12 mx-auto text-primary mb-3" />
                    <h3 className="text-xl font-semibold mb-2">Đăng Ký Để Nhận Gợi Ý Cá Nhân Hóa</h3>
                    <p className="text-muted-foreground mb-4">
                        Hệ thống AI của Tiky sẽ phân tích sở thích đọc sách của bạn để đưa ra những gợi ý chính xác nhất.
                    </p>
                    <Button asChild>
                        <Link href="/login">Đăng Nhập Ngay</Link>
                    </Button>
                </div>
            )}

            {/* 3. Trending (Giữ nguyên logic cũ hoặc tách ra) */}
            <div>
                <div className="flex items-center gap-2 mb-6">
                    <TrendingUp className="h-6 w-6 text-secondary" />
                    <h2 className="text-3xl font-bold">Đang Thịnh Hành</h2>
                </div>
                {/* ... Trending Card Content ... */}
                <Card>
                    <CardHeader>
                        <CardTitle>Top Sách Được Đánh Giá Cao Nhất</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-4">
                            {topBooks.map((book, index) => (
                                <Link key={book.isbn} href={`/book/${book.isbn}`}>
                                    <div className="flex items-center gap-4 p-3 rounded-lg hover:bg-muted/50 transition-colors cursor-pointer">
                                        <div className="flex items-center justify-center w-8 h-8 rounded-full bg-primary/10 text-primary font-bold">
                                            {index + 1}
                                        </div>
                                        <div className="w-12 h-16 rounded bg-muted overflow-hidden">
                                            <img
                                                src={book.image_url || "/placeholder.svg"}
                                                alt={book.title}
                                                className="w-full h-full object-cover"
                                                onError={(e) => {
                                                    (e.target as HTMLImageElement).src = "/placeholder.svg";
                                                }}
                                            />
                                        </div>
                                        <div className="flex-1">
                                            <h4 className="font-medium line-clamp-1">{book.title}</h4>
                                            <p className="text-sm text-muted-foreground">{book.author}</p>
                                        </div>
                                        <div className="flex items-center gap-1">
                                            <Star className="h-4 w-4 fill-accent text-accent" />
                                            <span className="text-sm font-medium">{book.avg_rating?.toFixed(1) || "N/A"}</span>
                                            <span className="text-xs text-muted-foreground">({book.rating_count || 0})</span>
                                        </div>
                                    </div>
                                </Link>
                            ))}
                            {topBooks.length === 0 && (
                                <p className="text-center text-muted-foreground py-4">Chưa có dữ liệu. Vui lòng đảm bảo backend đang chạy.</p>
                            )}
                        </div>
                    </CardContent>
                </Card>
            </div>
        </div>
    );
}
