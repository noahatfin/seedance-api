# Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a minimal admin dashboard (React SPA) served by FastAPI, with multi-stage Docker build.

**Architecture:** React + Vite + shadcn/ui frontend builds to `web/dist/`, FastAPI serves the static files with SPA catch-all. Two new backend endpoints (`/admin/stats`, `/admin/tasks`). Single Docker image via multi-stage build.

**Tech Stack:** React 18, TypeScript, Vite, shadcn/ui, Tailwind CSS, React Router v7, Lucide icons

---

## File Map

### New files (frontend)

```
web/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tsconfig.app.json
├── tailwind.config.ts
├── postcss.config.js
├── components.json
├── index.html
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── globals.css
│   ├── lib/
│   │   ├── api.ts
│   │   └── utils.ts
│   ├── hooks/
│   │   ├── use-auth.tsx
│   │   └── use-polling.ts
│   ├── components/
│   │   ├── ui/
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── input.tsx
│   │   │   ├── badge.tsx
│   │   │   ├── table.tsx
│   │   │   ├── dialog.tsx
│   │   │   ├── select.tsx
│   │   │   ├── textarea.tsx
│   │   │   └── label.tsx
│   │   ├── StatusBadge.tsx
│   │   └── StatCard.tsx
│   ├── pages/
│   │   ├── Login.tsx
│   │   ├── Dashboard.tsx
│   │   ├── Tasks.tsx
│   │   ├── Accounts.tsx
│   │   └── ApiKeys.tsx
│   └── layouts/
│       └── AppLayout.tsx
```

### Modified files (backend)

```
app/api/admin.py          — add /admin/stats and /admin/tasks endpoints
app/storage/task_store.py — add list_all() method
app/main.py               — mount static files + SPA catch-all
Dockerfile                — multi-stage build
docker-compose.yml        — minor updates
.gitignore                — add web/node_modules, web/dist
tests/test_admin_api.py   — tests for new endpoints
```

---

### Task 1: Scaffold React + Vite + Tailwind

**Files:**
- Create: `web/package.json`
- Create: `web/vite.config.ts`
- Create: `web/tsconfig.json`
- Create: `web/tsconfig.app.json`
- Create: `web/tailwind.config.ts`
- Create: `web/postcss.config.js`
- Create: `web/index.html`
- Create: `web/src/main.tsx`
- Create: `web/src/App.tsx`
- Create: `web/src/globals.css`
- Create: `web/src/lib/utils.ts`
- Create: `web/components.json`
- Modify: `.gitignore`

- [ ] **Step 1: Create web/package.json**

```json
{
  "name": "seedance-dashboard",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^7.1.1",
    "lucide-react": "^0.469.0",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.6.0",
    "class-variance-authority": "^0.7.1",
    "@radix-ui/react-dialog": "^1.1.4",
    "@radix-ui/react-label": "^2.1.1",
    "@radix-ui/react-select": "^2.1.4",
    "@radix-ui/react-slot": "^1.1.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.18",
    "@types/react-dom": "^18.3.5",
    "@vitejs/plugin-react": "^4.3.4",
    "autoprefixer": "^10.4.20",
    "postcss": "^8.4.49",
    "tailwindcss": "^3.4.17",
    "typescript": "~5.6.2",
    "vite": "^6.0.5"
  }
}
```

- [ ] **Step 2: Create web/vite.config.ts**

```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
  build: {
    outDir: "dist",
  },
});
```

- [ ] **Step 3: Create web/tsconfig.json**

```json
{
  "files": [],
  "references": [{ "path": "./tsconfig.app.json" }]
}
```

- [ ] **Step 4: Create web/tsconfig.app.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "noUncheckedSideEffectImports": true,
    "baseUrl": ".",
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["src"]
}
```

- [ ] **Step 5: Create web/tailwind.config.ts**

```typescript
import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {},
  },
  plugins: [],
};

export default config;
```

- [ ] **Step 6: Create web/postcss.config.js**

```javascript
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};
```

- [ ] **Step 7: Create web/components.json**

```json
{
  "$schema": "https://ui.shadcn.com/schema.json",
  "style": "new-york",
  "rsc": false,
  "tsx": true,
  "tailwind": {
    "config": "tailwind.config.ts",
    "css": "src/globals.css",
    "baseColor": "zinc",
    "cssVariables": true
  },
  "aliases": {
    "components": "@/components",
    "utils": "@/lib/utils",
    "ui": "@/components/ui",
    "lib": "@/lib",
    "hooks": "@/hooks"
  }
}
```

- [ ] **Step 8: Create web/index.html**

```html
<!DOCTYPE html>
<html lang="en" class="dark">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Seedance API Dashboard</title>
  </head>
  <body class="min-h-screen bg-zinc-950 text-zinc-50">
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 9: Create web/src/globals.css**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root {
    --background: 240 10% 3.9%;
    --foreground: 0 0% 98%;
    --card: 240 10% 3.9%;
    --card-foreground: 0 0% 98%;
    --popover: 240 10% 3.9%;
    --popover-foreground: 0 0% 98%;
    --primary: 217.2 91.2% 59.8%;
    --primary-foreground: 0 0% 98%;
    --secondary: 240 3.7% 15.9%;
    --secondary-foreground: 0 0% 98%;
    --muted: 240 3.7% 15.9%;
    --muted-foreground: 240 5% 64.9%;
    --accent: 240 3.7% 15.9%;
    --accent-foreground: 0 0% 98%;
    --destructive: 0 62.8% 30.6%;
    --destructive-foreground: 0 0% 98%;
    --border: 240 3.7% 15.9%;
    --input: 240 3.7% 15.9%;
    --ring: 217.2 91.2% 59.8%;
    --radius: 0.5rem;
  }
}

@layer base {
  * {
    @apply border-border;
  }
  body {
    @apply bg-background text-foreground;
  }
}
```

- [ ] **Step 10: Create web/src/lib/utils.ts**

```typescript
import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

- [ ] **Step 11: Create web/src/main.tsx**

```tsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "@/hooks/use-auth";
import App from "./App";
import "./globals.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>
);
```

- [ ] **Step 12: Create web/src/App.tsx (placeholder)**

```tsx
import { Routes, Route, Navigate } from "react-router-dom";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<div>Seedance Dashboard</div>} />
    </Routes>
  );
}
```

- [ ] **Step 13: Update .gitignore**

Add to `.gitignore`:
```
web/node_modules/
web/dist/
```

- [ ] **Step 14: Install deps and verify build**

Run:
```bash
cd /Users/yingwei/seedance-api/web && npm install && npm run build
```
Expected: Build succeeds, `web/dist/` contains `index.html` + `assets/`.

- [ ] **Step 15: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/ .gitignore
git commit -m "feat: scaffold React + Vite + Tailwind frontend"
```

---

### Task 2: API Client + Auth Hook

**Files:**
- Create: `web/src/lib/api.ts`
- Create: `web/src/hooks/use-auth.tsx`

- [ ] **Step 1: Create web/src/lib/api.ts**

```typescript
const API_BASE = "/api/v1";

function getApiKey(): string | null {
  return localStorage.getItem("admin_api_key");
}

export function setApiKey(key: string) {
  localStorage.setItem("admin_api_key", key);
}

export function clearApiKey() {
  localStorage.removeItem("admin_api_key");
}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const key = getApiKey();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (key) {
    headers["Authorization"] = `Bearer ${key}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    clearApiKey();
    window.location.href = "/login";
    throw new Error("Unauthorized");
  }

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `HTTP ${res.status}`);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}
```

- [ ] **Step 2: Create web/src/hooks/use-auth.tsx**

```tsx
import {
  createContext,
  useContext,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import { setApiKey, clearApiKey, apiFetch } from "@/lib/api";

interface AuthContextType {
  isAuthenticated: boolean;
  login: (key: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(
    () => !!localStorage.getItem("admin_api_key")
  );

  const login = useCallback(async (key: string) => {
    setApiKey(key);
    try {
      await apiFetch("/admin/accounts");
      setIsAuthenticated(true);
    } catch {
      clearApiKey();
      setIsAuthenticated(false);
      throw new Error("Invalid API key");
    }
  }, []);

  const logout = useCallback(() => {
    clearApiKey();
    setIsAuthenticated(false);
  }, []);

  return (
    <AuthContext.Provider value={{ isAuthenticated, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be inside AuthProvider");
  return ctx;
}
```

- [ ] **Step 3: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/src/lib/api.ts web/src/hooks/use-auth.tsx
git commit -m "feat: add API client and auth hook"
```

---

### Task 3: shadcn UI Components

**Files:**
- Create: `web/src/components/ui/button.tsx`
- Create: `web/src/components/ui/card.tsx`
- Create: `web/src/components/ui/input.tsx`
- Create: `web/src/components/ui/badge.tsx`
- Create: `web/src/components/ui/table.tsx`
- Create: `web/src/components/ui/dialog.tsx`
- Create: `web/src/components/ui/label.tsx`
- Create: `web/src/components/ui/textarea.tsx`
- Create: `web/src/components/ui/select.tsx`
- Create: `web/src/components/StatusBadge.tsx`
- Create: `web/src/components/StatCard.tsx`

- [ ] **Step 1: Install shadcn components**

Run:
```bash
cd /Users/yingwei/seedance-api/web
npx shadcn@latest add button card input badge table dialog label textarea select --yes
```

If the CLI doesn't work (no interactive mode), create the component files manually following the shadcn source. The components are thin wrappers around Radix primitives with Tailwind classes.

- [ ] **Step 2: Create web/src/components/StatusBadge.tsx**

```tsx
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const STATUS_STYLES: Record<string, string> = {
  healthy: "bg-green-500/20 text-green-400 border-green-500/30",
  completed: "bg-green-500/20 text-green-400 border-green-500/30",
  unhealthy: "bg-red-500/20 text-red-400 border-red-500/30",
  failed: "bg-red-500/20 text-red-400 border-red-500/30",
  low_credits: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
  processing: "bg-blue-500/20 text-blue-400 border-blue-500/30",
  pending: "bg-zinc-500/20 text-zinc-400 border-zinc-500/30",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <Badge variant="outline" className={cn("text-xs", STATUS_STYLES[status])}>
      {status}
    </Badge>
  );
}
```

- [ ] **Step 3: Create web/src/components/StatCard.tsx**

```tsx
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { type LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon: LucideIcon;
}

export function StatCard({ title, value, icon: Icon, description }: StatCardProps) {
  return (
    <Card className="bg-zinc-900 border-zinc-800">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-zinc-400">
          {title}
        </CardTitle>
        <Icon className="h-4 w-4 text-zinc-500" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {description && (
          <p className="text-xs text-zinc-500 mt-1">{description}</p>
        )}
      </CardContent>
    </Card>
  );
}
```

- [ ] **Step 4: Verify build**

Run: `cd /Users/yingwei/seedance-api/web && npm run build`
Expected: Build succeeds.

- [ ] **Step 5: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/src/components/
git commit -m "feat: add shadcn UI components, StatusBadge, and StatCard"
```

---

### Task 4: Polling Hook

**Files:**
- Create: `web/src/hooks/use-polling.ts`

- [ ] **Step 1: Create web/src/hooks/use-polling.ts**

```typescript
import { useState, useEffect, useCallback } from "react";

export function usePolling<T>(
  fetcher: () => Promise<T>,
  intervalMs: number = 10000
) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const result = await fetcher();
      setData(result);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }, [fetcher]);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, intervalMs);
    return () => clearInterval(id);
  }, [refresh, intervalMs]);

  return { data, error, loading, refresh };
}
```

- [ ] **Step 2: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/src/hooks/use-polling.ts
git commit -m "feat: add usePolling hook for auto-refresh"
```

---

### Task 5: Login Page

**Files:**
- Create: `web/src/pages/Login.tsx`

- [ ] **Step 1: Create web/src/pages/Login.tsx**

```tsx
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";

export default function Login() {
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(key);
      navigate("/dashboard");
    } catch {
      setError("Invalid API key");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-zinc-950">
      <Card className="w-full max-w-md bg-zinc-900 border-zinc-800">
        <CardHeader className="text-center">
          <CardTitle className="text-2xl">Seedance API</CardTitle>
          <CardDescription>Enter your admin API key to continue</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              type="password"
              placeholder="Admin API Key"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              className="bg-zinc-800 border-zinc-700"
            />
            {error && <p className="text-sm text-red-400">{error}</p>}
            <Button type="submit" className="w-full" disabled={loading || !key}>
              {loading ? "Verifying..." : "Login"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/src/pages/Login.tsx
git commit -m "feat: add Login page"
```

---

### Task 6: App Layout + Routing

**Files:**
- Create: `web/src/layouts/AppLayout.tsx`
- Modify: `web/src/App.tsx`

- [ ] **Step 1: Create web/src/layouts/AppLayout.tsx**

```tsx
import { NavLink, Outlet, Navigate } from "react-router-dom";
import { useAuth } from "@/hooks/use-auth";
import {
  LayoutDashboard,
  Video,
  Users,
  Key,
  LogOut,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { to: "/tasks", label: "Tasks", icon: Video },
  { to: "/accounts", label: "Accounts", icon: Users },
  { to: "/api-keys", label: "API Keys", icon: Key },
];

export default function AppLayout() {
  const { isAuthenticated, logout } = useAuth();

  if (!isAuthenticated) return <Navigate to="/login" replace />;

  return (
    <div className="flex min-h-screen bg-zinc-950">
      <aside className="w-56 border-r border-zinc-800 p-4 flex flex-col">
        <h1 className="text-lg font-bold mb-8 px-2">Seedance API</h1>
        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors",
                  isActive
                    ? "bg-zinc-800 text-zinc-50"
                    : "text-zinc-400 hover:text-zinc-50 hover:bg-zinc-800/50"
                )
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <Button
          variant="ghost"
          className="justify-start gap-3 text-zinc-400 hover:text-zinc-50"
          onClick={logout}
        >
          <LogOut className="h-4 w-4" />
          Logout
        </Button>
      </aside>
      <main className="flex-1 p-8">
        <Outlet />
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Update web/src/App.tsx**

```tsx
import { Routes, Route, Navigate } from "react-router-dom";
import { useAuth } from "@/hooks/use-auth";
import AppLayout from "@/layouts/AppLayout";
import Login from "@/pages/Login";
import Dashboard from "@/pages/Dashboard";
import Tasks from "@/pages/Tasks";
import Accounts from "@/pages/Accounts";
import ApiKeys from "@/pages/ApiKeys";

export default function App() {
  const { isAuthenticated } = useAuth();

  return (
    <Routes>
      <Route
        path="/login"
        element={isAuthenticated ? <Navigate to="/dashboard" /> : <Login />}
      />
      <Route element={<AppLayout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/tasks" element={<Tasks />} />
        <Route path="/accounts" element={<Accounts />} />
        <Route path="/api-keys" element={<ApiKeys />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" />} />
    </Routes>
  );
}
```

Note: Dashboard, Tasks, Accounts, ApiKeys pages don't exist yet — create placeholder files to avoid import errors:

- [ ] **Step 3: Create placeholder pages**

Create each of these with a simple placeholder:

`web/src/pages/Dashboard.tsx`:
```tsx
export default function Dashboard() {
  return <h1 className="text-2xl font-bold">Overview</h1>;
}
```

`web/src/pages/Tasks.tsx`:
```tsx
export default function Tasks() {
  return <h1 className="text-2xl font-bold">Tasks</h1>;
}
```

`web/src/pages/Accounts.tsx`:
```tsx
export default function Accounts() {
  return <h1 className="text-2xl font-bold">Accounts</h1>;
}
```

`web/src/pages/ApiKeys.tsx`:
```tsx
export default function ApiKeys() {
  return <h1 className="text-2xl font-bold">API Keys</h1>;
}
```

- [ ] **Step 4: Verify build**

Run: `cd /Users/yingwei/seedance-api/web && npm run build`
Expected: Build succeeds.

- [ ] **Step 5: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/src/layouts/ web/src/App.tsx web/src/pages/
git commit -m "feat: add AppLayout with sidebar navigation and routing"
```

---

### Task 7: Backend — Stats + Tasks Endpoints

**Files:**
- Modify: `app/storage/task_store.py` — add `list_all` method
- Modify: `app/api/admin.py` — add `/admin/stats` and `/admin/tasks`
- Create: `tests/test_admin_stats.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_admin_stats.py
import pytest
from fastapi.testclient import TestClient
from fakeredis import FakeAsyncRedis

from app.main import create_app
from app.storage.task_store import TaskStore
from app.storage.account_store import AccountStore
from app.storage.api_key_store import ApiKeyStore
from app.auth.api_key import create_api_key_dependency
from app.api import generations, admin
from app.config import settings


@pytest.fixture
def setup(fake_redis):
    app = create_app(redis=fake_redis)
    ts = TaskStore(fake_redis)
    acs = AccountStore(fake_redis)
    aks = ApiKeyStore(fake_redis)
    verify = create_api_key_dependency(aks)

    generations._task_store = ts
    generations._account_store = acs
    generations._verify_api_key = verify
    generations._submit_task = None

    admin._account_store = acs
    admin._api_key_store = aks
    admin._task_store = ts
    admin._verify_api_key = verify

    return {
        "client": TestClient(app),
        "headers": {"Authorization": f"Bearer {settings.admin_api_key}"},
        "redis": fake_redis,
        "task_store": ts,
        "account_store": acs,
    }


class TestAdminStats:
    async def test_stats_empty(self, setup):
        resp = setup["client"].get("/api/v1/admin/stats", headers=setup["headers"])
        assert resp.status_code == 200
        data = resp.json()
        assert data["accounts"]["total"] == 0
        assert data["tasks"]["pending"] == 0

    async def test_stats_with_data(self, setup):
        acs = setup["account_store"]
        ts = setup["task_store"]

        await acs.add(name="Acc1", cookies="c1")
        acc2 = await acs.add(name="Acc2", cookies="c2")
        await acs.update_status(acc2, "unhealthy")

        tid1 = await ts.create(
            model="seedance-2.0", mode="universal", prompt="t1",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.create(
            model="seedance-2.0", mode="universal", prompt="t2",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_2",
        )
        await ts.update(tid1, status="completed", video_url="https://example.com/v.mp4")

        resp = setup["client"].get("/api/v1/admin/stats", headers=setup["headers"])
        data = resp.json()
        assert data["accounts"]["total"] == 2
        assert data["accounts"]["healthy"] == 1
        assert data["accounts"]["unhealthy"] == 1
        assert data["tasks"]["completed"] == 1
        assert data["tasks"]["pending"] == 1


class TestAdminTasks:
    async def test_list_all_tasks(self, setup):
        ts = setup["task_store"]
        await ts.create(
            model="seedance-2.0", mode="universal", prompt="task from key1",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.create(
            model="seedance-2.0-fast", mode="universal", prompt="task from key2",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_2",
        )

        resp = setup["client"].get("/api/v1/admin/tasks", headers=setup["headers"])
        assert resp.status_code == 200
        tasks = resp.json()
        assert len(tasks) == 2

    async def test_list_tasks_filter_status(self, setup):
        ts = setup["task_store"]
        tid = await ts.create(
            model="seedance-2.0", mode="universal", prompt="t",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.create(
            model="seedance-2.0", mode="universal", prompt="t2",
            aspect_ratio="16:9", duration=5,
            reference_images=["https://example.com/img.png"],
            api_key_id="key_1",
        )
        await ts.update(tid, status="completed", video_url="https://example.com/v.mp4")

        resp = setup["client"].get(
            "/api/v1/admin/tasks?status=completed", headers=setup["headers"]
        )
        tasks = resp.json()
        assert len(tasks) == 1
        assert tasks[0]["status"] == "completed"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/yingwei/seedance-api && source .venv/bin/activate && pytest tests/test_admin_stats.py -v`
Expected: FAIL

- [ ] **Step 3: Add list_all to TaskStore**

Add to `app/storage/task_store.py`:

```python
    async def list_all(
        self,
        limit: int = 50,
        offset: int = 0,
        status: str | None = None,
    ) -> list[dict]:
        """List all tasks across all API keys."""
        # Scan all tasks_by_key:* lists
        cursor = 0
        all_task_ids = []
        while True:
            cursor, keys = await self._r.scan(cursor, match="tasks_by_key:*", count=100)
            for key in keys:
                ids = await self._r.lrange(key, 0, -1)
                all_task_ids.extend(ids)
            if cursor == 0:
                break

        tasks = []
        for tid in all_task_ids:
            task = await self.get(tid)
            if task is None:
                continue
            if status and task["status"] != status:
                continue
            tasks.append(task)

        # Sort by created_at descending
        tasks.sort(key=lambda t: t.get("created_at", ""), reverse=True)
        return tasks[offset : offset + limit]
```

- [ ] **Step 4: Add stats and tasks endpoints to admin.py**

Add to `app/api/admin.py`:

```python
_task_store = None  # Add this at the top with other module-level vars
```

Add these endpoints:

```python
@router.get("/stats")
async def get_stats(key_data: dict = Depends(_auth_dep)):
    await _require_admin(key_data)

    accounts = await _account_store.list()
    acc_stats = {"total": 0, "healthy": 0, "unhealthy": 0, "low_credits": 0}
    total_credits = 0
    for acc in accounts:
        acc_stats["total"] += 1
        status = acc.get("status", "healthy")
        if status in acc_stats:
            acc_stats[status] += 1
        credits = acc.get("credits_remaining", "")
        if credits and credits.isdigit():
            total_credits += int(credits)

    all_tasks = await _task_store.list_all(limit=10000)
    task_stats = {"pending": 0, "processing": 0, "completed": 0, "failed": 0}
    for task in all_tasks:
        status = task.get("status", "pending")
        if status in task_stats:
            task_stats[status] += 1

    return {
        "accounts": acc_stats,
        "credits": {"total": total_credits},
        "tasks": task_stats,
    }


@router.get("/tasks")
async def list_all_tasks(
    limit: int = 50,
    offset: int = 0,
    status: str = None,
    key_data: dict = Depends(_auth_dep),
):
    await _require_admin(key_data)
    return await _task_store.list_all(limit=limit, offset=offset, status=status)
```

- [ ] **Step 5: Wire _task_store in app/main.py**

In the `startup` event, add:
```python
admin._task_store = state["task_store"]
```

- [ ] **Step 6: Run tests**

Run: `cd /Users/yingwei/seedance-api && source .venv/bin/activate && pytest tests/test_admin_stats.py -v`
Expected: All 4 tests PASS.

Run full suite: `pytest tests/ -v --tb=short`
Expected: All tests PASS.

- [ ] **Step 7: Commit**

```bash
cd /Users/yingwei/seedance-api
git add app/storage/task_store.py app/api/admin.py app/main.py tests/test_admin_stats.py
git commit -m "feat: add /admin/stats and /admin/tasks endpoints"
```

---

### Task 8: Dashboard Overview Page

**Files:**
- Modify: `web/src/pages/Dashboard.tsx`

- [ ] **Step 1: Implement Dashboard.tsx**

```tsx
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

  if (loading || !data) {
    return <div className="text-zinc-400">Loading...</div>;
  }

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">Overview</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Accounts"
          value={data.accounts.total}
          description={`${data.accounts.healthy} healthy, ${data.accounts.unhealthy} unhealthy`}
          icon={Users}
        />
        <StatCard
          title="Total Credits"
          value={data.credits.total}
          icon={Coins}
        />
        <StatCard
          title="Tasks"
          value={data.tasks.pending + data.tasks.processing}
          description={`${data.tasks.pending} pending, ${data.tasks.processing} processing`}
          icon={Video}
        />
        <StatCard
          title="Completed / Failed"
          value={`${data.tasks.completed} / ${data.tasks.failed}`}
          icon={AlertCircle}
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Verify build**

Run: `cd /Users/yingwei/seedance-api/web && npm run build`

- [ ] **Step 3: Commit**

```bash
cd /Users/yingwei/seedance-api
git add web/src/pages/Dashboard.tsx
git commit -m "feat: implement Dashboard overview page with stat cards"
```

---

### Task 9: Tasks Page

**Files:**
- Modify: `web/src/pages/Tasks.tsx`

- [ ] **Step 1: Implement Tasks.tsx**

```tsx
import { useCallback, useState } from "react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { StatusBadge } from "@/components/StatusBadge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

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
  error_message?: string;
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

      {loading ? (
        <div className="text-zinc-400">Loading...</div>
      ) : (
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
                  <TableCell className="max-w-[200px] truncate">
                    {task.prompt}
                  </TableCell>
                  <TableCell className="text-xs">{task.model}</TableCell>
                  <TableCell>
                    <StatusBadge status={task.status} />
                  </TableCell>
                  <TableCell>{task.duration}s</TableCell>
                  <TableCell className="text-xs text-zinc-400">
                    {new Date(task.created_at).toLocaleString()}
                  </TableCell>
                  <TableCell>
                    {task.video_url ? (
                      <a
                        href={task.video_url}
                        target="_blank"
                        rel="noopener"
                        className="text-blue-400 hover:underline text-xs"
                      >
                        View
                      </a>
                    ) : task.error_code ? (
                      <span className="text-xs text-red-400">{task.error_code}</span>
                    ) : (
                      "—"
                    )}
                  </TableCell>
                </TableRow>
              ))}
              {tasks?.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7} className="text-center text-zinc-500 py-8">
                    No tasks found
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Verify build and commit**

```bash
cd /Users/yingwei/seedance-api/web && npm run build
cd /Users/yingwei/seedance-api
git add web/src/pages/Tasks.tsx
git commit -m "feat: implement Tasks page with status filter and auto-refresh"
```

---

### Task 10: Accounts Page

**Files:**
- Modify: `web/src/pages/Accounts.tsx`

- [ ] **Step 1: Implement Accounts.tsx**

```tsx
import { useCallback, useState } from "react";
import { Plus, Trash2, RefreshCw, Edit } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { StatusBadge } from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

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
    await apiFetch("/admin/accounts", {
      method: "POST",
      body: JSON.stringify({ name: addName, cookies: addCookies }),
    });
    setAddOpen(false);
    setAddName("");
    setAddCookies("");
    refresh();
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this account?")) return;
    await apiFetch(`/admin/accounts/${id}`, { method: "DELETE" });
    refresh();
  };

  const handleUpdateCookies = async () => {
    await apiFetch(`/admin/accounts/${cookieId}/cookies`, {
      method: "POST",
      body: JSON.stringify({ cookies: cookieValue }),
    });
    setCookieOpen(false);
    setCookieValue("");
    refresh();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Accounts</h1>
        <Dialog open={addOpen} onOpenChange={setAddOpen}>
          <DialogTrigger asChild>
            <Button size="sm">
              <Plus className="h-4 w-4 mr-2" />
              Add Account
            </Button>
          </DialogTrigger>
          <DialogContent className="bg-zinc-900 border-zinc-800">
            <DialogHeader>
              <DialogTitle>Add Jimeng Account</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div>
                <Label>Name</Label>
                <Input
                  value={addName}
                  onChange={(e) => setAddName(e.target.value)}
                  placeholder="Account name"
                  className="bg-zinc-800 border-zinc-700"
                />
              </div>
              <div>
                <Label>Cookies</Label>
                <Textarea
                  value={addCookies}
                  onChange={(e) => setAddCookies(e.target.value)}
                  placeholder="Paste cookies from browser DevTools"
                  rows={4}
                  className="bg-zinc-800 border-zinc-700 font-mono text-xs"
                />
              </div>
              <Button onClick={handleAdd} disabled={!addName || !addCookies}>
                Add Account
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      <Dialog open={cookieOpen} onOpenChange={setCookieOpen}>
        <DialogContent className="bg-zinc-900 border-zinc-800">
          <DialogHeader>
            <DialogTitle>Update Cookies</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <Textarea
              value={cookieValue}
              onChange={(e) => setCookieValue(e.target.value)}
              placeholder="Paste new cookies"
              rows={4}
              className="bg-zinc-800 border-zinc-700 font-mono text-xs"
            />
            <Button onClick={handleUpdateCookies} disabled={!cookieValue}>
              Update
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {loading ? (
        <div className="text-zinc-400">Loading...</div>
      ) : (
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
                  <TableCell>
                    <StatusBadge status={acc.status} />
                  </TableCell>
                  <TableCell className="font-mono">
                    {acc.credits_remaining || "—"}
                  </TableCell>
                  <TableCell className="text-xs text-zinc-400">
                    {acc.last_health_check
                      ? new Date(acc.last_health_check).toLocaleString()
                      : "—"}
                  </TableCell>
                  <TableCell>
                    <div className="flex gap-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setCookieId(acc.id);
                          setCookieOpen(true);
                        }}
                      >
                        <Edit className="h-3 w-3" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDelete(acc.id)}
                      >
                        <Trash2 className="h-3 w-3 text-red-400" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
              {accounts?.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-zinc-500 py-8">
                    No accounts. Add one to get started.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Verify build and commit**

```bash
cd /Users/yingwei/seedance-api/web && npm run build
cd /Users/yingwei/seedance-api
git add web/src/pages/Accounts.tsx
git commit -m "feat: implement Accounts page with add/delete/update cookies"
```

---

### Task 11: API Keys Page

**Files:**
- Modify: `web/src/pages/ApiKeys.tsx`

- [ ] **Step 1: Implement ApiKeys.tsx**

```tsx
import { useCallback, useState } from "react";
import { Plus, Trash2, Copy, Check } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { usePolling } from "@/hooks/use-polling";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

interface ApiKeyItem {
  id: string;
  name: string;
  key: string;
  created_at: string;
}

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
    const result = await apiFetch<ApiKeyItem>("/admin/api-keys", {
      method: "POST",
      body: JSON.stringify({ name }),
    });
    setNewKey(result.key);
    setName("");
    refresh();
  };

  const handleRevoke = async (id: string) => {
    if (!confirm("Revoke this API key?")) return;
    await apiFetch(`/admin/api-keys/${id}`, { method: "DELETE" });
    refresh();
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(newKey);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">API Keys</h1>
        <Dialog
          open={createOpen}
          onOpenChange={(open) => {
            setCreateOpen(open);
            if (!open) setNewKey("");
          }}
        >
          <DialogTrigger asChild>
            <Button size="sm">
              <Plus className="h-4 w-4 mr-2" />
              Create Key
            </Button>
          </DialogTrigger>
          <DialogContent className="bg-zinc-900 border-zinc-800">
            <DialogHeader>
              <DialogTitle>Create API Key</DialogTitle>
            </DialogHeader>
            {newKey ? (
              <div className="space-y-4">
                <p className="text-sm text-zinc-400">
                  Copy this key now. It won't be shown again.
                </p>
                <div className="flex gap-2">
                  <Input
                    value={newKey}
                    readOnly
                    className="bg-zinc-800 border-zinc-700 font-mono text-xs"
                  />
                  <Button variant="outline" size="sm" onClick={handleCopy}>
                    {copied ? (
                      <Check className="h-4 w-4" />
                    ) : (
                      <Copy className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div>
                  <Label>Name</Label>
                  <Input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. My App"
                    className="bg-zinc-800 border-zinc-700"
                  />
                </div>
                <Button onClick={handleCreate} disabled={!name}>
                  Create
                </Button>
              </div>
            )}
          </DialogContent>
        </Dialog>
      </div>

      {loading ? (
        <div className="text-zinc-400">Loading...</div>
      ) : (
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
                  <TableCell className="font-mono text-xs text-zinc-400">
                    {maskKey(k.key)}
                  </TableCell>
                  <TableCell className="text-xs text-zinc-400">
                    {k.created_at
                      ? new Date(k.created_at).toLocaleString()
                      : "—"}
                  </TableCell>
                  <TableCell>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleRevoke(k.id)}
                    >
                      <Trash2 className="h-3 w-3 text-red-400" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {keys?.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4} className="text-center text-zinc-500 py-8">
                    No API keys. Create one to get started.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Verify build and commit**

```bash
cd /Users/yingwei/seedance-api/web && npm run build
cd /Users/yingwei/seedance-api
git add web/src/pages/ApiKeys.tsx
git commit -m "feat: implement API Keys page with create/revoke"
```

---

### Task 12: FastAPI Static File Serving

**Files:**
- Modify: `app/main.py`

- [ ] **Step 1: Add static file serving to app/main.py**

Add these imports at the top:
```python
import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
```

After `app.include_router(router)`, add:

```python
    # Serve frontend static files (if built)
    static_dir = os.path.join(os.path.dirname(__file__), "..", "web", "dist")
    if os.path.isdir(static_dir):
        assets_dir = os.path.join(static_dir, "assets")
        if os.path.isdir(assets_dir):
            app.mount("/assets", StaticFiles(directory=assets_dir), name="static")

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            file_path = os.path.join(static_dir, full_path)
            if os.path.isfile(file_path):
                return FileResponse(file_path)
            return FileResponse(os.path.join(static_dir, "index.html"))
```

- [ ] **Step 2: Verify it works**

Build the frontend and start the API:
```bash
cd /Users/yingwei/seedance-api/web && npm run build
cd /Users/yingwei/seedance-api && source .venv/bin/activate
uvicorn app.main:create_app --factory --port 8000
```

Open `http://localhost:8000` — should see the login page.

- [ ] **Step 3: Run tests to make sure nothing broke**

Run: `pytest tests/ -v --tb=short`
Expected: All tests PASS (SPA catch-all doesn't interfere with API routes).

- [ ] **Step 4: Commit**

```bash
cd /Users/yingwei/seedance-api
git add app/main.py
git commit -m "feat: serve React SPA from FastAPI with catch-all route"
```

---

### Task 13: Multi-stage Dockerfile

**Files:**
- Modify: `Dockerfile`
- Modify: `docker-compose.yml`

- [ ] **Step 1: Update Dockerfile**

```dockerfile
# Stage 1: Build frontend
FROM node:20-slim AS frontend
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Stage 2: Python runtime
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 \
    libpango-1.0-0 libasound2 libxshmfence1 \
    fonts-wqy-zenhei fonts-noto-cjk \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY . .
COPY --from=frontend /web/dist /app/web/dist

EXPOSE 8000

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Update docker-compose.yml**

```yaml
version: "3.8"

services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 3

  api:
    build: .
    ports:
      - "8000:8000"
    env_file: .env
    depends_on:
      redis:
        condition: service_healthy
    command: uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000

  worker:
    build: .
    env_file: .env
    depends_on:
      redis:
        condition: service_healthy
    command: supervisord -c supervisord.conf

  beat:
    build: .
    env_file: .env
    depends_on:
      redis:
        condition: service_healthy
    command: celery -A app.worker.celery_app beat --loglevel=info

volumes:
  redis_data:
```

- [ ] **Step 3: Commit**

```bash
cd /Users/yingwei/seedance-api
git add Dockerfile docker-compose.yml
git commit -m "feat: multi-stage Dockerfile with frontend build + Redis healthcheck"
```

---

### Task 14: Final Verification

- [ ] **Step 1: Build and run full stack**

```bash
cd /Users/yingwei/seedance-api/web && npm run build
cd /Users/yingwei/seedance-api && source .venv/bin/activate
pytest tests/ -v --tb=short
```
Expected: All tests pass.

- [ ] **Step 2: Manual smoke test**

Start the API:
```bash
uvicorn app.main:create_app --factory --port 8000
```

1. Open `http://localhost:8000` → should redirect to `/login`
2. Enter admin API key → should see dashboard
3. Click through all pages (Overview, Tasks, Accounts, API Keys)
4. Create an API key → verify it shows, copy works
5. Add an account → verify it appears in the table

- [ ] **Step 3: Commit any fixes**

```bash
git add -A && git commit -m "fix: address issues found during smoke test"
```
