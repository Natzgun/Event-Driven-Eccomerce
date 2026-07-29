import { DashboardSnapshot } from "./contracts";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchSnapshot(): Promise<DashboardSnapshot | null> {
  try {
    // cache: "no-store" para que Next.js siempre consulte el estado real (Etapa 11.1)
    const res = await fetch(`${API_URL}/api/v1/dashboard/snapshot`, {
      cache: "no-store",
    });
    if (!res.ok) {
      throw new Error(`Failed to fetch snapshot. Status: ${res.status}`);
    }
    return res.json();
  } catch (error) {
    console.error("Error fetching initial snapshot:", error);
    return null;
  }
}
