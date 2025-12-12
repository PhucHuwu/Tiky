"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { Slider } from "@/components/ui/slider"
import { Checkbox } from "@/components/ui/checkbox"
import { Button } from "@/components/ui/button"
import { useState } from "react"

export function FilterPanel() {
  const [ratingRange, setRatingRange] = useState([0, 10])
  const [yearRange, setYearRange] = useState([1900, 2024])

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Bộ Lọc</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Rating Filter */}
        <div className="space-y-3">
          <Label className="text-sm font-medium">Đánh Giá</Label>
          <div className="space-y-2">
            <Slider min={0} max={10} step={0.5} value={ratingRange} onValueChange={setRatingRange} className="w-full" />
            <div className="flex justify-between text-xs text-muted-foreground">
              <span>{ratingRange[0]}</span>
              <span>{ratingRange[1]}</span>
            </div>
          </div>
        </div>

        {/* Year Filter */}
        <div className="space-y-3">
          <Label className="text-sm font-medium">Năm Xuất Bản</Label>
          <div className="space-y-2">
            <Slider min={1900} max={2024} step={1} value={yearRange} onValueChange={setYearRange} className="w-full" />
            <div className="flex justify-between text-xs text-muted-foreground">
              <span>{yearRange[0]}</span>
              <span>{yearRange[1]}</span>
            </div>
          </div>
        </div>

        {/* Publisher Filter */}
        <div className="space-y-3">
          <Label className="text-sm font-medium">Nhà Xuất Bản</Label>
          <div className="space-y-2">
            {["Scholastic", "HarperCollins", "Penguin", "Random House", "Simon & Schuster"].map((publisher) => (
              <div key={publisher} className="flex items-center space-x-2">
                <Checkbox id={publisher} />
                <label
                  htmlFor={publisher}
                  className="text-sm font-normal leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                >
                  {publisher}
                </label>
              </div>
            ))}
          </div>
        </div>

        {/* Sort Options */}
        <div className="space-y-3">
          <Label className="text-sm font-medium">Sắp Xếp</Label>
          <div className="space-y-2">
            {[
              { id: "rating-desc", label: "Đánh giá cao nhất" },
              { id: "rating-asc", label: "Đánh giá thấp nhất" },
              { id: "year-desc", label: "Mới nhất" },
              { id: "year-asc", label: "Cũ nhất" },
              { id: "title-asc", label: "Tên A-Z" },
            ].map((option) => (
              <div key={option.id} className="flex items-center space-x-2">
                <Checkbox id={option.id} />
                <label
                  htmlFor={option.id}
                  className="text-sm font-normal leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                >
                  {option.label}
                </label>
              </div>
            ))}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex gap-2 pt-4">
          <Button variant="outline" className="flex-1 bg-transparent" size="sm">
            Đặt Lại
          </Button>
          <Button className="flex-1" size="sm">
            Áp Dụng
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
