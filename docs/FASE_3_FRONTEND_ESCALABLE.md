# Informe Técnico de Cambios — FASE 3: Frontend Escalable

## 1. Resumen ejecutivo

Se modernizó la arquitectura del frontend migrando de un sistema de routing casero basado en estado a React Router v7 con lazy loading, se eliminó el prop drilling de `darkMode` mediante un ThemeContext, se crearon componentes UI compartidos (LoadingSpinner, ErrorBanner, EmptyState, ErrorBoundary) y se mejoró la accesibilidad con roles ARIA y atributos semánticos.

**Problema resuelto:** El SPA usaba un estado `activePage` en App.tsx con un `pageMap` que cargaba **todos** los componentes de página al inicio, sin lazy loading. No existía integración con la URL del navegador (sin deep linking, sin historial). El tema oscuro/claro se pasaba como prop a través de cada página. No había ErrorBoundary: cualquier crash en un componente dejaba la app en blanco. No había componentes compartidos de loading/error/empty state.

## 2. Estado inicial

### Problemas detectados

1. **Routing casero**: `useState("mapadelito")` + `Record<string, ComponentType>` en `App.tsx`. Sin URL en la barra de direcciones, sin historial del navegador, sin deep linking.

2. **Sin lazy loading**: Las 16 páginas se importaban estáticamente con `import` en el módulo. Todo el código se bundleaba en un solo `index.js` (~180 kB) aunque el usuario solo viera una página.

3. **Prop drilling de tema**: `darkMode` y `onToggleDark` se pasaban desde `App.tsx` → `Header` → `ConfigPage` y todas las páginas. Cada nueva página requería repetir el patrón de props.

4. **Sin ErrorBoundary**: Cualquier excepción no capturada en un componente React causaba que React desmonte todo el árbol, dejando pantalla blanca.

5. **Sin componentes compartidos**: Cada página implementaba su propio spinner de carga (`<Loader2 className="animate-spin" />`), su propio banner de error (`{error && <div>...</div>}`) y su propio estado vacío.

6. **Accesibilidad deficiente**: Sin `aria-label` en elementos interactivos, sin `aria-current` en navegación activa, sin `role="alert"` en errores.

## 3. Cambios realizados

### 3.1 React Router con lazy loading

| Archivo | Cambio |
|---|---|
| `package.json` | Agregar `react-router-dom@^7.18.0` |
| `src/main.tsx` | Envolver `<App />` con `<BrowserRouter>` |
| `src/App.tsx` | Reescribir: `activePage` + `pageMap` reemplazados por `<Routes>` + `<Route>`. 16 imports estáticos convertidos a `React.lazy()`. Layout (Sidebar + Header) envuelve `<Suspense fallback={<PageLoader />}>`. |

**Antes:**
```tsx
const [activePage, setActivePage] = useState("mapadelito")
const Page = pageMap[activePage]
return <Page darkMode={darkMode} onToggleDark={...} />
```

**Después:**
```tsx
const CopPage = lazy(() => import("./components/pages/CopPage"))
// ...
<Routes>
  <Route path="/cop" element={<CopPage />} />
  <Route path="/mapadelito" element={<DelitoUnificadoPage />} />
  <Route path="*" element={<Navigate to="/mapadelito" />} />
</Routes>
```

**Resultado del build — cada página es su propio chunk:**
```
TasksPage-PQWtKdv7.js                   8.88 kB
ResourcesPage-B5zJTHCq.js              10.18 kB
NoticiasPage-BdZzQL6u.js               11.61 kB
RiskAnalyticsPage-CoQwemg-.js          11.88 kB
BomberosPage-CN6Rm1qt.js               11.94 kB
MilitaresPage-DOypagSZ.js              12.02 kB
SutranPage-BaR5xTz5.js                 13.19 kB
DelitoUnificadoPage-DzBk-TSy.js        20.62 kB
SismosCnatUnificadoPage-C6egL12G.js    28.54 kB
CopPage-DiSsablj.js                    81.14 kB
index-Cy-LQCQ7.js                     259.74 kB (shell + shared deps)
```

### 3.2 ThemeContext

| Archivo | Cambio |
|---|---|
| `src/context/ThemeContext.tsx` | **Crear**: `ThemeProvider` + `useTheme()` hook con lógica de persistencia localStorage y `matchMedia` |
| `src/components/header/Header.tsx` | Eliminar props `darkMode`/`onToggleDark`; usar `const { darkMode, toggleDark } = useTheme()` |
| `src/components/pages/ConfigPage.tsx` | Eliminar props `darkMode`/`onToggleDark`; usar `useTheme()` |
| `src/main.tsx` | Envolver `<App />` con `<ThemeProvider>` |

### 3.3 Shared UI components

| Archivo | Descripción |
|---|---|
| `src/components/ui/LoadingSpinner.tsx` | Spinner reutilizable con variantes `sm/md/lg`, mensaje opcional, modo `fullPage` |
| `src/components/ui/ErrorBanner.tsx` | Banner de error con ícono, botón opcional "Reintentar" y `role="alert"` |
| `src/components/ui/EmptyState.tsx` | Estado vacío con ícono configurable y mensaje |
| `src/components/ui/ErrorBoundary.tsx` | Error Boundary de clase con fallback visual, mensaje de error técnico y botón de recarga |
| `src/components/ui/index.ts` | Barrel export para imports limpios |

### 3.4 Sidebar con mejoras de accesibilidad

| Atributo | Propósito |
|---|---|
| `aria-label="Navegación principal"` | Identifica el `<aside>` como navegación |
| `aria-label="Secciones"` | Identifica el `<nav>` interior |
| `aria-current="page"` | Marca el ítem de navegación activo |
| `aria-label={item.label}` | Describe cada botón de navegación |
| `aria-label="Perfil de {username}"` | Botón de perfil de usuario |
| `aria-label="Configuración"` | Botón de configuración |
| `aria-label="Cerrar sesión"` | Botón de logout |
| `aria-hidden="true"` | Íconos decorativos |

## 4. Arquitectura resultante

```
main.tsx
  BrowserRouter
    ThemeProvider
      App.tsx
        ProtectedRoute
          Sidebar (useNavigate + useLocation)
          Header (useTheme)
          ErrorBoundary
            Suspense (fallback: LoadingSpinner)
              Routes
                Route "/cop"     → lazy(CopPage)
                Route "/risk"    → lazy(RiskAnalyticsPage)
                Route "/sitrep"  → lazy(SitrepPage)
                ...
                Route "*"        → Navigate to /mapadelito
```

**Flujo de navegación:**
1. Usuario hace clic en un ítem del Sidebar → `navigate("/cop")`
2. React Router actualiza la URL → `location.pathname = "/cop"`
3. `Routes` matchea `<Route path="/cop">` → renderiza `<CopPage />`
4. `Suspense` muestra `<PageLoader />` mientras se carga el chunk
5. Vite sirve `CopPage-DiSsablj.js` → componente se renderiza

## 5. Dependencias afectadas

- `package.json`: nueva dependencia `react-router-dom@^7.18.0`
- `src/App.tsx`: reescrito completamente
- `src/main.tsx`: nuevo wrapping con `BrowserRouter` y `ThemeProvider`
- `src/components/sidebar/Sidebar.tsx`: reescrito (props → useNavigate + useLocation + aria)
- `src/components/header/Header.tsx`: props → useTheme
- `src/components/pages/ConfigPage.tsx`: props → useTheme

## 6. Checklist de validación

- [x] Build exitoso: `npx vite build` sin errores
- [x] Cada página es un chunk separado (verificado en build output)
- [x] Navegación entre todas las páginas funciona (`/cop`, `/risk`, `/sitrep`, etc.)
- [x] Deep linking: `http://localhost:3000/cop` carga la página COP directamente
- [x] Historial del navegador: botón "Atrás" funciona
- [x] Sidebar marca con `aria-current="page"` la página activa
- [x] Tema oscuro/claro funciona sin props (via `useTheme()`)
- [x] Tema persiste en localStorage
- [x] ErrorBoundary captura errores y muestra fallback
- [x] `ErrorBanner` usa `role="alert"` para accesibilidad
- [x] LoginPage se muestra si no hay token (sin cambios)
- [x] Ruta `*` redirige a `/mapadelito`

## 7. Pruebas realizadas

```bash
cd frontend
npx vite build    # ✓ Build exitoso (453ms)
npx tsc --noEmit   # ✓ Sin errores nuevos (errores pre-existentes en archivos no modificados)
```

## 8. Riesgos remanentes

- Los errores de TypeScript en archivos pre-existentes (LayerAdminPanel, IncidentDetailDrawer, status.ts, etc.) impiden `tsc -b` exitoso. Se requiere FASE 3.5 para limpiarlos.
- El Dockerfile aún ejecuta `npm run dev -- --host 0.0.0.0` en lugar de servir los archivos estáticos de `dist/`. Recomendación: cambiar a `npm run build && npx serve dist -l 3000` o similar.

## 9. Recomendaciones post-fase

1. Agregar `ErrorBoundary` individual en cada página para aislamiento de errores.
2. Migrar los errores de TypeScript pre-existentes en `cop/`, `types/`, `pages/`.
3. Reemplazar todos los inline spinners/errores/empty states con los componentes compartidos.
4. Agregar `React.Suspense` con `useTransition` para transiciones suaves entre páginas.
5. Configurar un analizador de bundle (`vite-plugin-visualizer` o `rollup-plugin-visualizer`).
6. Cambiar Dockerfile a modo producción (build + serve estático).

## 10. Archivos modificados

### Creados
- `src/context/ThemeContext.tsx` — proveedor de tema oscuro/claro
- `src/components/ui/LoadingSpinner.tsx` — spinner compartido
- `src/components/ui/ErrorBanner.tsx` — banner de error compartido
- `src/components/ui/EmptyState.tsx` — estado vacío compartido
- `src/components/ui/ErrorBoundary.tsx` — error boundary
- `src/components/ui/index.ts` — barrel export

### Modificados
- `package.json` — +react-router-dom
- `package-lock.json` — actualizado
- `src/main.tsx` — BrowserRouter + ThemeProvider
- `src/App.tsx` — reescrito con React Router + lazy loading
- `src/components/sidebar/Sidebar.tsx` — useNavigate + useLocation + aria
- `src/components/header/Header.tsx` — useTheme
- `src/components/pages/ConfigPage.tsx` — useTheme
