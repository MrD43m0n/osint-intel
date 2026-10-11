import { CopResourcePage, alertsConfig, correlationGroupsConfig, recommendationsConfig, routeImpactsConfig } from "./CopResourcePage"

export function RouteImpactsPage() {
  return <CopResourcePage config={routeImpactsConfig} />
}

export function AlertsPage() {
  return <CopResourcePage config={alertsConfig} />
}

export function RecommendationsPage() {
  return <CopResourcePage config={recommendationsConfig} />
}

export function CorrelationGroupsPage() {
  return <CopResourcePage config={correlationGroupsConfig} />
}
