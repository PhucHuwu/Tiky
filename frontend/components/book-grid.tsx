import { BookCard } from "./book-card";

interface Book {
    isbn: string;
    title: string;
    author: string;
    rating?: number;
    avg_rating?: number;
    publisher?: string;
    year?: string | number;
    imageUrl?: string;
    image_url?: string;
}

interface BookGridProps {
    books: Book[];
    loading?: boolean;
}

export function BookGrid({ books, loading = false }: BookGridProps) {
    if (loading) {
        return (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                {Array.from({ length: 8 }).map((_, i) => (
                    <div key={i} className="space-y-3 animate-pulse">
                        <div className="aspect-[2/3] bg-muted rounded-lg" />
                        <div className="space-y-2">
                            <div className="h-4 bg-muted rounded w-3/4" />
                            <div className="h-3 bg-muted rounded w-1/2" />
                            <div className="h-3 bg-muted rounded w-1/4" />
                        </div>
                    </div>
                ))}
            </div>
        );
    }

    if (books.length === 0) {
        return (
            <div className="text-center py-12">
                <p className="text-muted-foreground">Không tìm thấy sách nào.</p>
            </div>
        );
    }

    return (
        <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 lg:grid-cols-6 xl:grid-cols-8 gap-3">
            {books.map((book) => (
                <BookCard
                    key={book.isbn}
                    isbn={book.isbn}
                    title={book.title}
                    author={book.author}
                    rating={book.rating || book.avg_rating}
                    imageUrl={book.imageUrl || book.image_url}
                    year={book.year?.toString()}
                    publisher={book.publisher}
                />
            ))}
        </div>
    );
}
