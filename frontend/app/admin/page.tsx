"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Brain, TrendingUp, Users, Zap, ArrowRight, Loader2, RefreshCw, BookOpen } from "lucide-react";

interface ModelInfo {
    name: string;
    display_name: string;
    description: string;
    status: string;
    is_loaded: boolean;
    metrics?: {
        rmse?: number;
        mae?: number;
        precision_at_k?: number;
        recall_at_k?: number;
        trained_at?: string;
    };
}

interface SystemStats {
    total_books: number;
    total_ratings: number;
    total_users: number;
}

export default function AdminPage() {
    const [models, setModels] = useState<ModelInfo[]>([]);
    const [stats, setStats] = useState<SystemStats | null>(null);
    const [loading, setLoading] = useState(true);
    const [trainingModel, setTrainingModel] = useState<string | null>(null);

    const fetchData = async () => {
        try {
            setLoading(true);

            // Fetch models
            const modelsRes = await fetch("http://localhost:8000/api/admin/models");
            if (modelsRes.ok) {
                const modelsData = await modelsRes.json();
                setModels(modelsData);
            }

            // Fetch stats
            const statsRes = await fetch("http://localhost:8000/api/analytics/summary");
            if (statsRes.ok) {
                const statsData = await statsRes.json();
                setStats({
                    total_books: statsData.books?.total || 0,
                    total_ratings: statsData.ratings?.total || 0,
                    total_users: statsData.users?.total || 0,
                });
            }
        } catch (err) {
            console.error("Failed to fetch admin data:", err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const handleRetrain = async (modelName: string) => {
        try {
            setTrainingModel(modelName);
            const response = await fetch(`http://localhost:8000/api/admin/models/${modelName}/retrain`, {
                method: "POST",
            });
            if (response.ok) {
                // Refresh after a delay
                setTimeout(() => {
                    fetchData();
                    setTrainingModel(null);
                }, 2000);
            }
        } catch (err) {
            console.error("Failed to retrain:", err);
            setTrainingModel(null);
        }
    };

    const trainedModels = models.filter((m) => m.status === "trained").length;

    if (loading) {
        return (
            <div className="container mx-auto px-4 py-8 flex justify-center items-center min-h-[60vh]">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
        );
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="space-y-8">
                {/* Header */}
                <div className="flex items-center justify-between">
                    <div className="space-y-2">
                        <h1 className="text-4xl font-bold">Quản Lý Hệ Thống</h1>
                        <p className="text-muted-foreground">Dashboard tổng quan các models và trạng thái hệ thống</p>
                    </div>
                    <Button onClick={fetchData} variant="outline" className="gap-2">
                        <RefreshCw className="h-4 w-4" />
                        Làm mới
                    </Button>
                </div>

                {/* System Stats */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Active Models</CardTitle>
                            <Brain className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">
                                {trainedModels}/{models.length}
                            </div>
                            <p className="text-xs text-muted-foreground">Models đã train</p>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Total Users</CardTitle>
                            <Users className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{stats?.total_users.toLocaleString() || 0}</div>
                            <p className="text-xs text-muted-foreground">Người dùng trong hệ thống</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Total Books</CardTitle>
                            <BookOpen className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{stats?.total_books.toLocaleString() || 0}</div>
                            <p className="text-xs text-muted-foreground">Sách trong database</p>
                        </CardContent>
                    </Card>
                </div>

                {/* Quick Actions */}
                <Card>
                    <CardHeader>
                        <CardTitle>Quick Actions</CardTitle>
                        <CardDescription>Các thao tác quản lý nhanh</CardDescription>
                    </CardHeader>
                    <CardContent>
                        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                            <Button variant="outline" className="h-auto flex flex-col items-start gap-2 p-6 bg-transparent" asChild>
                                <Link href="/admin/models">
                                    <Brain className="h-6 w-6 text-primary" />
                                    <div className="text-left">
                                        <div className="font-semibold">Quản Lý Models</div>
                                        <div className="text-sm text-muted-foreground">Xem và retrain các models</div>
                                    </div>
                                </Link>
                            </Button>
                            <Button variant="outline" className="h-auto flex flex-col items-start gap-2 p-6 bg-transparent" asChild>
                                <Link href="/analytics">
                                    <TrendingUp className="h-6 w-6 text-secondary" />
                                    <div className="text-left">
                                        <div className="font-semibold">Xem Thống Kê</div>
                                        <div className="text-sm text-muted-foreground">Analytics và reports</div>
                                    </div>
                                </Link>
                            </Button>
                            <Button variant="outline" className="h-auto flex flex-col items-start gap-2 p-6 bg-transparent" asChild>
                                <Link href="/browse">
                                    <Users className="h-6 w-6 text-accent" />
                                    <div className="text-left">
                                        <div className="font-semibold">Quản Lý Dữ Liệu</div>
                                        <div className="text-sm text-muted-foreground">Books và ratings</div>
                                    </div>
                                </Link>
                            </Button>
                        </div>
                    </CardContent>
                </Card>

                {/* Models Overview */}
                <div className="space-y-4">
                    <div className="flex items-center justify-between">
                        <h2 className="text-2xl font-semibold">Recommendation Models</h2>
                        <Button asChild>
                            <Link href="/admin/models" className="gap-2">
                                Xem Tất Cả
                                <ArrowRight className="h-4 w-4" />
                            </Link>
                        </Button>
                    </div>

                    <div className="grid lg:grid-cols-2 gap-4">
                        {models.map((model) => (
                            <Card key={model.name}>
                                <CardHeader>
                                    <div className="flex items-start justify-between">
                                        <div className="space-y-1">
                                            <CardTitle className="text-lg">{model.display_name}</CardTitle>
                                            <CardDescription>{model.description}</CardDescription>
                                        </div>
                                        <Badge variant={model.status === "trained" ? "default" : model.status === "training" ? "secondary" : "outline"}>
                                            {model.status === "trained" ? "Trained" : model.status === "training" ? "Training" : "Not Trained"}
                                        </Badge>
                                    </div>
                                </CardHeader>
                                <CardContent>
                                    <div className="space-y-4">
                                        {model.metrics && model.status === "trained" ? (
                                            <div className="grid grid-cols-4 gap-2 text-center">
                                                <div>
                                                    <div className="text-xs text-muted-foreground">RMSE</div>
                                                    <div className="text-sm font-semibold">{model.metrics.rmse?.toFixed(3) || "N/A"}</div>
                                                </div>
                                                <div>
                                                    <div className="text-xs text-muted-foreground">MAE</div>
                                                    <div className="text-sm font-semibold">{model.metrics.mae?.toFixed(3) || "N/A"}</div>
                                                </div>
                                                <div>
                                                    <div className="text-xs text-muted-foreground">Precision@K</div>
                                                    <div className="text-sm font-semibold">{model.metrics.precision_at_k?.toFixed(3) || "N/A"}</div>
                                                </div>
                                                <div>
                                                    <div className="text-xs text-muted-foreground">Recall@K</div>
                                                    <div className="text-sm font-semibold">{model.metrics.recall_at_k?.toFixed(3) || "N/A"}</div>
                                                </div>
                                            </div>
                                        ) : model.status === "training" ? (
                                            <div className="flex items-center justify-center py-4 gap-2">
                                                <Loader2 className="h-5 w-5 animate-spin" />
                                                <span className="text-sm text-muted-foreground">Đang training...</span>
                                            </div>
                                        ) : (
                                            <div className="text-center py-4 text-muted-foreground text-sm">Model chưa được train</div>
                                        )}

                                        <Button
                                            variant="outline"
                                            size="sm"
                                            className="w-full"
                                            onClick={() => handleRetrain(model.name)}
                                            disabled={trainingModel === model.name || model.status === "training"}
                                        >
                                            {trainingModel === model.name ? (
                                                <>
                                                    <Loader2 className="h-4 w-4 animate-spin mr-2" />
                                                    Đang bắt đầu...
                                                </>
                                            ) : (
                                                <>
                                                    <RefreshCw className="h-4 w-4 mr-2" />
                                                    {model.status === "trained" ? "Retrain" : "Train Model"}
                                                </>
                                            )}
                                        </Button>
                                    </div>
                                </CardContent>
                            </Card>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}
