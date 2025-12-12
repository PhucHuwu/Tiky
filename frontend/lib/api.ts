import axios from "axios"

// Base URL for backend API
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api"

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
})

// Book related endpoints
export const bookApi = {
  // Get all books with optional filters
  getBooks: async (params?: { page?: number; limit?: number; search?: string }) => {
    const response = await api.get("/books", { params })
    return response.data
  },

  // Get book by ISBN
  getBookById: async (isbn: string) => {
    const response = await api.get(`/books/${isbn}`)
    return response.data
  },

  // Get similar books
  getSimilarBooks: async (isbn: string) => {
    const response = await api.get(`/books/${isbn}/similar`)
    return response.data
  },
}

// Recommendation related endpoints
export const recommendationApi = {
  // Get personalized recommendations for a user
  getRecommendations: async (userId: string, limit = 10) => {
    const response = await api.get(`/recommendations/${userId}`, {
      params: { limit },
    })
    return response.data
  },

  // Get recommendations based on a specific book
  getBookRecommendations: async (isbn: string, limit = 10) => {
    const response = await api.get(`/recommendations/book/${isbn}`, {
      params: { limit },
    })
    return response.data
  },
}

// Rating related endpoints
export const ratingApi = {
  // Submit a rating
  submitRating: async (userId: string, isbn: string, rating: number) => {
    const response = await api.post("/ratings", {
      userId,
      isbn,
      rating,
    })
    return response.data
  },

  // Get user's ratings
  getUserRatings: async (userId: string) => {
    const response = await api.get(`/ratings/user/${userId}`)
    return response.data
  },
}

// Analytics related endpoints
export const analyticsApi = {
  // Get rating distribution data
  getRatingDistribution: async () => {
    const response = await api.get("/analytics/rating-distribution")
    return response.data
  },

  // Get top rated books
  getTopBooks: async (limit = 10) => {
    const response = await api.get("/analytics/top-books", {
      params: { limit },
    })
    return response.data
  },

  // Get publisher statistics
  getPublisherStats: async (limit = 10) => {
    const response = await api.get("/analytics/publisher-stats", {
      params: { limit },
    })
    return response.data
  },

  // Get yearly trends
  getYearlyTrends: async () => {
    const response = await api.get("/analytics/yearly-trends")
    return response.data
  },
}

// Model/Admin related endpoints
export const modelApi = {
  // Get all models status
  getModels: async () => {
    const response = await api.get("/models")
    return response.data
  },

  // Get specific model details
  getModelById: async (modelId: string) => {
    const response = await api.get(`/models/${modelId}`)
    return response.data
  },

  // Trigger model retraining
  retrainModel: async (modelId: string) => {
    const response = await api.post(`/models/${modelId}/retrain`)
    return response.data
  },

  // Get model evaluation metrics
  getModelEvaluation: async (modelId: string) => {
    const response = await api.get(`/models/${modelId}/evaluation`)
    return response.data
  },
}

export default api
