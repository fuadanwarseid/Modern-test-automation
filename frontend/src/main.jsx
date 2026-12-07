import { useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { QueryClient, QueryClientProvider, useQueryClient } from "@tanstack/react-query";
import { useProjects } from "./api/projects.js";
import { AuthProvider, useAuth } from "./context/AuthContext.jsx";
import ProjectDetail from "./pages/ProjectDetail.jsx";
import Materials from "./pages/Materials.jsx";
import Expenses from "./pages/Expenses.jsx";
import Spinner from "./components/ui/Spinner.jsx";
import { errorMessage } from "./lib/apiClient.js";
import "./index.css";

function Login() {
  const { user, signIn } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;

  async function submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      await signIn(fields.get("email"), fields.get("password"));
      navigate("/dashboard");
    } catch (failure) {
      setError(errorMessage(failure, "Sign-in failed. Check the synthetic fixture credentials."));
      setPending(false);
    }
  }

  return (
    <form className="card mx-auto max-w-md space-y-4" onSubmit={submit}>
      <h1>Sign in</h1>
      <p>Use a synthetic worksite account from the fixture seed command.</p>
      <label className="block">Email<input className="input" name="email" type="email" required /></label>
      <label className="block">Password<input className="input" name="password" type="password" required /></label>
      {error && <p role="alert" className="text-rose-700">{error}</p>}
      <button className="btn-primary" type="submit" disabled={pending}>Sign in</button>
    </form>
  );
}

function Dashboard() {
  const { data, isLoading, isError } = useProjects();
  return (
    <section className="card space-y-4">
      <h1>Site progress</h1>
      {isLoading && <Spinner />}
      {isError && <p role="alert">The project list could not be loaded.</p>}
      {data && !data.results.length && <p>No synthetic projects are shared with this account.</p>}
      <ul className="space-y-2">
        {data?.results.map((project) => (
          <li key={project.id}>
            <Link className="font-semibold text-brand underline" to={`/projects/${project.id}?tab=progress`}>{project.name}</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Workspace() {
  const { user, loading, signOut } = useAuth();
  const cache = useQueryClient();
  if (loading) return <main><Spinner /></main>;
  return (
    <>
      <header className="shell-header">
        <Link to="/dashboard" className="font-semibold">WCPMS · Test Automation</Link>
        {user && (
          <nav aria-label="Workflows" className="flex flex-wrap items-center gap-4">
            <Link to="/dashboard">Site progress</Link>
            <Link to="/materials">Materials</Link>
            <Link to="/expenses">Expenses</Link>
            <button className="btn-ghost" onClick={() => { cache.clear(); signOut(); }}>Sign out</button>
          </nav>
        )}
      </header>
      <main className="mx-auto max-w-6xl p-4 sm:p-8">
        {user ? (
          <Routes>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/projects/:id" element={<ProjectDetail />} />
            <Route path="/materials" element={<Materials />} />
            <Route path="/expenses" element={<Expenses />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        ) : (
          <Routes><Route path="/login" element={<Login />} /><Route path="*" element={<Navigate to="/login" replace />} /></Routes>
        )}
      </main>
    </>
  );
}

const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
createRoot(document.getElementById("root")).render(
  <QueryClientProvider client={client}>
    <BrowserRouter><AuthProvider><Workspace /></AuthProvider></BrowserRouter>
  </QueryClientProvider>,
);
