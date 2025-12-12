"use client";

import { useState, useEffect } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { BookCard } from "@/components/book-card";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { BookOpen, Heart, Star, Loader2, LogIn } from "lucide-react";
import { useUser } from "@/lib/user-context";
import { LoginDialog } from "@/components/login-dialog";
import { Button } from "@/components/ui/button";
import Link from "next/link";

interface RatedBook {
    isbn: string;
    title: string;
    author: string;
    image_url?: string;
    rating: number;
    user_rating: number;
}

interface PaginatedRatings {
    items: RatedBook[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
}

export default function MyBooksPage() {
    const [activeTab, setActiveTab] = useState("rated");
    const [ratedBooks, setRatedBooks] = useState<RatedBook[]>([]);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [total, setTotal] = useState(0);
    const { user, isLoggedIn, loading: userLoading } = useUser();

    useEffect(() => {
        const fetchRatedBooks = async () => {
            if (!isLoggedIn || !user) {
                setLoading(false);
                return;
            }

            try {
                setLoading(true);
                const response = await fetch(`http://localhost:8000/api/recommendations/user/${user.user_id}/history?page=${page}&page_size=12`);
                if (response.ok) {
                    const data: PaginatedRatings = await response.json();
                    setRatedBooks(data.items);
                    setTotalPages(data.total_pages);
                    setTotal(data.total);
                }
            } catch (err) {
                console.error("Failed to fetch rated books:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchRatedBooks();
    }, [isLoggedIn, user, page]);

    // Not logged in state
    if (!userLoading && !isLoggedIn) {
        return (
            <div className="container mx-auto px-4 py-8">
                <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-6">
                    <div className="text-center space-y-2">
                        <BookOpen className="h-16 w-16 mx-auto text-muted-foreground" />
                        <h1 className="text-3xl font-bold">Sách Của Tôi</h1>
                        <p className="text-muted-foreground max-w-md">Đăng nhập để xem lịch sử đánh giá sách và nhận gợi ý cá nhân hóa từ hệ thống AI.</p>
                    </div>
                    <LoginDialog>
                        <Button size="lg" className="gap-2">
                            <LogIn className="h-5 w-5" />
                            Đăng Nhập Ngay
                        </Button>
                    </LoginDialog>
                </div>
            </div>
        );
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="space-y-8">
                {/* Header */}
                <div className="space-y-2">
                    <h1 className="text-4xl font-bold">Sách Của Tôi</h1>
                    <p className="text-muted-foreground">Xin chào User #{user?.user_id}! Đây là danh sách các sách bạn đã đánh giá.</p>
                </div>

                {/* Stats Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Đã Đánh Giá</CardTitle>
                            <Star className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{total}</div>
                            <p className="text-xs text-muted-foreground">Sách đã đánh giá</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Rating Trung Bình</CardTitle>
                            <Star className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">
                                {ratedBooks.length > 0 ? (ratedBooks.reduce((sum, b) => sum + b.user_rating, 0) / ratedBooks.length).toFixed(1) : "N/A"}
                            </div>
                            <p className="text-xs text-muted-foreground">Điểm đánh giá TB</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">User ID</CardTitle>
                            <BookOpen className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">#{user?.user_id}</div>
                            <p className="text-xs text-muted-foreground">Tài khoản của bạn</p>
                        </CardContent>
                    </Card>
                    <Card className="bg-primary/5 border-primary/20">
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Gợi Ý Cho Bạn</CardTitle>
                            <Heart className="h-4 w-4 text-primary" />
                        </CardHeader>
                        <CardContent>
                            <Link href="/" className="text-primary hover:underline text-sm">
                                Xem gợi ý AI →
                            </Link>
                            <p className="text-xs text-muted-foreground mt-1">Dựa trên sở thích của bạn</p>
                        </CardContent>
                    </Card>
                </div>

                {/* Tabs */}
                <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
                    <TabsContent value="rated" className="mt-6 space-y-6">
                        <Card>
                            <CardHeader>
                                <CardTitle>Sách Đã Đánh Giá</CardTitle>
                                <CardDescription>Các cuốn sách bạn đã đánh giá trong hệ thống</CardDescription>
                            </CardHeader>
                            <CardContent>
                                {loading ? (
                                    <div className="flex justify-center py-12">
                                        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                                    </div>
                                ) : ratedBooks.length > 0 ? (
                                    <>
                                        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4">
                                            {ratedBooks.map((book) => (
                                                <div key={book.isbn} className="space-y-2">
                                                    <BookCard isbn={book.isbn} title={book.title} author={book.author} imageUrl={book.image_url} />
                                                    <div className="flex items-center justify-between px-2">
                                                        <span className="text-sm text-muted-foreground">Đánh giá của bạn:</span>
                                                        <div className="flex items-center gap-1">
                                                            <Star className="h-4 w-4 fill-accent text-accent" />
                                                            <span className="font-semibold">{book.user_rating}/10</span>
                                                        </div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                        {/* Pagination */}
                                        {totalPages > 1 && (
                                            <div className="flex justify-center items-center gap-4 mt-8">
                                                <Button variant="outline" disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
                                                    Trang trước
                                                </Button>
                                                <span className="text-sm text-muted-foreground">
                                                    Trang {page} / {totalPages}
                                                </span>
                                                <Button variant="outline" disabled={page === totalPages} onClick={() => setPage((p) => p + 1)}>
                                                    Trang sau
                                                </Button>
                                            </div>
                                        )}
                                    </>
                                ) : (
                                    <div className="text-center py-12">
                                        <Star className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
                                        <p className="text-muted-foreground">Bạn chưa đánh giá sách nào.</p>
                                        <p className="text-sm text-muted-foreground mt-2">
                                            Hãy{" "}
                                            <Link href="/browse" className="text-primary hover:underline">
                                                khám phá sách
                                            </Link>{" "}
                                            và đánh giá để nhận gợi ý tốt hơn!
                                        </p>
                                    </div>
                                )}
                            </CardContent>
                        </Card>
                    </TabsContent>
                </Tabs>
            </div>
        </div>
    );
}
