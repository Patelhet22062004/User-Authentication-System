"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuthStore } from "@/stores/auth-store";

const links = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/profile", label: "Profile" },
];

export function ProtectedLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, isInitialized, initSession, logout } = useAuthStore();

  useEffect(() => {
    initSession();
  }, [initSession]);

  useEffect(() => {
    if (isInitialized && !user) {
      router.replace(`/login?next=${pathname}`);
    }
  }, [isInitialized, user, pathname, router]);

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  if (!user) {
    return <p className="p-8 text-center text-sm text-zinc-500">Loading...</p>;
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex h-14 max-w-4xl items-center justify-between px-4">
          <div className="flex items-center gap-4">
            <span className="font-semibold">AuthApp</span>
            <nav className="flex gap-2 text-sm">
              {links.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  className={`rounded px-2.5 py-1 ${
                    pathname === link.href ? "bg-zinc-900 text-white" : "text-zinc-600 hover:bg-zinc-100"
                  }`}
                >
                  {link.label}
                </Link>
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-zinc-600">{user.name}</span>
            <button onClick={handleLogout} className="rounded border border-zinc-300 px-3 py-1 hover:bg-zinc-100">
              Logout
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-8">{children}</main>
    </div>
  );
}
