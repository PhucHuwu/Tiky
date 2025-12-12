"use client";

import { useState, useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { BookGrid } from "@/components/book-grid";
import { FilterPanel } from "@/components/filter-panel";
import { SearchBar } from "@/components/search-bar";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { SlidersHorizontal, Loader2, Sparkles, BookOpen } from "lucide-react";

interface Book {
    isbn: string;
    title: string;
    author: string;
    year?: number;
    publisher?: string;
    image_url?: string;
    source?: "keyword" | "semantic";
    similarity?: number;
}

interface PaginatedResponse {
    items: Book[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
}

export default function BrowsePage() {
    const searchParams = useSearchParams();
    const [showFilters, setShowFilters] = useState(false);
    const [books, setBooks] = useState<Book[]>([]);
    const [loading, setLoading] = useState(true);
    const [searchQuery, setSearchQuery] = useState("");
    const [page, setPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [total, setTotal] = useState(0);

    // Sync URL query parameter with searchQuery state
    useEffect(() => {
        const urlQuery = searchParams.get("q");
        if (urlQuery) {
            setSearchQuery(urlQuery);
        }
    }, [searchParams]);

    useEffect(() => {
        const fetchBooks = async () => {
            try {
                setLoading(true);

                // Use search endpoint if there's a query, otherwise use regular books endpoint
                let response;
                if (searchQuery.trim()) {
                    // Use semantic search endpoint
                    response = await fetch(`http://localhost:8000/api/books/search?q=${encodeURIComponent(searchQuery)}&limit=40`);
                } else {
                    // Use regular paginated endpoint
                    const params = new URLSearchParams({
                        page: page.toString(),
                        page_size: "24",
                    });
                    response = await fetch(`http://localhost:8000/api/books?${params}`);
                }

                if (response.ok) {
                    const data = await response.json();

                    // Handle different response formats
                    if (Array.isArray(data)) {
                        // Search results (array)
                        setBooks(data);
                        setTotal(data.length);
                        setTotalPages(1);
                    } else {
                        // Paginated results (object)
                        setBooks(data.items || []);
                        setTotalPages(data.total_pages || 1);
                        setTotal(data.total || 0);
                    }
                }
            } catch (err) {
                console.error("Failed to fetch books:", err);
            } finally {
                setLoading(false);
            }
        };

        // Debounce search
        const timer = setTimeout(fetchBooks, 300);
        return () => clearTimeout(timer);
    }, [page, searchQuery]);

    // Separate books by source when searching
    const keywordBooks = searchQuery ? books.filter((b) => b.source === "keyword") : [];
    const aiBooks = searchQuery ? books.filter((b) => b.source === "semantic") : [];
    const regularBooks = !searchQuery ? books : [];

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="space-y-6">
                {/* Header */}
                <div className="space-y-4">
                    <h1 className="text-4xl font-bold">Khám Phá Sách</h1>
                    <p className="text-muted-foreground">Tìm kiếm và khám phá hàng nghìn đầu sách từ khắp nơi trên thế giới</p>
                </div>

                {/* Search and Filter */}
                <div className="flex flex-col lg:flex-row gap-4">
                    <div className="flex-1">
                        <SearchBar
                            value={searchQuery}
                            onChange={(val) => {
                                setSearchQuery(val);
                                setPage(1);
                            }}
                        />
                    </div>
                    <Button variant="outline" className="gap-2 lg:w-auto bg-transparent" onClick={() => setShowFilters(!showFilters)}>
                        <SlidersHorizontal className="h-4 w-4" />
                        Bộ Lọc
                    </Button>
                </div>

                {/* Results Count */}
                <div className="flex items-center justify-between">
                    <p className="text-sm text-muted-foreground">
                        {loading ? (
                            <span className="flex items-center gap-2">
                                <Loader2 className="h-4 w-4 animate-spin" />
                                Đang tải...
                            </span>
                        ) : (
                            `Hiển thị ${books.length} trong tổng số ${total.toLocaleString()} sách`
                        )}
                    </p>
                </div>

                {/* Content */}
                <div className="grid lg:grid-cols-[280px_1fr] gap-6">
                    {/* Filters Sidebar */}
                    {showFilters && (
                        <aside className="lg:sticky lg:top-20 lg:self-start">
                            <FilterPanel />
                        </aside>
                    )}

                    {/* Books Grid */}
                    <div className={showFilters ? "" : "lg:col-span-2"}>
                        {loading ? (
                            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6">
                                {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
                                    <div key={i} className="space-y-2">
                                        <div className="aspect-[2/3] bg-muted animate-pulse rounded-lg" />
                                        <div className="h-4 bg-muted animate-pulse rounded" />
                                        <div className="h-3 bg-muted animate-pulse rounded w-2/3" />
                                    </div>
                                ))}
                            </div>
                        ) : books.length > 0 ? (
                            <div className="space-y-8">
                                {/* AI Recommendations Section (when searching) */}
                                {searchQuery && aiBooks.length > 0 && (
                                    <div>
                                        <div className="flex items-center gap-3 mb-4 pb-3 border-b">
                                            <Sparkles className="h-5 w-5 text-purple-600" />
                                            <h2 className="text-xl font-bold">Gợi Ý Bởi AI</h2>
                                            <Badge variant="secondary" className="bg-gradient-to-r from-purple-100 to-pink-100 text-purple-900 border-0">
                                                Content-Based
                                            </Badge>
                                        </div>
                                        <BookGrid books={aiBooks} />
                                    </div>
                                )}

                                {/* Keyword Search Results (when searching) */}
                                {searchQuery && keywordBooks.length > 0 && (
                                    <div>
                                        <div className="flex items-center gap-3 mb-4 pb-3 border-b">
                                            <BookOpen className="h-5 w-5 text-muted-foreground" />
                                            <h2 className="text-xl font-bold">Kết Quả Tìm Kiếm</h2>
                                        </div>
                                        <BookGrid books={keywordBooks} />
                                    </div>
                                )}

                                {/* Regular Browse (no search query) */}
                                {!searchQuery && (
                                    <>
                                        <BookGrid books={regularBooks} />
                                        {/* Pagination */}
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
                                    </>
                                )}
                            </div>
                        ) : (
                            <div className="text-center py-12 text-muted-foreground">
                                <p>Không tìm thấy sách nào.</p>
                                <p className="text-sm">Hãy thử tìm kiếm với từ khóa khác.</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
