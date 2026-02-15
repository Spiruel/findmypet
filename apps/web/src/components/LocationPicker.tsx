import { useState } from 'react';
import { MapContainer, TileLayer, Marker, useMapEvents } from 'react-leaflet';
import L, { LatLng } from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapPin, Loader2 } from 'lucide-react';
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

const DefaultIcon = L.icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});

L.Marker.prototype.options.icon = DefaultIcon;

interface LocationPickerProps {
  onLocationSelect: (location: { lat: number; lng: number; address: string }) => void;
}

function MapEvents({ onLocationSelect }: { onLocationSelect: (latLng: LatLng) => void }) {
  useMapEvents({
    click(e) {
      onLocationSelect(e.latlng);
    },
  });
  return null;
}

const GEOCODING_TIMEOUT = 10_000;

export default function LocationPicker({ onLocationSelect }: LocationPickerProps) {
  const [position, setPosition] = useState<LatLng | null>(null);
  const [address, setAddress] = useState<string>('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLocationSelect = async (latLng: LatLng) => {
    setPosition(latLng);
    setIsLoading(true);
    setError(null);

    const fallbackLabel = `${latLng.lat.toFixed(4)}, ${latLng.lng.toFixed(4)}`;

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), GEOCODING_TIMEOUT);

      const response = await fetch(
        `https://nominatim.openstreetmap.org/reverse?lat=${latLng.lat}&lon=${latLng.lng}&format=json`,
        { signal: controller.signal }
      );

      clearTimeout(timeoutId);

      if (!response.ok) {
        throw new Error('Failed to get address');
      }

      const data = (await response.json()) as { display_name?: string };
      const newAddress = data.display_name || fallbackLabel;
      setAddress(newAddress);
      onLocationSelect({
        lat: latLng.lat,
        lng: latLng.lng,
        address: newAddress,
      });
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        setError('Address lookup timed out — you can edit the address below.');
      } else {
        setError('Could not look up street address — coordinates saved, edit address below if needed.');
      }
      setAddress(fallbackLabel);
      onLocationSelect({
        lat: latLng.lat,
        lng: latLng.lng,
        address: fallbackLabel,
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="h-[300px] rounded-lg overflow-hidden border border-gray-300 relative">
        <MapContainer
          center={[53.47, -2.24]}
          zoom={10}
          scrollWheelZoom={false}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <MapEvents onLocationSelect={handleLocationSelect} />
          {position && <Marker position={position} />}
        </MapContainer>
      </div>

      <div className="flex items-center gap-2 text-sm">
        <MapPin className="h-4 w-4 text-gray-600 flex-shrink-0" />
        {isLoading ? (
          <div className="flex items-center gap-2 text-gray-600">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Getting address...</span>
          </div>
        ) : error ? (
          <span className="text-amber-700">{error}</span>
        ) : address ? (
          <span className="text-gray-600">{address}</span>
        ) : (
          <span className="text-gray-600">Click on the map to select a location</span>
        )}
      </div>

      {position && (
        <input
          type="text"
          value={address}
          onChange={(e) => {
            const val = e.target.value;
            setAddress(val);
            onLocationSelect({
              lat: position.lat,
              lng: position.lng,
              address: val,
            });
          }}
          placeholder="Refine street or neighbourhood name"
          className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-600"
        />
      )}
    </div>
  );
}
