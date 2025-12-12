import { HeroSection } from "@/components/hero-section"
import { BookCarousel } from "@/components/book-carousel"
import { RecommendationSection } from "@/components/recommendation-section"

export default function HomePage() {
  return (
    <div className="flex flex-col">
      <HeroSection />

      <section className="container mx-auto px-4 py-16">
        <div className="space-y-16">
          {/* Featured Books */}
          <div>
            <h2 className="text-3xl font-bold mb-6 text-balance">Sách Nổi Bật</h2>
            <BookCarousel />
          </div>

          {/* Recommendations */}
          <RecommendationSection />
        </div>
      </section>
    </div>
  )
}
