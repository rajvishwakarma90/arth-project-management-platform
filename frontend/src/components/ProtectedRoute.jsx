/*
 * Wraps pages that need a logged-in user.
 * Not logged in -> redirect to /login (and remember where they wanted to go).
 */
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Loader } from "./ui";

export default function ProtectedRoute() {
  const { isLoggedIn, checking } = useAuth();
  const location = useLocation();

  if (checking) return <Loader text="Checking your session..." />;
  if (!isLoggedIn) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <Outlet />; // render the requested page
}
