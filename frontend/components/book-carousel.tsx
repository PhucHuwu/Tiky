"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ChevronLeft, ChevronRight, Star, Heart } from "lucide-react";
import { useState, useEffect } from "react";
import Link from "next/link";

interface Book {
    isbn: string;
    title: string;
    author: string;
    avg_rating?: number;
    rating_count?: number;
    image_url?: string;
}

export function BookCarousel() {
    const [books, setBooks] = useState<Book[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [startIndex, setStartIndex] = useState(0);
    const booksPerView = 5;

    useEffect(() => {
        const fetchBooks = async () => {
            try {
                setLoading(true);
                const response = await fetch("http://localhost:8000/api/books/top?limit=10&min_ratings=50");
                if (!response.ok) throw new Error("Failed to fetch books");
                const data = await response.json();
                setBooks(data);
            } catch (err) {
                setError(err instanceof Error ? err.message : "Failed to load books");
            } finally {
                setLoading(false);
            }
        };
        fetchBooks();
    }, []);

    const handlePrev = () => {
        setStartIndex(Math.max(0, startIndex - 1));
    };

    const handleNext = () => {
        setStartIndex(Math.min(books.length - booksPerView, startIndex + 1));
    };

    const visibleBooks = books.slice(startIndex, startIndex + booksPerView);

    if (loading) {
        return (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                {[1, 2, 3, 4].map((i) => (
                    <Card key={i} className="overflow-hidden">
                        <CardContent className="p-0">
                            <div className="aspect-[2/3] bg-muted animate-pulse" />
                            <div className="p-4 space-y-2">
                                <div className="h-4 bg-muted animate-pulse rounded" />
                                <div className="h-3 bg-muted animate-pulse rounded w-2/3" />
                            </div>
                        </CardContent>
                    </Card>
                ))}
            </div>
        );
    }

    if (error) {
        return (
            <div className="text-center py-8 text-muted-foreground">
                <p>Không thể tải sách. Vui lòng thử lại sau.</p>
                <p className="text-sm">{error}</p>
            </div>
        );
    }

    return (
        <div className="relative">
            {/* Navigation Buttons */}
            <div className="flex justify-end gap-2 mb-4">
                <Button variant="outline" size="icon" onClick={handlePrev} disabled={startIndex === 0}>
                    <ChevronLeft className="h-4 w-4" />
                </Button>
                <Button variant="outline" size="icon" onClick={handleNext} disabled={startIndex >= books.length - booksPerView}>
                    <ChevronRight className="h-4 w-4" />
                </Button>
            </div>

            {/* Books Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
                {visibleBooks.map((book) => (
                    <Link key={book.isbn} href={`/book/${book.isbn}`}>
                        <Card className="group overflow-hidden hover:shadow-lg transition-shadow cursor-pointer">
                            <CardContent className="p-0">
                                <div className="relative aspect-[2/3] overflow-hidden bg-muted">
                                    <img
                                        src={book.image_url || "/placeholder.svg"}
                                        alt={book.title}
                                        className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                                        onError={(e) => {
                                            (e.target as HTMLImageElement).src = "/placeholder.svg";
                                        }}
                                    />
                                    <button className="absolute top-1 right-1 p-1 rounded-full bg-background/80 backdrop-blur-sm opacity-0 group-hover:opacity-100 transition-opacity">
                                        <Heart className="h-3 w-3" />
                                    </button>
                                </div>
                                <div className="p-2 space-y-1">
                                    <h3 className="font-medium text-sm line-clamp-2">{book.title}</h3>
                                    <p className="text-xs text-muted-foreground line-clamp-1">{book.author}</p>
                                    <div className="flex items-center gap-1">
                                        <Star className="h-3 w-3 fill-accent text-accent" />
                                        <span className="text-xs font-medium">{book.avg_rating?.toFixed(1) || "N/A"}</span>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>
                    </Link>
                ))}
            </div>
        </div>
    );
}
