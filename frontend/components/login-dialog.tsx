"use client";

import { useState } from "react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useUser } from "@/lib/user-context";
import { Loader2 } from "lucide-react";

interface LoginDialogProps {
    children: React.ReactNode;
}

export function LoginDialog({ children }: LoginDialogProps) {
    const [open, setOpen] = useState(false);
    const [userId, setUserId] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const { login } = useUser();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");

        const id = parseInt(userId);
        if (isNaN(id) || id < 0) {
            setError("Vui lòng nhập User ID hợp lệ (số nguyên)");
            return;
        }

        setLoading(true);
        const success = await login(id);
        setLoading(false);

        if (success) {
            setOpen(false);
            setUserId("");
        } else {
            setError("Đăng nhập thất bại. Vui lòng thử lại.");
        }
    };

    return (
        <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>{children}</DialogTrigger>
            <DialogContent className="sm:max-w-md">
                <DialogHeader>
                    <DialogTitle>Đăng Nhập</DialogTitle>
                    <DialogDescription>Nhập User ID của bạn để đăng nhập. Dataset có sẵn các user từ 1 đến ~77,000.</DialogDescription>
                </DialogHeader>
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div className="space-y-2">
                        <Label htmlFor="userId">User ID</Label>
                        <Input
                            id="userId"
                            type="number"
                            placeholder="Ví dụ: 1, 100, 1000..."
                            value={userId}
                            onChange={(e) => setUserId(e.target.value)}
                            min={0}
                        />
                        {error && <p className="text-sm text-destructive">{error}</p>}
                    </div>
                    <div className="flex gap-2">
                        <Button type="submit" className="flex-1" disabled={loading}>
                            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            Đăng Nhập
                        </Button>
                        <Button type="button" variant="outline" onClick={() => setOpen(false)}>
                            Hủy
                        </Button>
                    </div>
                    <p className="text-xs text-muted-foreground text-center">
                        💡 Thử với User ID: <strong>1</strong>, <strong>100</strong>, hoặc <strong>276725</strong>
                    </p>
                </form>
            </DialogContent>
        </Dialog>
    );
}
