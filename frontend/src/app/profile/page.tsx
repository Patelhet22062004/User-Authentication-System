"use client";

import { ProtectedLayout } from "@/components/protected-layout";
import { useAuthStore } from "@/stores/auth-store";

function ProfileDetails() {
  const user = useAuthStore((s) => s.user);
  if (!user) return null;

  const createdDate = new Date(user.created_at).toLocaleDateString(undefined, {
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">User Profile</h1>
        <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
          Your registered account information.
        </p>
      </div>

      <div className="rounded-xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-900">
        <dl className="space-y-4 text-sm">
          <div>
            <dt className="text-zinc-500">Name</dt>
            <dd className="mt-0.5 font-medium">{user.name}</dd>
          </div>
          <div>
            <dt className="text-zinc-500">Email</dt>
            <dd className="mt-0.5 font-medium">{user.email}</dd>
          </div>
          <div>
            <dt className="text-zinc-500">Account Created</dt>
            <dd className="mt-0.5 font-medium">{createdDate}</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}

export default function ProfilePage() {
  return (
    <ProtectedLayout>
      <ProfileDetails />
    </ProtectedLayout>
  );
}
