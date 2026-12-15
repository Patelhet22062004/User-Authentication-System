"use client";

import Link from "next/link";
import { useEffect } from "react";

import { useAuthStore } from "@/stores/auth-store";

export default function HomePage() {
  const user = useAuthStore((s) => s.user);
  const initSession = useAuthStore((s) => s.initSession);

  useEffect(() => {
    initSession();
  }, [initSession]);

  return (
    <main className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-md rounded-xl border border-zinc-200 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold">User Authentication System</h1>
        <p className="mt-2 text-sm text-zinc-600">
          Next.js, FastAPI, and PostgreSQL authentication app with JWT access
          tokens, database refresh tokens, and httpOnly cookies.
        </p>

        <div className="mt-6 flex gap-3">
          {user ? (
            <>
              <Link
                href="/dashboard"
                className="rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white"
              >
                Dashboard
              </Link>
              <Link
                href="/profile"
                className="rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium"
              >
                Profile
              </Link>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="rounded-lg bg-zinc-900 px-4 py-2 text-sm font-medium text-white"
              >
                Login
              </Link>
              <Link
                href="/register"
                className="rounded-lg border border-zinc-300 px-4 py-2 text-sm font-medium"
              >
                Register
              </Link>
            </>
          )}
        </div>
      </div>
    </main>
  );
}
