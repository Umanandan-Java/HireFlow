import { useEffect, useState } from "react";
import { Link, Route, Routes } from "react-router-dom";
import { currentUser, hasToken, logout } from "./api/authApi";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";
import ProfilePage from "./pages/ProfilePage";
import TrackerPage from "./pages/TrackerPage";

export default function App() {
  const [authenticated, setAuthenticated] = useState(hasToken());
  const [username, setUsername] = useState("");

  useEffect(() => {
    if (!authenticated) return;
    currentUser()
      .then((data) => setUsername(data.username || "admin"))
      .catch(() => {
        logout();
        setAuthenticated(false);
      });
  }, [authenticated]);

  if (!authenticated) {
    return <LoginPage onSuccess={() => setAuthenticated(true)} />;
  }

  return (
    <div className="min-h-screen">
      <header className="bg-slate-900 text-white shadow">
        <nav className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
          <h1 className="mr-auto text-xl font-bold">HireFlow</h1>
          <Link to="/" className="rounded bg-slate-700 px-3 py-1 text-sm hover:bg-slate-600">
            Dashboard
          </Link>
          <Link to="/profile" className="rounded bg-slate-700 px-3 py-1 text-sm hover:bg-slate-600">
            Profile
          </Link>
          <Link to="/tracker" className="rounded bg-slate-700 px-3 py-1 text-sm hover:bg-slate-600">
            Tracker
          </Link>
          <span className="text-xs text-slate-200">{username}</span>
          <button
            onClick={() => {
              logout();
              setAuthenticated(false);
            }}
            className="rounded bg-red-600 px-3 py-1 text-sm hover:bg-red-500"
          >
            Logout
          </button>
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/tracker" element={<TrackerPage />} />
        </Routes>
      </main>
    </div>
  );
}
