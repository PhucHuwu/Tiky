"use client";

import { useState, useEffect } from "react";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Trophy, Medal, Award, User } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";

interface UserRank {
    user_id: number;
    rating_count: number;
    avg_rating: number;
}

export function UserLeaderboard() {
    const [users, setUsers] = useState<UserRank[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchLeaderboard = async () => {
            try {
                const response = await fetch("http://localhost:8000/api/analytics/top-users?limit=10");
                if (response.ok) {
                    const data = await response.json();
                    setUsers(data);
                }
            } catch (err) {
                console.error("Failed to fetch leaderboard:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchLeaderboard();
    }, []);

    const getRankIcon = (rank: number) => {
        switch (rank) {
            case 1:
                return <Trophy className="h-5 w-5 text-yellow-500" />;
            case 2:
                return <Medal className="h-5 w-5 text-gray-400" />;
            case 3:
                return <Award className="h-5 w-5 text-amber-700" />;
            default:
                return <span className="text-muted-foreground font-semibold">{rank}</span>;
        }
    };

    if (loading) {
        return (
            <div className="space-y-2">
                {[1, 2, 3, 4, 5].map((i) => (
                    <Skeleton key={i} className="h-12 w-full" />
                ))}
            </div>
        );
    }

    return (
        <div className="rounded-md border">
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead className="w-[80px]">Hạng</TableHead>
                        <TableHead>User ID</TableHead>
                        <TableHead className="text-right">Số Đánh Giá</TableHead>
                        <TableHead className="text-right">Điểm TB</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {users.length > 0 ? (
                        users.map((user, index) => (
                            <TableRow key={user.user_id}>
                                <TableCell className="font-medium">
                                    <div className="flex items-center justify-center">{getRankIcon(index + 1)}</div>
                                </TableCell>
                                <TableCell>
                                    <div className="flex items-center gap-2">
                                        <User className="h-4 w-4 text-muted-foreground" />
                                        <span className="font-mono">#{user.user_id}</span>
                                    </div>
                                </TableCell>
                                <TableCell className="text-right font-semibold">{user.rating_count.toLocaleString()}</TableCell>
                                <TableCell className="text-right">{user.avg_rating.toFixed(1)}</TableCell>
                            </TableRow>
                        ))
                    ) : (
                        <TableRow>
                            <TableCell colSpan={4} className="text-center text-muted-foreground">
                                Không có dữ liệu
                            </TableCell>
                        </TableRow>
                    )}
                </TableBody>
            </Table>
        </div>
    );
}
