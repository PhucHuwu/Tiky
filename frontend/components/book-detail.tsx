"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Star, Heart, Share2, BookOpen, Calendar, Building2, Languages, FileText } from "lucide-react";
import { RatingInput } from "@/components/rating-input";
import { BookCard } from "@/components/book-card";
import Link from "next/link";

interface BookDetailProps {
    book: {
        isbn: string;
        title: string;
        author: string;
        rating?: number;
        ratingCount?: number;
        year?: string;
        publisher?: string;
        pages?: number;
        language?: string;
        description?: string;
        imageUrl?: string;
    };
}

export function BookDetail({ book }: BookDetailProps) {
    return (
        <div className="container mx-auto px-4 py-8">
            <div className="space-y-8">
                {/* Book Info */}
                <div className="grid lg:grid-cols-[400px_1fr] gap-8">
                    {/* Book Cover */}
                    <div className="space-y-4">
                        <Card className="overflow-hidden">
                            <CardContent className="p-0">
                                <div className="aspect-[2/3] relative">
                                    <img
                                        src={book.imageUrl || `/placeholder.svg?height=600&width=400&query=book+cover`}
                                        alt={book.title}
                                        className="w-full h-full object-cover"
                                    />
                                </div>
                            </CardContent>
                        </Card>
                        <div className="flex gap-2">
                            <Button className="flex-1 gap-2">
                                <BookOpen className="h-4 w-4" />
                                Đọc Ngay
                            </Button>
                            <Button variant="outline" size="icon">
                                <Heart className="h-4 w-4" />
                            </Button>
                            <Button variant="outline" size="icon">
                                <Share2 className="h-4 w-4" />
                            </Button>
                        </div>
                    </div>

                    {/* Book Details */}
                    <div className="space-y-6">
                        <div className="space-y-3">
                            <div className="flex items-start justify-between gap-4">
                                <h1 className="text-4xl font-bold text-balance">{book.title}</h1>
                            </div>
                            <p className="text-xl text-muted-foreground">{book.author}</p>
                            {book.rating && (
                                <div className="flex items-center gap-4">
                                    <div className="flex items-center gap-2">
                                        <div className="flex">
                                            {Array.from({ length: 5 }).map((_, i) => (
                                                <Star
                                                    key={i}
                                                    className={`h-5 w-5 ${i < Math.floor((book.rating || 0) / 2) ? "fill-accent text-accent" : "text-muted"}`}
                                                />
                                            ))}
                                        </div>
                                        <span className="font-semibold">{book.rating?.toFixed(1) || "N/A"}</span>
                                        <span className="text-sm text-muted-foreground">({book.ratingCount?.toLocaleString() || 0} đánh giá)</span>
                                    </div>
                                </div>
                            )}
                        </div>

                        <Separator />

                        {/* Book Info Grid */}
                        <div className="grid sm:grid-cols-2 gap-4">
                            <div className="flex items-center gap-3">
                                <Calendar className="h-5 w-5 text-muted-foreground" />
                                <div>
                                    <div className="text-sm text-muted-foreground">Năm Xuất Bản</div>
                                    <div className="font-medium">{book.year}</div>
                                </div>
                            </div>
                            <div className="flex items-center gap-3">
                                <Building2 className="h-5 w-5 text-muted-foreground" />
                                <div>
                                    <div className="text-sm text-muted-foreground">Nhà Xuất Bản</div>
                                    <div className="font-medium">{book.publisher}</div>
                                </div>
                            </div>
                            {book.pages && (
                                <div className="flex items-center gap-3">
                                    <FileText className="h-5 w-5 text-muted-foreground" />
                                    <div>
                                        <div className="text-sm text-muted-foreground">Số Trang</div>
                                        <div className="font-medium">{book.pages} trang</div>
                                    </div>
                                </div>
                            )}
                            {book.language && (
                                <div className="flex items-center gap-3">
                                    <Languages className="h-5 w-5 text-muted-foreground" />
                                    <div>
                                        <div className="text-sm text-muted-foreground">Ngôn Ngữ</div>
                                        <div className="font-medium">{book.language}</div>
                                    </div>
                                </div>
                            )}
                        </div>

                        <Separator />

                        {/* Description */}
                        {book.description && (
                            <div className="space-y-3">
                                <h2 className="text-2xl font-semibold">Giới Thiệu</h2>
                                <p className="text-muted-foreground leading-relaxed">{book.description}</p>
                            </div>
                        )}

                        {/* Rate this book */}
                        <Card>
                            <CardContent className="pt-6">
                                <div className="space-y-4">
                                    <h3 className="font-semibold">Đánh Giá Cuốn Sách Này</h3>
                                    <RatingInput bookIsbn={book.isbn} />
                                </div>
                            </CardContent>
                        </Card>
                    </div>
                </div>
            </div>
        </div>
    );
}
// End of component
