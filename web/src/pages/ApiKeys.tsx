import { useCallback, useState } from "react";
import { Plus, Trash2, Copy, Check } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

interface ApiKeyItem { id: string; name: string; key: string; created_at: string; }

function maskKey(key: string) {
  if (key.length <= 8) return key;
  return key.slice(0, 3) + "****" + key.slice(-4);
}

export default function ApiKeys() {
  const fetcher = useCallback(() => apiFetch<ApiKeyItem[]>("/admin/api-keys"), []);
  const { data: keys, loading, refresh } = usePolling(fetcher, 60000);
  const [createOpen, setCreateOpen] = useState(false);
  const [name, setName] = useState("");
  const [newKey, setNewKey] = useState("");
  const [copied, setCopied] = useState(false);

  const handleCreate = async () => {
    const result = await apiFetch<ApiKeyItem>("/admin/api-keys", { method: "POST", body: JSON.stringify({ name }) });
    setNewKey(result.key); setName(""); refresh();
  };
  const handleRevoke = async (id: string) => {
    if (!confirm("Revoke this API key?")) return;
    await apiFetch(`/admin/api-keys/${id}`, { method: "DELETE" }); refresh();
  };
  const handleCopy = () => {
    navigator.clipboard.writeText(newKey);
    setCopied(true); setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">API Keys</h1>
        <Dialog open={createOpen} onOpenChange={(open) => { setCreateOpen(open); if (!open) setNewKey(""); }}>
          <DialogTrigger asChild><Button size="sm"><Plus className="h-4 w-4 mr-2" />Create Key</Button></DialogTrigger>
          <DialogContent className="bg-zinc-900 border-zinc-800">
            <DialogHeader><DialogTitle>Create API Key</DialogTitle></DialogHeader>
            {newKey ? (
              <div className="space-y-4">
                <p className="text-sm text-zinc-400">Copy this key now. It won't be shown again.</p>
                <div className="flex gap-2">
                  <Input value={newKey} readOnly className="bg-zinc-800 border-zinc-700 font-mono text-xs" />
                  <Button variant="outline" size="sm" onClick={handleCopy}>
                    {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                  </Button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div><Label>Name</Label><Input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. My App" className="bg-zinc-800 border-zinc-700" /></div>
                <Button onClick={handleCreate} disabled={!name}>Create</Button>
              </div>
            )}
          </DialogContent>
        </Dialog>
      </div>
      {loading ? <div className="text-zinc-400">Loading...</div> : (
        <div className="rounded-md border border-zinc-800">
          <Table>
            <TableHeader>
              <TableRow className="border-zinc-800 hover:bg-transparent">
                <TableHead className="text-zinc-400">Name</TableHead>
                <TableHead className="text-zinc-400">Key</TableHead>
                <TableHead className="text-zinc-400">Created</TableHead>
                <TableHead className="text-zinc-400">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {keys?.map((k) => (
                <TableRow key={k.id} className="border-zinc-800">
                  <TableCell className="font-medium">{k.name}</TableCell>
                  <TableCell className="font-mono text-xs text-zinc-400">{maskKey(k.key)}</TableCell>
                  <TableCell className="text-xs text-zinc-400">{k.created_at ? new Date(k.created_at).toLocaleString() : "—"}</TableCell>
                  <TableCell><Button variant="ghost" size="sm" onClick={() => handleRevoke(k.id)}><Trash2 className="h-3 w-3 text-red-400" /></Button></TableCell>
                </TableRow>
              ))}
              {keys?.length === 0 && (
                <TableRow><TableCell colSpan={4} className="text-center text-zinc-500 py-8">No API keys. Create one to get started.</TableCell></TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
