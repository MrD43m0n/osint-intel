import { Settings, Database, Bell, Map, Globe } from "lucide-react"
import { useState } from "react"
import { useTheme } from "../../context/ThemeContext"

export function ConfigPage() {
  const { darkMode, toggleDark } = useTheme()
  const [activeTab, setActiveTab] = useState("general")
  
  return (
    <div className="space-y-4">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary">Configuración</h2>
        <p className="text-sm text-text-secondary mt-1">
          Configuración del sistema y ajustes de monitoreo
        </p>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b border-border">
        {[
          { id: "general", label: "General" },
          { id: "database", label: "Base de Datos" },
          { id: "alerts", label: "Alertas" },
          { id: "map", label: "Mapa" },
          { id: "api", label: "API & Kafka" },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            role="tab"
            aria-selected={activeTab === tab.id}
            className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 ${
              activeTab === tab.id
                ? "border-blue-500 text-blue-400"
                : "border-transparent text-text-secondary hover:text-text-primary"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* General Settings */}
      {activeTab === "general" && (
        <div className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
            <Settings className="w-4 h-4" />
            Configuración General
          </h3>
          
          <div className="space-y-3">
            <div>
              <label className="text-xs text-text-secondary block mb-1">Nombre del Sistema</label>
              <input
                type="text"
                defaultValue="OSINT Intel"
                aria-label="Nombre del sistema"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary"
              />
            </div>
            
            <div>
              <label className="text-xs text-text-secondary block mb-1">Descripción</label>
              <textarea
                defaultValue="Plataforma de inteligencia de fuentes abiertas (OSINT) enfocada en monitoreo y análisis de eventos en Perú."
                aria-label="Descripción del sistema"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary h-20 resize-none"
              />
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-text-primary">Modo Oscuro</span>
              <button
                onClick={toggleDark}
                aria-label="Alternar modo oscuro"
                role="switch"
                aria-checked={darkMode}
                className={`w-10 h-6 rounded-full relative transition-colors ${darkMode ? "bg-blue-600" : "bg-gray-400"}`}
              >
                <div className={`w-4 h-4 bg-white rounded-full absolute top-1 transition-all ${darkMode ? "right-1" : "left-1"}`} />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Database Settings */}
      {activeTab === "database" && (
        <div className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
            <Database className="w-4 h-4" />
            Configuración de Base de Datos
          </h3>
          
          <div className="space-y-3">
            <div>
              <label className="text-xs text-text-secondary block mb-1">URL de PostgreSQL</label>
              <input
                type="text"
                defaultValue="postgresql://usuario:contraseña@localhost:5432/nombre_db"
                aria-label="URL de PostgreSQL"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary font-mono"
              />
            </div>
            
            <div>
              <label className="text-xs text-text-secondary block mb-1">Puerto</label>
              <input
                type="number"
                defaultValue="5433"
                aria-label="Puerto"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary"
              />
            </div>
            
            <button className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm transition-colors">
              Probar Conexión
            </button>
          </div>
        </div>
      )}

      {/* Alert Settings */}
      {activeTab === "alerts" && (
        <div className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
            <Bell className="w-4 h-4" />
            Configuración de Alertas
          </h3>
          
          <div className="space-y-3">
            <div>
              <label className="text-xs text-text-secondary block mb-1">Umbral de Riesgo (Alto)</label>
              <input
                type="number"
                defaultValue="0.6"
                step="0.1"
                min="0"
                max="1"
                aria-label="Umbral de riesgo alto"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary"
              />
            </div>
            
            <div>
              <label className="text-xs text-text-secondary block mb-1">Umbral Crítico</label>
              <input
                type="number"
                defaultValue="0.8"
                step="0.1"
                min="0"
                max="1"
                aria-label="Umbral crítico"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary"
              />
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-text-primary">Notificaciones Push</span>
              <button
                aria-label="Alternar notificaciones push"
                role="switch"
                aria-checked={true}
                className="w-10 h-6 bg-blue-600 rounded-full relative"
              >
                <div className="w-4 h-4 bg-white rounded-full absolute right-1 top-1 transition-all" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Map Settings */}
      {activeTab === "map" && (
        <div className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
            <Map className="w-4 h-4" />
            Configuración de Mapa
          </h3>
          
          <div className="space-y-3">
            <div>
              <label className="text-xs text-text-secondary block mb-1">Centro del Mapa (Lat, Lng)</label>
              <input
                type="text"
                defaultValue="-12.0464, -77.0428"
                aria-label="Centro del mapa"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary font-mono"
              />
            </div>
            
            <div>
              <label className="text-xs text-text-secondary block mb-1">Zoom Inicial</label>
              <input
                type="number"
                defaultValue="6"
                min="1"
                max="18"
                aria-label="Zoom inicial"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary"
              />
            </div>
          </div>
        </div>
      )}

      {/* API & Kafka Settings */}
      {activeTab === "api" && (
        <div className="bg-card-primary border border-border rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2">
            <Globe className="w-4 h-4" />
            Configuración API & Kafka
          </h3>
          
          <div className="space-y-3">
            <div>
              <label className="text-xs text-text-secondary block mb-1">URL de Kafka Bootstrap</label>
              <input
                type="text"
                defaultValue="localhost:9092"
                aria-label="URL de Kafka"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary font-mono"
              />
            </div>
            
            <div>
              <label className="text-xs text-text-secondary block mb-1">URL de Redis</label>
              <input
                type="text"
                defaultValue="redis://localhost:6379/0"
                aria-label="URL de Redis"
                className="w-full px-3 py-2 bg-card-secondary border border-border rounded-lg text-sm text-text-primary font-mono"
              />
            </div>
            
            <button className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm transition-colors">
              Reiniciar Pipeline
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
