import { useCallback, useState } from "react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { StatusBadge } from "@/components/StatusBadge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

interface Task {
  id: string;
  prompt: string;
  model: string;
  mode: string;
  status: string;
  duration: number;
  created_at: string;
  video_url?: string;
  error_code?: string;
}

export default function Tasks() {
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const fetcher = useCallback(() => {
    const params = statusFilter !== "all" ? `?status=${statusFilter}` : "";
    return apiFetch<Task[]>(`/admin/tasks${params}`);
  }, [statusFilter]);
  const { data: tasks, loading } = usePolling(fetcher, 10000);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Tasks</h1>
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-40 bg-zinc-800 border-zinc-700">
            <SelectValue placeholder="Filter status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="processing">Processing</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
          </SelectContent>
        </Select>
      </div>
      {loading ? <div className="text-zinc-400">Loading...</div> : (
        <div className="rounded-md border border-zinc-800">
          <Table>
            <TableHeader>
              <TableRow className="border-zinc-800 hover:bg-transparent">
                <TableHead className="text-zinc-400">ID</TableHead>
                <TableHead className="text-zinc-400">Prompt</TableHead>
                <TableHead className="text-zinc-400">Model</TableHead>
                <TableHead className="text-zinc-400">Status</TableHead>
                <TableHead className="text-zinc-400">Duration</TableHead>
                <TableHead className="text-zinc-400">Created</TableHead>
                <TableHead className="text-zinc-400">Video</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {tasks?.map((task) => (
                <TableRow key={task.id} className="border-zinc-800">
                  <TableCell className="font-mono text-xs">{task.id}</TableCell>
                  <TableCell className="max-w-[200px] truncate">{task.prompt}</TableCell>
                  <TableCell className="text-xs">{task.model}</TableCell>
                  <TableCell><StatusBadge status={task.status} /></TableCell>
                  <TableCell>{task.duration}s</TableCell>
                  <TableCell className="text-xs text-zinc-400">{new Date(task.created_at).toLocaleString()}</TableCell>
                  <TableCell>
                    {task.video_url ? (
                      <a href={task.video_url} target="_blank" rel="noopener" className="text-blue-400 hover:underline text-xs">View</a>
                    ) : task.error_code ? (
                      <span className="text-xs text-red-400">{task.error_code}</span>
                    ) : "—"}
                  </TableCell>
                </TableRow>
              ))}
              {tasks?.length === 0 && (
                <TableRow><TableCell colSpan={7} className="text-center text-zinc-500 py-8">No tasks found</TableCell></TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
