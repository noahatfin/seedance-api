import { useCallback } from "react";
import { Users, Coins, Video, AlertCircle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { StatCard } from "@/components/StatCard";

interface Stats {
  accounts: { total: number; healthy: number; unhealthy: number; low_credits: number };
  credits: { total: number };
  tasks: { pending: number; processing: number; completed: number; failed: number };
}

export default function Dashboard() {
  const fetcher = useCallback(() => apiFetch<Stats>("/admin/stats"), []);
  const { data, loading } = usePolling(fetcher, 30000);

  if (loading || !data) return <div className="text-zinc-400">Loading...</div>;

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">Overview</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Accounts" value={data.accounts.total} description={`${data.accounts.healthy} healthy, ${data.accounts.unhealthy} unhealthy`} icon={Users} />
        <StatCard title="Total Credits" value={data.credits.total} icon={Coins} />
        <StatCard title="Active Tasks" value={data.tasks.pending + data.tasks.processing} description={`${data.tasks.pending} pending, ${data.tasks.processing} processing`} icon={Video} />
        <StatCard title="Completed / Failed" value={`${data.tasks.completed} / ${data.tasks.failed}`} icon={AlertCircle} />
      </div>
    </div>
  );
}
