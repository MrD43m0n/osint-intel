import { lazy, Suspense } from "react"
import { Routes, Route, Navigate } from "react-router-dom"
import { Sidebar } from "./components/sidebar/Sidebar"
import { Header } from "./components/header/Header"
import { ProtectedRoute } from "./components/ProtectedRoute"
import { ErrorBoundary } from "./components/ui/ErrorBoundary"
import { LoadingSpinner } from "./components/ui/LoadingSpinner"
import { ForbiddenToast } from "./components/ui/ForbiddenToast"

const CopPage = lazy(() => import("./components/pages/CopPage").then((m) => ({ default: m.CopPage })))
const RiskAnalyticsPage = lazy(() => import("./pages/RiskAnalyticsPage").then((m) => ({ default: m.RiskAnalyticsPage })))
const SitrepPage = lazy(() => import("./pages/SitrepPage").then((m) => ({ default: m.SitrepPage })))
const ResourcesPage = lazy(() => import("./pages/ResourcesPage").then((m) => ({ default: m.ResourcesPage })))
const TasksPage = lazy(() => import("./pages/TasksPage").then((m) => ({ default: m.TasksPage })))
const RouteImpactsPage = lazy(() => import("./pages/CopResourcePages").then((m) => ({ default: m.RouteImpactsPage })))
const AlertsPage = lazy(() => import("./pages/CopResourcePages").then((m) => ({ default: m.AlertsPage })))
const RecommendationsPage = lazy(() => import("./pages/CopResourcePages").then((m) => ({ default: m.RecommendationsPage })))
const CorrelationGroupsPage = lazy(() => import("./pages/CopResourcePages").then((m) => ({ default: m.CorrelationGroupsPage })))
const DelitoUnificadoPage = lazy(() => import("./components/pages/DelitoUnificadoPage").then((m) => ({ default: m.DelitoUnificadoPage })))
const BomberosPage = lazy(() => import("./components/pages/BomberosPage").then((m) => ({ default: m.BomberosPage })))
const SutranPage = lazy(() => import("./components/pages/SutranPage").then((m) => ({ default: m.SutranPage })))
const SismosCnatUnificadoPage = lazy(() => import("./components/pages/SismosCnatUnificadoPage").then((m) => ({ default: m.SismosCnatUnificadoPage })))
const NoticiasPage = lazy(() => import("./components/pages/NoticiasPage").then((m) => ({ default: m.NoticiasPage })))
const MilitaresPage = lazy(() => import("./components/pages/MilitaresPage").then((m) => ({ default: m.MilitaresPage })))
const ConfigPage = lazy(() => import("./components/pages/ConfigPage").then((m) => ({ default: m.ConfigPage })))
const UsersPage = lazy(() => import("./components/pages/UsersPage").then((m) => ({ default: m.UsersPage })))
const AuditPage = lazy(() => import("./components/pages/AuditPage").then((m) => ({ default: m.AuditPage })))
const ProfilePage = lazy(() => import("./components/pages/ProfilePage").then((m) => ({ default: m.ProfilePage })))

function PageLoader() {
  return <LoadingSpinner message="Cargando..." className="min-h-[50vh]" />
}

export default function App() {
  return (
    <ProtectedRoute>
      <div className="flex min-h-screen bg-bg-primary">
        <ForbiddenToast />
        <Sidebar />
        <div className="flex-1 flex flex-col min-w-0">
          <Header />
          <main className="flex-1 p-4 overflow-y-auto">
            <ErrorBoundary>
              <Suspense fallback={<PageLoader />}>
                <Routes>
                  <Route path="/" element={<Navigate to="/mapadelito" replace />} />
                  <Route path="/cop" element={<CopPage />} />
                  <Route path="/risk" element={<RiskAnalyticsPage />} />
                  <Route path="/sitrep" element={<SitrepPage />} />
                  <Route path="/resources" element={<ResourcesPage />} />
                  <Route path="/tasks" element={<TasksPage />} />
                  <Route path="/route-impacts" element={<RouteImpactsPage />} />
                  <Route path="/alerts" element={<AlertsPage />} />
                  <Route path="/recommendations" element={<RecommendationsPage />} />
                  <Route path="/correlation-groups" element={<CorrelationGroupsPage />} />
                  <Route path="/mapadelito" element={<DelitoUnificadoPage />} />
                  <Route path="/bomberos" element={<BomberosPage />} />
                  <Route path="/sutran" element={<SutranPage />} />
                  <Route path="/sismos" element={<SismosCnatUnificadoPage />} />
                  <Route path="/noticias" element={<NoticiasPage />} />
                  <Route path="/militares" element={<MilitaresPage />} />
                  <Route path="/config" element={<ConfigPage />} />
                  <Route path="/users" element={<UsersPage />} />
                  <Route path="/audit" element={<AuditPage />} />
                  <Route path="/profile" element={<ProfilePage />} />
                  <Route path="*" element={<Navigate to="/mapadelito" replace />} />
                </Routes>
              </Suspense>
            </ErrorBoundary>
          </main>
        </div>
      </div>
    </ProtectedRoute>
  )
}
