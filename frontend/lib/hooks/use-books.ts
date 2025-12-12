"use client"

import { useState, useEffect } from "react"
import { bookApi } from "@/lib/api"

interface Book {
  isbn: string
  title: string
  author: string
  rating?: number
  publisher?: string
  year?: string
  imageUrl?: string
}

export function useBooks(params?: { page?: number; limit?: number; search?: string }) {
  const [books, setBooks] = useState<Book[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchBooks = async () => {
      try {
        setLoading(true)
        setError(null)
        const data = await bookApi.getBooks(params)
        setBooks(data.books || data)
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to fetch books")
        console.error("Error fetching books:", err)
      } finally {
        setLoading(false)
      }
    }

    fetchBooks()
  }, [params]) // Updated to use the entire params object

  return { books, loading, error }
}

export function useBook(isbn: string) {
  const [book, setBook] = useState<Book | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchBook = async () => {
      try {
        setLoading(true)
        setError(null)
        const data = await bookApi.getBookById(isbn)
        setBook(data)
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to fetch book")
        console.error("Error fetching book:", err)
      } finally {
        setLoading(false)
      }
    }

    if (isbn) {
      fetchBook()
    }
  }, [isbn])

  return { book, loading, error }
}
