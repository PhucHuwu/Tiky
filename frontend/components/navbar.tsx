"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { BookOpen, Search, Menu, X, User, LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useState } from "react";
import { useUser } from "@/lib/user-context";
import { LoginDialog } from "@/components/login-dialog";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

export function Navbar() {
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
    const [searchQuery, setSearchQuery] = useState("");
    const { user, isLoggedIn, logout, loading } = useUser();
    const router = useRouter();

    const handleSearch = (e: React.FormEvent) => {
        e.preventDefault();
        if (searchQuery.trim()) {
            router.push(`/browse?q=${encodeURIComponent(searchQuery)}`);
            setSearchQuery("");
        }
    };

    return (
        <nav className="sticky top-0 z-50 w-full border-b border-border/40 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
            <div className="container mx-auto px-4">
                <div className="flex h-16 items-center justify-between">
                    {/* Logo */}
                    <Link href="/" className="flex items-center gap-2 font-bold text-xl">
                        <BookOpen className="h-6 w-6 text-primary" />
                        <span className="bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">Tiky</span>
                    </Link>

                    {/* Desktop Navigation */}
                    <div className="hidden md:flex items-center gap-6">
                        <Link href="/" className="text-sm font-medium hover:text-primary transition-colors">
                            Trang Chủ
                        </Link>
                        <Link href="/browse" className="text-sm font-medium hover:text-primary transition-colors">
                            Khám Phá
                        </Link>
                        <Link href="/my-books" className="text-sm font-medium hover:text-primary transition-colors">
                            Sách Của Tôi
                        </Link>
                        <Link href="/analytics" className="text-sm font-medium hover:text-primary transition-colors">
                            Thống Kê
                        </Link>
                        <Link href="/admin" className="text-sm font-medium hover:text-primary transition-colors">
                            Quản Lý
                        </Link>
                    </div>

                    {/* Search Bar */}
                    <div className="hidden lg:flex items-center gap-2 flex-1 max-w-md mx-6">
                        <form onSubmit={handleSearch} className="relative w-full">
                            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                            <Input
                                type="search"
                                placeholder="Tìm kiếm sách, tác giả..."
                                className="pl-9 w-full"
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                            />
                        </form>
                    </div>

                    {/* Desktop Actions */}
                    <div className="hidden md:flex items-center gap-2">
                        {loading ? (
                            <div className="h-8 w-24 bg-muted animate-pulse rounded" />
                        ) : isLoggedIn ? (
                            <DropdownMenu>
                                <DropdownMenuTrigger asChild>
                                    <Button variant="outline" size="sm" className="gap-2">
                                        <User className="h-4 w-4" />
                                        User #{user?.user_id}
                                    </Button>
                                </DropdownMenuTrigger>
                                <DropdownMenuContent align="end">
                                    <DropdownMenuLabel>Tài Khoản</DropdownMenuLabel>
                                    <DropdownMenuSeparator />
                                    <DropdownMenuItem asChild>
                                        <Link href="/my-books">Sách Của Tôi</Link>
                                    </DropdownMenuItem>
                                    <DropdownMenuItem onClick={logout} className="text-destructive">
                                        <LogOut className="mr-2 h-4 w-4" />
                                        Đăng Xuất
                                    </DropdownMenuItem>
                                </DropdownMenuContent>
                            </DropdownMenu>
                        ) : (
                            <>
                                <LoginDialog>
                                    <Button variant="ghost" size="sm">
                                        Đăng Nhập
                                    </Button>
                                </LoginDialog>
                                <LoginDialog>
                                    <Button size="sm">Đăng Ký</Button>
                                </LoginDialog>
                            </>
                        )}
                    </div>

                    {/* Mobile Menu Button */}
                    <button className="md:hidden p-2" onClick={() => setMobileMenuOpen(!mobileMenuOpen)}>
                        {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
                    </button>
                </div>

                {/* Mobile Menu */}
                {mobileMenuOpen && (
                    <div className="md:hidden py-4 space-y-4 border-t border-border/40">
                        <form onSubmit={handleSearch} className="relative">
                            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                            <Input
                                type="search"
                                placeholder="Tìm kiếm sách..."
                                className="pl-9 w-full"
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                            />
                        </form>
                        <div className="flex flex-col gap-2">
                            <Link href="/" className="text-sm font-medium py-2 hover:text-primary transition-colors">
                                Trang Chủ
                            </Link>
                            <Link href="/browse" className="text-sm font-medium py-2 hover:text-primary transition-colors">
                                Khám Phá
                            </Link>
                            <Link href="/my-books" className="text-sm font-medium py-2 hover:text-primary transition-colors">
                                Sách Của Tôi
                            </Link>
                            <Link href="/analytics" className="text-sm font-medium py-2 hover:text-primary transition-colors">
                                Thống Kê
                            </Link>
                            <Link href="/admin" className="text-sm font-medium py-2 hover:text-primary transition-colors">
                                Quản Lý
                            </Link>
                            <div className="flex gap-2 pt-2">
                                {isLoggedIn ? (
                                    <>
                                        <span className="flex-1 text-sm py-2">User #{user?.user_id}</span>
                                        <Button variant="outline" size="sm" onClick={logout}>
                                            <LogOut className="h-4 w-4 mr-2" />
                                            Đăng Xuất
                                        </Button>
                                    </>
                                ) : (
                                    <>
                                        <LoginDialog>
                                            <Button variant="ghost" size="sm" className="flex-1">
                                                Đăng Nhập
                                            </Button>
                                        </LoginDialog>
                                        <LoginDialog>
                                            <Button size="sm" className="flex-1">
                                                Đăng Ký
                                            </Button>
                                        </LoginDialog>
                                    </>
                                )}
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </nav>
    );
}
