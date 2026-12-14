import { Navigate, Route, Routes } from "react-router-dom";
import { Spinner } from "./components/ui";
import { useAuth } from "./hooks/useAuth";
import Layout from "./layouts/Layout";
import Assistant from "./pages/Assistant";
import Dashboard from "./pages/Dashboard";
import Documents from "./pages/Documents";
import Evaluation from "./pages/Evaluation";
import Login from "./pages/Login";
import SearchExplorer from "./pages/SearchExplorer";
import Settings from "./pages/Settings";

export default function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spinner label="Atlas Knowledge AI — chargement…" />
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/dashboard" replace /> : <Login />} />
      <Route element={user ? <Layout /> : <Navigate to="/login" replace />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/documents" element={<Documents />} />
        <Route path="/assistant" element={<Assistant />} />
        <Route path="/search" element={<SearchExplorer />} />
        <Route path="/evaluation" element={<Evaluation />} />
        <Route path="/settings" element={<Settings />} />
        <Route index element={<Navigate to="/dashboard" replace />} />
      </Route>
      <Route path="*" element={<Navigate to={user ? "/dashboard" : "/login"} replace />} />
    </Routes>
  );
}
