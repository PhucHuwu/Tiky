"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Star, Heart, Plus, BookOpen } from "lucide-react";
import Link from "next/link";

interface BookCardProps {
    isbn: string;
    title: string;
    author: string;
    rating?: number;
    publisher?: string;
    year?: string;
    imageUrl?: string;
    compact?: boolean;
}

export function BookCard({ isbn, title, author, rating, publisher, year, imageUrl, compact = false }: BookCardProps) {
    if (compact) {
        return (
            <Link href={`/book/${isbn}`}>
                <Card className="group overflow-hidden hover:shadow-lg transition-all hover:border-primary/50">
                    <CardContent className="p-4">
                        <div className="flex gap-4">
                            <div className="relative w-20 h-28 flex-shrink-0 rounded-md overflow-hidden bg-muted">
                                <img
                                    src={imageUrl || `/placeholder.svg?height=112&width=80&query=book+cover`}
                                    alt={title}
                                    className="w-full h-full object-cover"
                                    onError={(e) => {
                                        (e.target as HTMLImageElement).src = "/placeholder.svg";
                                    }}
                                />
                            </div>
                            <div className="flex-1 min-w-0 space-y-1">
                                <h3 className="font-semibold line-clamp-2 text-sm text-balance group-hover:text-primary transition-colors">{title}</h3>
                                <p className="text-xs text-muted-foreground line-clamp-1">{author}</p>
                                {rating && (
                                    <div className="flex items-center gap-1">
                                        <Star className="h-3 w-3 fill-accent text-accent" />
                                        <span className="text-xs font-medium">{rating.toFixed(1)}</span>
                                    </div>
                                )}
                            </div>
                        </div>
                    </CardContent>
                </Card>
            </Link>
        );
    }

    return (
        <Card className="group overflow-hidden hover:shadow-lg transition-all hover:border-primary/50">
            <CardContent className="p-0">
                <Link href={`/book/${isbn}`}>
                    <div className="relative aspect-[2/3] overflow-hidden bg-muted">
                        <img
                            src={imageUrl || `/placeholder.svg?height=200&width=140&query=book+cover`}
                            alt={title}
                            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                            onError={(e) => {
                                (e.target as HTMLImageElement).src = "/placeholder.svg";
                            }}
                        />
                        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                        <button
                            onClick={(e) => {
                                e.preventDefault();
                                console.log("Add to wishlist:", isbn);
                            }}
                            className="absolute top-2 right-2 p-1.5 rounded-full bg-background/80 backdrop-blur-sm opacity-0 group-hover:opacity-100 transition-opacity hover:bg-background"
                        >
                            <Heart className="h-3 w-3 hover:fill-red-500 hover:text-red-500 transition-colors" />
                        </button>
                    </div>
                </Link>
                <div className="p-2 space-y-1">
                    <Link href={`/book/${isbn}`}>
                        <h3 className="font-medium text-sm line-clamp-2 group-hover:text-primary transition-colors">{title}</h3>
                    </Link>
                    <p className="text-xs text-muted-foreground line-clamp-1">{author}</p>
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-1">
                            {rating && (
                                <>
                                    <Star className="h-3 w-3 fill-accent text-accent" />
                                    <span className="text-xs font-medium">{rating.toFixed(1)}</span>
                                </>
                            )}
                        </div>
                        {year && <span className="text-xs text-muted-foreground">{year}</span>}
                    </div>
                </div>
            </CardContent>
        </Card>
    );
}
