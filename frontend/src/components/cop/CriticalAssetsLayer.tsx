import { Marker, Popup } from "react-leaflet"
import L from "leaflet"
import { Pencil, Trash2 } from "lucide-react"
import { useCopStore } from "../../store/useCopStore"
import type { CopCriticalAsset } from "../../types/cop"

const ASSET_ICONS: Record<string, string> = {
  hospital: "🏥",
  comisaria: "🚔",
  aeropuerto: "🛫",
  puente: "🌉",
  base_militar: "🏛️",
  central_electrica: "⚡",
  antena: "📡",
  puerto: "🚢",
  carretera: "🛣️",
  default: "📍",
}

function createAssetIcon(assetType: string): L.DivIcon {
  const emoji = ASSET_ICONS[assetType] || ASSET_ICONS.default
  return L.divIcon({
    html: `<div style="
      width: 28px; height: 28px;
      background: #3B82F620;
      border: 2px solid #3B82F6;
      border-radius: 4px;
      display: flex; align-items: center; justify-content: center;
      font-size: 14px;
    ">${emoji}</div>`,
    className: "",
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  })
}

interface Props {
  onEditAsset?: (asset: CopCriticalAsset) => void
}

export function CriticalAssetsLayer({ onEditAsset }: Props) {
  const criticalAssets = useCopStore((s) => s.criticalAssets)
  const activeLayers = useCopStore((s) => s.activeLayers)
  const deleteCriticalAsset = useCopStore((s) => s.deleteCriticalAsset)

  if (!activeLayers.has("infraestructura_critica")) return null

  return (
    <>
      {criticalAssets.map((asset) => (
        <Marker
          key={asset.id}
          position={[asset.lat, asset.lng]}
          icon={createAssetIcon(asset.asset_type)}
        >
          <Popup>
            <div className="text-text-primary min-w-[180px]">
              <div className="flex items-center gap-1.5 mb-1">
                <span>{ASSET_ICONS[asset.asset_type] || "📍"}</span>
                <span className="text-xs font-semibold">{asset.name}</span>
              </div>
              <p className="text-[10px] text-text-secondary">{asset.asset_type.replace(/_/g, " ")}</p>
              {asset.status && <p className="text-[10px] text-text-secondary mt-0.5">Estado: {asset.status}</p>}
              {asset.capacity && <p className="text-[10px] text-text-secondary">Capacidad: {asset.capacity}</p>}
              {asset.contact && <p className="text-[10px] text-text-secondary">Contacto: {asset.contact}</p>}
              <div className="flex gap-1 mt-2">
                {onEditAsset && (
                  <button
                    onClick={() => onEditAsset(asset)}
                    className="flex-1 flex items-center justify-center gap-1 py-1 text-[10px] bg-blue-600/20 text-blue-400 rounded-lg hover:bg-blue-600/30 transition-colors"
                  >
                    <Pencil className="w-3 h-3" /> Editar
                  </button>
                )}
                <button
                  onClick={() => { if (confirm("¿Eliminar este activo crítico?")) deleteCriticalAsset(asset.id) }}
                  className="flex items-center justify-center gap-1 px-2 py-1 text-[10px] bg-red-600/20 text-red-400 rounded-lg hover:bg-red-600/30 transition-colors"
                  aria-label="Eliminar activo crítico"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            </div>
          </Popup>
        </Marker>
      ))}
    </>
  )
}
