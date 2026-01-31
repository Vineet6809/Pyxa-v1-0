import React, { useState, useEffect } from 'react';

const API_BASE = "http://localhost:8000";

const ControlPanel = () => {
    const [isRunning, setIsRunning] = useState(true);
    const [loading, setLoading] = useState(false);

    // Poll status to keep sync
    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                const res = await fetch(`${API_BASE}/status`);
                const data = await res.json();
                // data.paused is boolean
                setIsRunning(!data.paused);
            } catch (e) {
                // ignore errors (backend might be down)
            }
        }, 2000);
        return () => clearInterval(interval);
    }, []);

    const toggleRun = async () => {
        setLoading(true);
        const endpoint = isRunning ? "/control/pause" : "/control/resume";
        try {
            await fetch(`${API_BASE}${endpoint}`, { method: "POST" });
            setIsRunning(!isRunning); // Optimistic update
        } catch (e) {
            console.error("Control failed", e);
        }
        setLoading(false);
    };

    return (
        <div className="bg-glass-panel p-4 rounded-xl border border-white/10 backdrop-blur-md">
            <h3 className="text-white/60 text-xs font-mono mb-2 uppercase tracking-wider">System Control</h3>

            <button
                onClick={toggleRun}
                disabled={loading}
                className={`
          w-full py-3 px-4 rounded-lg font-bold text-sm transition-all duration-300 flex items-center justify-center gap-2
          ${isRunning
                        ? "bg-red-500/20 hover:bg-red-500/30 text-red-400 border border-red-500/30"
                        : "bg-cyan-500/20 hover:bg-cyan-500/30 text-cyan-400 border border-cyan-500/30"}
        `}
            >
                {loading ? (
                    <span className="animate-spin">⟳</span>
                ) : isRunning ? (
                    <>
                        <span>⏸</span> PAUSE AGENT
                    </>
                ) : (
                    <>
                        <span>▶</span> RESUME AGENT
                    </>
                )}
            </button>
        </div>
    );
};

export default ControlPanel;
