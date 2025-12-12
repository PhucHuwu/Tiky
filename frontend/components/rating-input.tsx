"use client";

import { Star } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useState, useEffect } from "react";
import { useUser } from "@/lib/user-context";

interface RatingInputProps {
    bookIsbn: string;
    maxRating?: number;
}

export function RatingInput({ bookIsbn, maxRating = 10 }: RatingInputProps) {
    const [rating, setRating] = useState<number>(0);
    const [hover, setHover] = useState<number>(0);
    const [existingRating, setExistingRating] = useState<number | null>(null);
    const [loading, setLoading] = useState(true);
    const { user, isLoggedIn } = useUser();

    // Fetch existing rating for this book if user is logged in
    useEffect(() => {
        const fetchExistingRating = async () => {
            if (!isLoggedIn || !user) {
                setLoading(false);
                return;
            }

            try {
                const response = await fetch(`http://localhost:8000/api/recommendations/${user.user_id}/rating/${bookIsbn}`);
                if (response.ok) {
                    const data = await response.json();
                    if (data.rating) {
                        setExistingRating(data.rating);
                        setRating(data.rating);
                    }
                }
            } catch (err) {
                console.error("Failed to fetch rating:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchExistingRating();
    }, [isLoggedIn, user, bookIsbn]);

    const handleSubmit = async () => {
        if (!isLoggedIn || !user) {
            alert("Vui lòng đăng nhập để đánh giá sách");
            return;
        }

        try {
            const response = await fetch(`http://localhost:8000/api/recommendations/rate`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    user_id: user.user_id,
                    isbn: bookIsbn,
                    rating: rating,
                }),
            });

            if (response.ok) {
                setExistingRating(rating);
                alert("Cảm ơn bạn đã đánh giá!");
            }
        } catch (err) {
            console.error("Failed to submit rating:", err);
            alert("Không thể gửi đánh giá. Vui lòng thử lại.");
        }
    };

    if (loading) {
        return <div className="text-sm text-muted-foreground">Đang tải...</div>;
    }

    // Show existing rating in read-only mode
    if (existingRating) {
        return (
            <div className="space-y-3">
                <div className="flex items-center gap-2">
                    {Array.from({ length: maxRating }).map((_, index) => {
                        const starValue = index + 1;
                        return <Star key={index} className={`h-8 w-8 ${starValue <= existingRating ? "fill-accent text-accent" : "text-muted-foreground"}`} />;
                    })}
                    <span className="ml-2 text-lg font-semibold">{existingRating}/10</span>
                </div>
                <p className="text-sm text-muted-foreground">Bạn đã đánh giá cuốn sách này</p>
            </div>
        );
    }

    // Show rating input for new rating
    return (
        <div className="space-y-4">
            <div className="flex items-center gap-2">
                {Array.from({ length: maxRating }).map((_, index) => {
                    const starValue = index + 1;
                    return (
                        <button
                            key={index}
                            type="button"
                            onClick={() => setRating(starValue)}
                            onMouseEnter={() => setHover(starValue)}
                            onMouseLeave={() => setHover(0)}
                            className="transition-transform hover:scale-110"
                        >
                            <Star className={`h-8 w-8 ${starValue <= (hover || rating) ? "fill-accent text-accent" : "text-muted-foreground"}`} />
                        </button>
                    );
                })}
                {rating > 0 && <span className="ml-2 text-lg font-semibold">{rating}/10</span>}
            </div>
            <Button onClick={handleSubmit} disabled={rating === 0 || !isLoggedIn}>
                Gửi Đánh Giá
            </Button>
        </div>
    );
}
