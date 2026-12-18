export type GeocodingResult = {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  category: string;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export async function searchIndiaLocations(
  query: string,
  signal: AbortSignal,
): Promise<GeocodingResult[]> {
  const params = new URLSearchParams({
    q: query,
    format: "jsonv2",
    countrycodes: "in",
    addressdetails: "1",
    limit: "5",
  });
  const response = await fetch(
    `https://nominatim.openstreetmap.org/search?${params}`,
    {
      signal,
      headers: { Accept: "application/json" },
    },
  );

  if (!response.ok) {
    throw new Error(`Location search failed (${response.status})`);
  }

  const data: unknown = await response.json();
  if (!Array.isArray(data)) {
    throw new Error("Location search returned an unexpected response");
  }

  return data.flatMap((item): GeocodingResult[] => {
    if (
      !isRecord(item) ||
      typeof item.display_name !== "string" ||
      typeof item.lat !== "string" ||
      typeof item.lon !== "string"
    ) {
      return [];
    }

    const latitude = Number(item.lat);
    const longitude = Number(item.lon);
    if (
      !Number.isFinite(latitude) ||
      !Number.isFinite(longitude) ||
      latitude < -90 ||
      latitude > 90 ||
      longitude < -180 ||
      longitude > 180
    ) {
      return [];
    }

    return [{
      id: String(item.place_id ?? `${latitude},${longitude}`),
      name: item.display_name,
      latitude,
      longitude,
      category: typeof item.addresstype === "string" ? item.addresstype : "place",
    }];
  });
}
