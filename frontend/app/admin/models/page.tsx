"use client";

import { useState, useEffect, useRef } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import { Loader2, RefreshCw, Brain, ArrowLeft, Terminal, X } from "lucide-react";
import Link from "next/link";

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
        catalog_coverage?: number;
        diversity?: number;
        novelty?: number;
        trained_at?: string;
    };
}

interface TrainingLog {
    timestamp: string;
    message: string;
    level: string;
}

export default function ModelsPage() {
    const [models, setModels] = useState<ModelInfo[]>([]);

    const [loading, setLoading] = useState(true);
    const [trainingModel, setTrainingModel] = useState<string | null>(null);
    const [selectedLogModel, setSelectedLogModel] = useState<string | null>(null);
    const [logs, setLogs] = useState<TrainingLog[]>([]);
    const logsEndRef = useRef<HTMLDivElement>(null);
    const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);

    const fetchData = async () => {
        try {
            setLoading(true);

            const modelsRes = await fetch("http://localhost:8000/api/admin/models");

            if (modelsRes.ok) {
                setModels(await modelsRes.json());
            }
        } catch (err) {
            console.error("Failed to fetch:", err);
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
            await fetch(`http://localhost:8000/api/admin/models/${modelName}/retrain`, { method: "POST" });
            setTimeout(() => {
                fetchData();
                setTrainingModel(null);
            }, 3000);
        } catch (err) {
            console.error("Retrain failed:", err);
            setTrainingModel(null);
        }
    };

    const handleTrainAll = async () => {
        try {
            await fetch("http://localhost:8000/api/admin/train-all", { method: "POST" });
            setTimeout(fetchData, 5000);
        } catch (err) {
            console.error("Train all failed:", err);
        }
    };

    const fetchLogs = async (modelName: string) => {
        try {
            const res = await fetch(`http://localhost:8000/api/admin/models/${modelName}/logs`);
            if (res.ok) {
                const data = await res.json();
                setLogs(data.logs || []);
                // Also refresh models to get updated status
                const modelsRes = await fetch("http://localhost:8000/api/admin/models");
                if (modelsRes.ok) setModels(await modelsRes.json());
            }
        } catch (err) {
            console.error("Failed to fetch logs:", err);
        }
    };

    const openLogsPanel = (modelName: string) => {
        setSelectedLogModel(modelName);
        fetchLogs(modelName);
        // Start polling for logs
        if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = setInterval(() => fetchLogs(modelName), 2000);
    };

    const closeLogsPanel = () => {
        setSelectedLogModel(null);
        setLogs([]);
        if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
        }
    };

    useEffect(() => {
        // Auto-scroll logs to bottom
        logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [logs]);

    useEffect(() => {
        return () => {
            if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
        };
    }, []);

    if (loading) {
        return (
            <div className="container mx-auto px-4 py-8 flex justify-center items-center min-h-[60vh]">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
        );
    }

    const trainedModels = models.filter((m) => m.status === "trained");

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="space-y-8">
                {/* Header */}
                <div className="flex items-center justify-between">
                    <div className="space-y-2">
                        <div className="flex items-center gap-2">
                            <Button variant="ghost" size="icon" asChild>
                                <Link href="/admin">
                                    <ArrowLeft className="h-4 w-4" />
                                </Link>
                            </Button>
                            <h1 className="text-4xl font-bold">Quản Lý Models</h1>
                        </div>
                        <p className="text-muted-foreground">Xem trạng thái, đánh giá và retrain các recommendation models</p>
                    </div>
                    <div className="flex gap-2">
                        <Button onClick={fetchData} variant="outline" className="gap-2">
                            <RefreshCw className="h-4 w-4" />
                            Làm mới
                        </Button>
                        <Button onClick={handleTrainAll} className="gap-2">
                            <Brain className="h-4 w-4" />
                            Train Tất Cả
                        </Button>
                    </div>
                </div>

                {/* Models Grid */}
                <div className="grid lg:grid-cols-2 gap-6">
                    {models.map((model) => (
                        <Card key={model.name}>
                            <CardHeader>
                                <div className="flex items-start justify-between">
                                    <div className="space-y-1">
                                        <CardTitle className="text-xl">{model.display_name}</CardTitle>
                                        <CardDescription>{model.description}</CardDescription>
                                    </div>
                                    <Badge variant={model.status === "trained" ? "default" : model.status === "training" ? "secondary" : "outline"}>
                                        {model.status === "trained" ? "Trained" : model.status === "training" ? "Training" : "Not Trained"}
                                    </Badge>
                                </div>
                            </CardHeader>
                            <CardContent className="space-y-4">
                                {model.metrics && model.status === "trained" ? (
                                    <>
                                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                                            <div className="text-center p-2 bg-muted/50 rounded">
                                                <div className="text-xs text-muted-foreground">RMSE</div>
                                                <div className="text-lg font-bold text-blue-600">{model.metrics.rmse?.toFixed(4) || "N/A"}</div>
                                            </div>
                                            <div className="text-center p-2 bg-muted/50 rounded">
                                                <div className="text-xs text-muted-foreground">MAE</div>
                                                <div className="text-lg font-bold text-green-600">{model.metrics.mae?.toFixed(4) || "N/A"}</div>
                                            </div>
                                            <div className="text-center p-2 bg-muted/50 rounded">
                                                <div className="text-xs text-muted-foreground">Precision@K</div>
                                                <div className="text-lg font-bold text-purple-600">{model.metrics.precision_at_k?.toFixed(4) || "N/A"}</div>
                                            </div>
                                            <div className="text-center p-2 bg-muted/50 rounded">
                                                <div className="text-xs text-muted-foreground">Recall@K</div>
                                                <div className="text-lg font-bold text-orange-600">{model.metrics.recall_at_k?.toFixed(4) || "N/A"}</div>
                                            </div>
                                        </div>
                                        {(model.metrics.catalog_coverage || model.metrics.diversity) && (
                                            <div className="grid grid-cols-3 gap-3">
                                                <div className="text-center p-2 bg-muted/30 rounded">
                                                    <div className="text-xs text-muted-foreground">Coverage</div>
                                                    <div className="font-medium">
                                                        {(model.metrics.catalog_coverage ? model.metrics.catalog_coverage * 100 : 0).toFixed(1)}%
                                                    </div>
                                                </div>
                                                <div className="text-center p-2 bg-muted/30 rounded">
                                                    <div className="text-xs text-muted-foreground">Diversity</div>
                                                    <div className="font-medium">{model.metrics.diversity?.toFixed(3) || "N/A"}</div>
                                                </div>
                                                <div className="text-center p-2 bg-muted/30 rounded">
                                                    <div className="text-xs text-muted-foreground">Novelty</div>
                                                    <div className="font-medium">{model.metrics.novelty?.toFixed(2) || "N/A"}</div>
                                                </div>
                                            </div>
                                        )}
                                        {model.metrics.trained_at && (
                                            <div className="text-xs text-muted-foreground text-center">
                                                Trained: {new Date(model.metrics.trained_at).toLocaleString("vi-VN")}
                                            </div>
                                        )}
                                    </>
                                ) : model.status === "training" ? (
                                    <div className="flex items-center justify-center py-8 gap-2">
                                        <Loader2 className="h-6 w-6 animate-spin" />
                                        <span className="text-muted-foreground">Đang training...</span>
                                    </div>
                                ) : (
                                    <div className="text-center py-8 text-muted-foreground">Model chưa được train. Click nút bên dưới để bắt đầu.</div>
                                )}

                                <div className="flex gap-2">
                                    <Button
                                        variant="outline"
                                        className="flex-1"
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
                                                {model.status === "trained" ? "Retrain" : "Train"}
                                            </>
                                        )}
                                    </Button>
                                    <Button variant="secondary" onClick={() => openLogsPanel(model.name)}>
                                        <Terminal className="h-4 w-4 mr-2" />
                                        Logs
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                </div>

                {/* Logs Panel - Modal/Overlay */}
                {selectedLogModel && (
                    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
                        <Card className="w-full max-w-3xl max-h-[80vh] flex flex-col">
                            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                                <div>
                                    <CardTitle className="text-lg flex items-center gap-2">
                                        <Terminal className="h-5 w-5" />
                                        Training Logs: {selectedLogModel}
                                    </CardTitle>
                                    <CardDescription>
                                        {models.find((m) => m.name === selectedLogModel)?.status === "training"
                                            ? "Đang training... (cập nhật mỗi 2 giây)"
                                            : logs.length > 0
                                            ? "Hoàn thành"
                                            : "Chưa có logs"}
                                    </CardDescription>
                                </div>
                                <Button variant="ghost" size="icon" onClick={closeLogsPanel}>
                                    <X className="h-4 w-4" />
                                </Button>
                            </CardHeader>
                            <CardContent className="flex-1 overflow-hidden">
                                <div className="bg-zinc-900 text-zinc-100 rounded-lg p-4 h-[400px] overflow-y-auto font-mono text-sm">
                                    {logs.length > 0 ? (
                                        logs.map((log, index) => (
                                            <div key={index} className={`mb-1 ${log.level === "error" ? "text-red-400" : ""}`}>
                                                <span className="text-zinc-500 mr-2">[{new Date(log.timestamp).toLocaleTimeString("vi-VN")}]</span>
                                                <span>{log.message}</span>
                                            </div>
                                        ))
                                    ) : (
                                        <div className="text-zinc-500 text-center py-8">Chưa có logs. Hãy train model để xem tiến trình.</div>
                                    )}
                                    <div ref={logsEndRef} />
                                </div>
                            </CardContent>
                        </Card>
                    </div>
                )}

                {/* Comparison Section */}
                <div className="mt-8">
                    <Card>
                        <CardHeader>
                            <CardTitle>So Sánh Metrics Các Models</CardTitle>
                            <CardDescription>Đánh giá hiệu suất giữa các recommendation models</CardDescription>
                        </CardHeader>
                        <CardContent>
                            {trainedModels.length > 0 ? (
                                <div className="overflow-x-auto">
                                    <table className="w-full text-sm">
                                        <thead>
                                            <tr className="border-b">
                                                <th className="text-left p-2">Model</th>
                                                <th className="text-center p-2">RMSE ↓</th>
                                                <th className="text-center p-2">MAE ↓</th>
                                                <th className="text-center p-2">Precision@K ↑</th>
                                                <th className="text-center p-2">Recall@K ↑</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {trainedModels.map((m) => (
                                                <tr key={m.name} className="border-b hover:bg-muted/50">
                                                    <td className="p-2 font-medium">{m.display_name}</td>
                                                    <td className="p-2 text-center">{m.metrics?.rmse?.toFixed(4) || "N/A"}</td>
                                                    <td className="p-2 text-center">{m.metrics?.mae?.toFixed(4) || "N/A"}</td>
                                                    <td className="p-2 text-center">{m.metrics?.precision_at_k?.toFixed(4) || "N/A"}</td>
                                                    <td className="p-2 text-center">{m.metrics?.recall_at_k?.toFixed(4) || "N/A"}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            ) : (
                                <div className="text-center py-8 text-muted-foreground">
                                    Chưa có model nào được train. Hãy train ít nhất 1 model để xem so sánh.
                                </div>
                            )}
                        </CardContent>
                    </Card>
                </div>
            </div>
        </div>
    );
}
