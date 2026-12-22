import { useCallback, useEffect, useState } from "react";
import { getHealth, type Health } from "./services/api";

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState(false);

  const check = useCallback(() => {
    setHealth(null);
    setError(false);
    getHealth().then(setHealth).catch(() => setError(true));
  }, []);

  useEffect(check, [check]);

  return (
    <main className="mx-auto max-w-xl px-6 py-20">
      <h1 className="font-display text-5xl font-extrabold">Twiggy Genie</h1>
      <div className="mt-8 text-lg" role="status">
        {error && <p className="text-chilli">Can’t reach the backend. Start it, then check again.</p>}
        {!error && !health && <p>Checking the connection…</p>}
        {health && (
          <>
            <p>Backend: {health.api}</p>
            <p className={health.database === "ok" ? "text-leaf" : "text-chilli"}>
              Database: {health.database}
            </p>
          </>
        )}
      </div>
      <button onClick={check} className="mt-8 rounded-md bg-marigold px-5 py-2 font-semibold">
        Check again
      </button>
    </main>
  );
}
