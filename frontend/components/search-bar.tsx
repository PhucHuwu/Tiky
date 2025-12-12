"use client";

import { Search, Sparkles, BookOpen } from "lucide-react";
import { Input } from "@/components/ui/input";
import { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

interface SearchBarProps {
    value?: string;
    onChange?: (value: string) => void;
    placeholder?: string;
}

interface SearchResult {
    isbn: string;
    title: string;
    author: string;
    image_url?: string;
    source: "keyword" | "semantic";
    similarity?: number;
}

export function SearchBar({ value, onChange, placeholder = "Tìm kiếm sách, tác giả, ISBN..." }: SearchBarProps) {
    const [query, setQuery] = useState(value || "");
    const [recommendations, setRecommendations] = useState<SearchResult[]>([]);
    const [loading, setLoading] = useState(false);
    const [showDropdown, setShowDropdown] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const fetchRecommendations = async () => {
            if (query.trim().length < 2) {
                setRecommendations([]);
                setShowDropdown(false);
                return;
            }

            try {
                setLoading(true);
                const response = await fetch(`http://localhost:8000/api/books/search?q=${encodeURIComponent(query)}&limit=6`);
                if (response.ok) {
                    const data = await response.json();
                    setRecommendations(data);
                    setShowDropdown(data.length > 0);
                }
            } catch (err) {
                console.error("Search failed:", err);
            } finally {
                setLoading(false);
            }
        };

        const debounceTimer = setTimeout(fetchRecommendations, 300);
        return () => clearTimeout(debounceTimer);
    }, [query]);

    // Close dropdown when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
                setShowDropdown(false);
            }
        };

        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    const handleInputChange = (value: string) => {
        setQuery(value);
        onChange?.(value);
    };

    const aiResults = recommendations.filter((r) => r.source === "semantic");
    const keywordResults = recommendations.filter((r) => r.source === "keyword");

    return (
        <div className="relative w-full" ref={dropdownRef}>
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground z-10" />
            <Input
                type="search"
                placeholder={placeholder}
                className="pl-9 w-full"
                value={query}
                onChange={(e) => handleInputChange(e.target.value)}
                onFocus={() => query.length >= 2 && recommendations.length > 0 && setShowDropdown(true)}
            />

            {/* AI Recommendations Dropdown */}
            {showDropdown && (
                <Card className="absolute top-full mt-2 w-full z-50 shadow-lg max-h-[500px] overflow-y-auto">
                    <CardContent className="p-0">
                        {/* AI Semantic Results */}
                        {aiResults.length > 0 && (
                            <div className="border-b">
                                <div className="p-3 bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-950 dark:to-pink-950 flex items-center gap-2">
                                    <Sparkles className="h-4 w-4 text-purple-600" />
                                    <span className="text-sm font-semibold text-purple-900 dark:text-purple-100">Gợi Ý Bởi AI</span>
                                    <Badge variant="secondary" className="ml-auto">
                                        <span className="text-xs">Content-Based</span>
                                    </Badge>
                                </div>
                                <div className="divide-y">
                                    {aiResults.map((book) => (
                                        <Link key={book.isbn} href={`/book/${book.isbn}`} onClick={() => setShowDropdown(false)}>
                                            <div className="p-3 hover:bg-muted/50 transition-colors cursor-pointer">
                                                <div className="flex gap-3">
                                                    <div className="w-12 h-16 rounded bg-muted overflow-hidden flex-shrink-0">
                                                        <img
                                                            src={book.image_url || "/placeholder.svg"}
                                                            alt={book.title}
                                                            className="w-full h-full object-cover"
                                                            onError={(e) => {
                                                                (e.target as HTMLImageElement).src = "/placeholder.svg";
                                                            }}
                                                        />
                                                    </div>
                                                    <div className="flex-1 min-w-0">
                                                        <h4 className="font-medium text-sm line-clamp-1">{book.title}</h4>
                                                        <p className="text-xs text-muted-foreground line-clamp-1">{book.author}</p>
                                                        {book.similarity && (
                                                            <div className="mt-1">
                                                                <Badge variant="outline" className="text-[10px] h-5">
                                                                    {Math.round(book.similarity * 100)}% Match
                                                                </Badge>
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                            </div>
                                        </Link>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Keyword Results */}
                        {keywordResults.length > 0 && (
                            <div>
                                <div className="p-3 bg-muted/30 flex items-center gap-2">
                                    <BookOpen className="h-4 w-4 text-muted-foreground" />
                                    <span className="text-sm font-semibold">Kết Quả Tìm Kiếm</span>
                                </div>
                                <div className="divide-y">
                                    {keywordResults.map((book) => (
                                        <Link key={book.isbn} href={`/book/${book.isbn}`} onClick={() => setShowDropdown(false)}>
                                            <div className="p-3 hover:bg-muted/50 transition-colors cursor-pointer">
                                                <div className="flex gap-3">
                                                    <div className="w-12 h-16 rounded bg-muted overflow-hidden flex-shrink-0">
                                                        <img
                                                            src={book.image_url || "/placeholder.svg"}
                                                            alt={book.title}
                                                            className="w-full h-full object-cover"
                                                            onError={(e) => {
                                                                (e.target as HTMLImageElement).src = "/placeholder.svg";
                                                            }}
                                                        />
                                                    </div>
                                                    <div className="flex-1 min-w-0">
                                                        <h4 className="font-medium text-sm line-clamp-1">{book.title}</h4>
                                                        <p className="text-xs text-muted-foreground line-clamp-1">{book.author}</p>
                                                    </div>
                                                </div>
                                            </div>
                                        </Link>
                                    ))}
                                </div>
                            </div>
                        )}

                        {loading && <div className="p-6 text-center text-sm text-muted-foreground">Đang tìm kiếm...</div>}

                        {!loading && recommendations.length === 0 && query.length >= 2 && (
                            <div className="p-6 text-center text-sm text-muted-foreground">Không tìm thấy kết quả cho "{query}"</div>
                        )}
                    </CardContent>
                </Card>
            )}
        </div>
    );
}
