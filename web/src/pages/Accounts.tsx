import { useCallback, useState } from "react";
import { Plus, Trash2, Edit } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { StatusBadge } from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

interface Account {
  id: string;
  name: string;
  status: string;
  credits_remaining: string;
  last_health_check: string;
}

export default function Accounts() {
  const fetcher = useCallback(() => apiFetch<Account[]>("/admin/accounts"), []);
  const { data: accounts, loading, refresh } = usePolling(fetcher, 30000);
  const [addOpen, setAddOpen] = useState(false);
  const [addName, setAddName] = useState("");
  const [addCookies, setAddCookies] = useState("");
  const [cookieOpen, setCookieOpen] = useState(false);
  const [cookieId, setCookieId] = useState("");
  const [cookieValue, setCookieValue] = useState("");

  const handleAdd = async () => {
    await apiFetch("/admin/accounts", { method: "POST", body: JSON.stringify({ name: addName, cookies: addCookies }) });
    setAddOpen(false); setAddName(""); setAddCookies(""); refresh();
  };
  const handleDelete = async (id: string) => {
    if (!confirm("Delete this account?")) return;
    await apiFetch(`/admin/accounts/${id}`, { method: "DELETE" }); refresh();
  };
  const handleUpdateCookies = async () => {
    await apiFetch(`/admin/accounts/${cookieId}/cookies`, { method: "POST", body: JSON.stringify({ cookies: cookieValue }) });
    setCookieOpen(false); setCookieValue(""); refresh();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Accounts</h1>
        <Dialog open={addOpen} onOpenChange={setAddOpen}>
          <DialogTrigger asChild><Button size="sm"><Plus className="h-4 w-4 mr-2" />Add Account</Button></DialogTrigger>
          <DialogContent className="bg-zinc-900 border-zinc-800 max-w-lg">
            <DialogHeader><DialogTitle>Add Jimeng Account</DialogTitle></DialogHeader>
            <div className="space-y-4">
              <div className="rounded-md bg-zinc-800/50 border border-zinc-700 p-3 text-xs text-zinc-400 space-y-2">
                <p className="font-medium text-zinc-300">How to get cookies:</p>
                <ol className="list-decimal list-inside space-y-1">
                  <li>Open <a href="https://jimeng.jianying.com" target="_blank" rel="noopener" className="text-blue-400 hover:underline">jimeng.jianying.com</a> and log in</li>
                  <li>Press <kbd className="px-1 py-0.5 bg-zinc-700 rounded text-zinc-300">F12</kbd> to open DevTools</li>
                  <li>Go to <span className="text-zinc-300">Application</span> tab &rarr; <span className="text-zinc-300">Cookies</span> &rarr; <span className="text-zinc-300">jimeng.jianying.com</span></li>
                  <li>Select all cookies, right-click &rarr; <span className="text-zinc-300">Copy all</span></li>
                  <li>Or go to <span className="text-zinc-300">Network</span> tab, click any request to jimeng.jianying.com, find <span className="text-zinc-300">Cookie</span> header, copy the full value</li>
                </ol>
                <p className="text-zinc-500">Format: <code className="text-zinc-400">name1=value1; name2=value2; ...</code></p>
              </div>
              <div><Label>Name</Label><Input value={addName} onChange={(e) => setAddName(e.target.value)} placeholder="e.g. My Account" className="bg-zinc-800 border-zinc-700" /></div>
              <div><Label>Cookies</Label><Textarea value={addCookies} onChange={(e) => setAddCookies(e.target.value)} placeholder="sessionid=abc123; passport_csrf_token=xyz789; ..." rows={4} className="bg-zinc-800 border-zinc-700 font-mono text-xs" /></div>
              <Button onClick={handleAdd} disabled={!addName || !addCookies}>Add Account</Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>
      <Dialog open={cookieOpen} onOpenChange={setCookieOpen}>
        <DialogContent className="bg-zinc-900 border-zinc-800">
          <DialogHeader><DialogTitle>Update Cookies</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <Textarea value={cookieValue} onChange={(e) => setCookieValue(e.target.value)} placeholder="Paste new cookies" rows={4} className="bg-zinc-800 border-zinc-700 font-mono text-xs" />
            <Button onClick={handleUpdateCookies} disabled={!cookieValue}>Update</Button>
          </div>
        </DialogContent>
      </Dialog>
      {loading ? <div className="text-zinc-400">Loading...</div> : (
        <div className="rounded-md border border-zinc-800">
          <Table>
            <TableHeader>
              <TableRow className="border-zinc-800 hover:bg-transparent">
                <TableHead className="text-zinc-400">Name</TableHead>
                <TableHead className="text-zinc-400">Status</TableHead>
                <TableHead className="text-zinc-400">Credits</TableHead>
                <TableHead className="text-zinc-400">Last Check</TableHead>
                <TableHead className="text-zinc-400">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {accounts?.map((acc) => (
                <TableRow key={acc.id} className="border-zinc-800">
                  <TableCell className="font-medium">{acc.name}</TableCell>
                  <TableCell><StatusBadge status={acc.status} /></TableCell>
                  <TableCell className="font-mono">{acc.credits_remaining || "—"}</TableCell>
                  <TableCell className="text-xs text-zinc-400">{acc.last_health_check ? new Date(acc.last_health_check).toLocaleString() : "—"}</TableCell>
                  <TableCell>
                    <div className="flex gap-1">
                      <Button variant="ghost" size="sm" onClick={() => { setCookieId(acc.id); setCookieOpen(true); }}><Edit className="h-3 w-3" /></Button>
                      <Button variant="ghost" size="sm" onClick={() => handleDelete(acc.id)}><Trash2 className="h-3 w-3 text-red-400" /></Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
              {accounts?.length === 0 && (
                <TableRow><TableCell colSpan={5} className="text-center text-zinc-500 py-8">No accounts. Add one to get started.</TableCell></TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
