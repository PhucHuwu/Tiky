import { BookDetail } from "@/components/book-detail";
import { RecommendationRow } from "@/components/recommendation-row";
import { notFound } from "next/navigation";

interface BookData {
    isbn: string;
    title: string;
    author: string;
    year?: number;
    publisher?: string;
    average_rating?: number;
    rating_count?: number;
    image_url_s?: string;
    image_url_m?: string;
    image_url_l?: string;
}

async function getBook(isbn: string): Promise<BookData | null> {
    try {
        const response = await fetch(`http://localhost:8000/api/books/${isbn}`, {
            cache: "no-store",
        });
        if (!response.ok) return null;
        return response.json();
    } catch {
        return null;
    }
}

export default async function BookDetailPage({ params }: { params: Promise<{ isbn: string }> }) {
    const { isbn } = await params;
    const bookData = await getBook(isbn);

    if (!bookData) {
        notFound();
    }

    // Transform API response to match BookDetail component props
    const book = {
        isbn: bookData.isbn,
        title: bookData.title,
        author: bookData.author,
        rating: bookData.average_rating,
        ratingCount: bookData.rating_count,
        year: bookData.year?.toString(),
        publisher: bookData.publisher,
        imageUrl: bookData.image_url_l || bookData.image_url_m,
    };

    return (
        <div className="space-y-12 pb-12">
            <BookDetail book={book} />

            <div className="container mx-auto px-4 space-y-12">
                {/* 1. Content-Based Filtering */}
                <RecommendationRow
                    title="Sách Có Nội Dung Tương Tự"
                    model="content_based"
                    endpoint={`/api/recommendations/similar/${book.isbn}`}
                    icon="book"
                    description="Các cuốn sách có nội dung, thể loại hoặc tác giả tương tự"
                />

                {/* 2. Item-Based Collaborative Filtering */}
                <RecommendationRow
                    title="Thường Được Xem Cùng"
                    model="item_based_cf"
                    endpoint={`/api/recommendations/similar/${book.isbn}`}
                    icon="bag"
                    description="Những cuốn sách mà người đọc khác cũng quan tâm khi xem cuốn này"
                />
            </div>
        </div>
    );
}
