import React, { useState, useEffect } from 'react';

const API_BASE = "http://localhost:8000";

const SettingsPanel = () => {
    const [config, setConfig] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        fetchConfig();
    }, []);

    const fetchConfig = async () => {
        try {
            const res = await fetch(`${API_BASE}/config`);
            const data = await res.json();
            setConfig(data);
        } catch (e) {
            console.error("Failed to load config", e);
        }
    };

    const toggleMoltbook = async () => {
        if (!config) return;
        setLoading(true);
        const newState = !config.network?.moltbook_enabled;

        try {
            await fetch(`${API_BASE}/config`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    network: { moltbook_enabled: newState }
                })
            });
            // Update local state
            setConfig({
                ...config,
                network: { ...config.network, moltbook_enabled: newState }
            });
        } catch (e) {
            console.error("Failed to update config", e);
        }
        setLoading(false);
    };

    if (!config) return <div className="text-white/40 text-xs">Loading settings...</div>;

    const isMoltbookEnabled = config.network?.moltbook_enabled || false;

    return (
        <div className="bg-glass-panel p-4 rounded-xl border border-white/10 backdrop-blur-md mt-4">
            <h3 className="text-white/60 text-xs font-mono mb-3 uppercase tracking-wider">The Network (Phase 16)</h3>

            <div className="flex items-center justify-between">
                <div className="flex flex-col">
                    <span className="text-white text-sm font-medium">Moltbook Feed</span>
                    <span className="text-white/40 text-xs">Publish achievements to local social stream</span>
                </div>

                <button
                    onClick={toggleMoltbook}
                    disabled={loading}
                    className={`
                        relative w-12 h-6 rounded-full transition-colors duration-300
                        ${isMoltbookEnabled ? 'bg-cyan-500/50' : 'bg-white/10'}
                    `}
                >
                    <div className={`
                        absolute top-1 left-1 w-4 h-4 rounded-full bg-white shadow-sm transition-transform duration-300
                        ${isMoltbookEnabled ? 'translate-x-6' : 'translate-x-0'}
                    `} />
                </button>
            </div>

            {isMoltbookEnabled && (
                <div className="mt-3 p-2 bg-black/20 rounded border border-cyan-500/20 text-xs text-cyan-300 font-mono">
                    ✅ Transmission Active
                </div>
            )}
        </div>
    );
};

export default SettingsPanel;
