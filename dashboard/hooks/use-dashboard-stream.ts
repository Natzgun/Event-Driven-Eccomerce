import { useEffect, useReducer, useRef } from "react";
import { DashboardSnapshot } from "../lib/contracts";
import { dashboardReducer, DashboardState } from "../lib/dashboard-reducer";
import { fetchSnapshot, normalizeSnapshot } from "../lib/api";

function getWebSocketUrl(): string {
  if (process.env.NEXT_PUBLIC_WS_URL) {
    return process.env.NEXT_PUBLIC_WS_URL;
  }

  if (typeof window !== "undefined") {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    return `${protocol}://${window.location.hostname}:8000/api/v1/ws/dashboard`;
  }

  return "ws://localhost:8000/api/v1/ws/dashboard";
}

export function useDashboardStream(initialSnapshot: DashboardSnapshot | null): DashboardState {
  const [state, dispatch] = useReducer(dashboardReducer, {
    snapshot: initialSnapshot,
    // Empezamos asumiendo desconexión hasta que se establezca el socket
    status: "disconnected",
  });
  
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    let isMounted = true;
    let attempt = 0;

    function connect() {
      if (wsRef.current?.readyState === WebSocket.OPEN) return;
      
      dispatch({ type: "SET_STATUS", payload: "reconnecting" });
      const ws = new WebSocket(getWebSocketUrl());
      wsRef.current = ws;

      ws.onopen = async () => {
        if (!isMounted) return;
        attempt = 0;
        dispatch({ type: "SET_STATUS", payload: "connected" });
        
        // Etapa 11.2.6: "Al reconectar, solicita un snapshot nuevo antes de continuar."
        const newSnapshot = await fetchSnapshot();
        if (newSnapshot && isMounted) {
            dispatch({ type: "SET_SNAPSHOT", payload: newSnapshot });
        }
      };

      ws.onmessage = (event) => {
        if (!isMounted) return;
        try {
          // Etapa 11.2.3: "FastAPI envia snapshots completos de reemplazo con contrato versionado."
          const data = normalizeSnapshot(JSON.parse(event.data));
          dispatch({ type: "SET_SNAPSHOT", payload: data });
        } catch (err) {
          console.error("Error parsing websocket message", err);
        }
      };

      ws.onclose = () => {
        if (!isMounted) return;
        dispatch({ type: "SET_STATUS", payload: "disconnected" });
        wsRef.current = null;
        
        // Backoff exponencial para reconexión (Etapa 11.2.5)
        const timeout = Math.min(1000 * Math.pow(2, attempt), 10000);
        attempt++;
        reconnectTimeoutRef.current = setTimeout(connect, timeout);
      };

      ws.onerror = (error) => {
        console.error("WebSocket error:", error);
        // onclose will handle the reconnection logic
      };
    }

    connect();

    return () => {
      isMounted = false;
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  return state;
}
