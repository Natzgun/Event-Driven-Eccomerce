import { DashboardSnapshot } from "./contracts";

export type ConnectionStatus = "connected" | "reconnecting" | "disconnected";

export type DashboardState = {
  snapshot: DashboardSnapshot | null;
  status: ConnectionStatus;
};

export type DashboardAction =
  | { type: "SET_SNAPSHOT"; payload: DashboardSnapshot }
  | { type: "SET_STATUS"; payload: ConnectionStatus };

export function dashboardReducer(state: DashboardState, action: DashboardAction): DashboardState {
  switch (action.type) {
    case "SET_SNAPSHOT":
      // El plan en 11.2.4 especifica:
      // "FastAPI envía snapshots completos de reemplazo... El cliente reemplaza su estado."
      return { ...state, snapshot: action.payload, status: "connected" };
    case "SET_STATUS":
      return { ...state, status: action.payload };
    default:
      return state;
  }
}
