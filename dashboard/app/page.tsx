import { fetchSnapshot } from "../lib/api";
import { RealtimeDashboard } from "../components/dashboard/RealtimeDashboard";


export const dynamic = "force-dynamic";

export default async function Page() {

  const initialSnapshot = await fetchSnapshot();

  return (
    <main>

      <RealtimeDashboard initialSnapshot={initialSnapshot} />
    </main>
  );
}
