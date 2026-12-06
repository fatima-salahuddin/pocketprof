import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import type { ReactElement } from "react";
import { Spinner } from "./components/ui";
import { AuthProvider, homeFor, useAuth } from "./lib/auth";
import type { Role } from "./lib/types";
import Admin from "./pages/Admin";
import Chat from "./pages/Chat";
import Login from "./pages/Login";
import ContentMix from "./pages/ContentMix";
import Notes from "./pages/Notes";
import Practice from "./pages/Practice";
import StudentCourses from "./pages/StudentCourses";
import TeacherCourse from "./pages/TeacherCourse";
import TeacherHome from "./pages/TeacherHome";
import TeacherStyle from "./pages/TeacherStyle";
// The two brand fonts ship with the app, so it looks the same with no internet connection.
import "@fontsource-variable/bricolage-grotesque/opsz.css";
import "@fontsource-variable/figtree/wght.css";
import "@fontsource-variable/figtree/wght-italic.css";
import "./styles.css";

/** Screens are only navigation: every API call they make is authorised again on the server (SDS 7.2). */
function Guard({ roles, children }: { roles: Role[]; children: ReactElement }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return <main className="page"><Spinner /></main>;
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname + loc.search }} />;
  if (!roles.includes(user.role)) return <Navigate to={homeFor(user)} replace />;
  return children;
}

function Home() {
  const { user, ready } = useAuth();
  if (!ready) return <main className="page"><Spinner /></main>;
  return <Navigate to={user ? homeFor(user) : "/login"} replace />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/courses" element={<Guard roles={["student"]}><StudentCourses /></Guard>} />
          <Route path="/courses/:courseId" element={<Guard roles={["student", "teacher", "admin"]}><Chat /></Guard>} />
          <Route path="/courses/:courseId/notes" element={<Guard roles={["student", "teacher", "admin"]}><Notes /></Guard>} />
          <Route path="/courses/:courseId/mix" element={<Guard roles={["student", "teacher", "admin"]}><ContentMix /></Guard>} />
          <Route path="/courses/:courseId/practice" element={<Guard roles={["student"]}><Practice /></Guard>} />
          <Route path="/teacher" element={<Guard roles={["teacher"]}><TeacherHome /></Guard>} />
          <Route path="/teacher/style" element={<Guard roles={["teacher"]}><TeacherStyle /></Guard>} />
          <Route path="/teacher/courses/:courseId" element={<Guard roles={["teacher", "admin"]}><TeacherCourse /></Guard>} />
          <Route path="/admin" element={<Guard roles={["admin"]}><Admin /></Guard>} />
          <Route path="*" element={<Home />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  </StrictMode>,
);
