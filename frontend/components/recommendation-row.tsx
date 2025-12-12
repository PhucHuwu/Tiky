"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Star, Sparkles, Brain, Users, BookOpen, ShoppingBag } from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";
import { Skeleton } from "@/components/ui/skeleton";

interface Book {
    isbn: string;
    title: string;
    author: string;
    avg_rating?: number;
    rating_count?: number;
    image_url?: string;
    predicted_rating?: number;
    similarity_score?: number;
}

interface RecommendationRowProps {
    title: string;
    model: "hybrid" | "user_based_cf" | "item_based_cf" | "content_based";
    endpoint: string; // e.g., "/api/recommendations/1" or "/api/recommendations/similar/123"
    icon?: "sparkles" | "users" | "book" | "bag";
    description?: string;
}

export function RecommendationRow({ title, model, endpoint, icon = "sparkles", description }: RecommendationRowProps) {
    const [books, setBooks] = useState<Book[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);

    useEffect(() => {
        const fetchData = async () => {
            try {
                setLoading(true);
                // Extract base endpoint and query params
                const separator = endpoint.includes("?") ? "&" : "?";
                const url = `http://localhost:8000${endpoint}${separator}model=${model}&n=6`;

                const response = await fetch(url);
                if (response.ok) {
                    const data = await response.json();
                    // Handle different response structures
                    if (data.recommendations) {
                        setBooks(data.recommendations);
                    } else if (data.similar_books) {
                        setBooks(data.similar_books);
                    } else {
                        setBooks([]);
                    }
                } else {
                    setError(true);
                }
            } catch (err) {
                console.error(`Failed to fetch recommendations for ${model}:`, err);
                setError(true);
            } finally {
                setLoading(false);
            }
        };

        fetchData();
    }, [endpoint, model]);

    if (loading) {
        return (
            <div className="space-y-4 py-4">
                <div className="flex items-center gap-2">
                    <Skeleton className="h-8 w-8 rounded-full" />
                    <Skeleton className="h-8 w-64 rounded" />
                </div>
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
                    {[1, 2, 3, 4, 5, 6].map((i) => (
                        <div key={i} className="space-y-2">
                            <Skeleton className="h-48 w-full rounded" />
                            <Skeleton className="h-4 w-full rounded" />
                            <Skeleton className="h-3 w-2/3 rounded" />
                        </div>
                    ))}
                </div>
            </div>
        );
    }

    if (error || books.length === 0) return null;

    const Icon = {
        sparkles: Sparkles,
        users: Users,
        book: BookOpen,
        bag: ShoppingBag,
    }[icon];

    const getModelBadge = (model: string) => {
        switch (model) {
            case "hybrid":
                return (
                    <Badge variant="default" className="bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 border-0">
                        Hybrid AI
                    </Badge>
                );
            case "user_based_cf":
                return (
                    <Badge variant="secondary" className="bg-blue-100 text-blue-800 hover:bg-blue-200">
                        User CF
                    </Badge>
                );
            case "item_based_cf":
                return (
                    <Badge variant="secondary" className="bg-orange-100 text-orange-800 hover:bg-orange-200">
                        Item CF
                    </Badge>
                );
            case "content_based":
                return (
                    <Badge variant="secondary" className="bg-green-100 text-green-800 hover:bg-green-200">
                        Content Based
                    </Badge>
                );
            default:
                return <Badge variant="outline">{model}</Badge>;
        }
    };

    return (
        <div className="space-y-4 py-6">
            <div className="flex items-end justify-between">
                <div className="space-y-1">
                    <div className="flex items-center gap-2">
                        <Icon className="h-6 w-6 text-primary" />
                        <h2 className="text-2xl font-bold">{title}</h2>
                        {getModelBadge(model)}
                    </div>
                    {description && <p className="text-muted-foreground text-sm pl-8">{description}</p>}
                </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
                {books.map((book) => (
                    <Link key={book.isbn} href={`/book/${book.isbn}`}>
                        <Card className="h-full overflow-hidden hover:shadow-lg transition-all duration-300 group border-muted">
                            <CardContent className="p-0 h-full flex flex-col">
                                <div className="relative aspect-[2/3] overflow-hidden bg-muted">
                                    <img
                                        src={book.image_url || "/placeholder.svg"}
                                        alt={book.title}
                                        className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                                        onError={(e) => {
                                            (e.target as HTMLImageElement).src = "/placeholder.svg";
                                        }}
                                    />
                                    {book.similarity_score && (
                                        <div className="absolute top-2 right-2 bg-black/70 text-white text-[10px] px-1.5 py-0.5 rounded-full backdrop-blur-sm">
                                            {Math.round(book.similarity_score * 100)}% Match
                                        </div>
                                    )}
                                </div>
                                <div className="p-3 flex-1 flex flex-col gap-1">
                                    <h3
                                        className="font-medium text-sm line-clamp-2 leading-tight group-hover:text-primary transition-colors"
                                        title={book.title}
                                    >
                                        {book.title}
                                    </h3>
                                    <p className="text-xs text-muted-foreground line-clamp-1">{book.author}</p>
                                    {book.predicted_rating && (
                                        <div className="flex items-center gap-1 mt-1">
                                            <Sparkles className="h-3 w-3 fill-purple-500 text-purple-500" />
                                            <span className="text-xs font-medium text-purple-600">{book.predicted_rating.toFixed(1)}</span>
                                        </div>
                                    )}
                                </div>
                            </CardContent>
                        </Card>
                    </Link>
                ))}
            </div>
        </div>
    );
}
