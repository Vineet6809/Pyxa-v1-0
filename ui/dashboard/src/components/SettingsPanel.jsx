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

    if (!config) return <div className="text-white/40 text-xs animate-pulse">Loading neural configuration...</div>;

    const isMoltbookEnabled = config.network?.moltbook_enabled || false;

    return (
        <div className="flex flex-col gap-6 animate-fade-in">
            {/* Network Card */}
            <div className="bg-glass-panel p-6 rounded-2xl border border-white/5 backdrop-blur-md shadow-xl">
                <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-indigo-500/20 flex items-center justify-center text-indigo-400">
                            🌐
                        </div>
                        <div>
                            <h3 className="text-white font-semibold text-sm">Moltbook Feed</h3>
                            <p className="text-white/40 text-xs">Publish local achievements to social stream</p>
                        </div>
                    </div>
                    <button
                        onClick={toggleMoltbook}
                        disabled={loading}
                        className={`
                            relative w-12 h-6 rounded-full transition-all duration-300 ease-out focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500/50
                            ${isMoltbookEnabled ? 'bg-indigo-500' : 'bg-white/10'}
                        `}
                    >
                        <div className={`
                            absolute top-1 left-1 w-4 h-4 rounded-full bg-white shadow-sm transition-transform duration-300
                            ${isMoltbookEnabled ? 'translate-x-6' : 'translate-x-0'}
                        `} />
                    </button>
                </div>

                {isMoltbookEnabled && (
                    <div className="mt-4 p-3 bg-indigo-500/10 rounded-lg border border-indigo-500/20 flex items-center gap-2 text-xs text-indigo-300">
                        <span className="relative flex h-2 w-2">
                            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
                            <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-500"></span>
                        </span>
                        Transmission Active: Events broadcasting to local mesh.
                    </div>
                )}
            </div>

            {/* Keys Card */}
            <div className="bg-glass-panel p-6 rounded-2xl border border-white/5 backdrop-blur-md shadow-xl">
                <div className="flex items-center gap-3 mb-6 pb-4 border-b border-white/5">
                    <div className="w-8 h-8 rounded-lg bg-pink-500/20 flex items-center justify-center text-pink-400">
                        🧠
                    </div>
                    <div>
                        <h3 className="text-white font-semibold text-sm">Cloud Brain Keys</h3>
                        <p className="text-white/40 text-xs">Manage API credentials for configured providers</p>
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <KeyInput
                        label="Gemini (Primary)"
                        desc="High rate limits. Recommended default."
                        placeholder="AIzaSy..."
                        secretKey="GEMINI_API_KEY"
                        icon="✨"
                    />
                    <KeyInput
                        label="Groq (Fastest)"
                        desc="Ultra-low latency. Best for quick tools."
                        placeholder="gsk_..."
                        secretKey="GROQ_API_KEY"
                        icon="⚡"
                    />
                    <KeyInput
                        label="DeepSeek (Reasoning)"
                        desc="Advanced logic & code generation."
                        placeholder="sk-..."
                        secretKey="DEEPSEEK_API_KEY"
                        icon="🐋"
                    />
                </div>
                <div className="mt-6 p-4 rounded-lg bg-white/5 border border-white/5">
                    <p className="text-[10px] text-white/30 italic flex items-center gap-2">
                        <span className="text-white/50">ℹ️</span> To use multiple keys for rotation, separate them with commas.
                    </p>
                </div>
            </div>
        </div>
    );
};

const KeyInput = ({ label, desc, placeholder, secretKey, icon }) => {
    const [value, setValue] = useState("");
    const [status, setStatus] = useState("idle");

    const handleSave = async () => {
        if (!value) return;
        setStatus("saving");

        try {
            await fetch(`${API_BASE}/secrets`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    secrets: { [secretKey]: value }
                })
            });
            setStatus("saved");
            setValue("");
            setTimeout(() => setStatus("idle"), 2000);
        } catch (e) {
            console.error(e);
            setStatus("error");
        }
    };

    return (
        <div className="group relative bg-black/20 hover:bg-black/30 transition-colors rounded-xl p-4 border border-white/5 hover:border-white/10">
            <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                    <span className="text-base">{icon}</span>
                    <div>
                        <div className="text-white/90 text-sm font-medium">{label}</div>
                        <div className="text-xs text-white/40">{desc}</div>
                    </div>
                </div>
                <span className={`text-[10px] px-2 py-0.5 rounded-full font-mono transition-colors ${status === 'saved' ? 'bg-green-500/20 text-green-300' : 'bg-white/5 text-white/20'}`}>
                    {status === 'saved' ? 'SAVED' : secretKey.replace('_API_KEY', '')}
                </span>
            </div>

            <div className="flex gap-2">
                <input
                    type="password"
                    value={value}
                    onChange={(e) => setValue(e.target.value)}
                    placeholder={status === 'saved' ? '••••••••••••••••' : placeholder}
                    className="flex-1 bg-black/40 border border-white/10 rounded-lg px-3 py-2 text-xs text-white placeholder-white/20 focus:outline-none focus:border-indigo-500/50 focus:ring-1 focus:ring-indigo-500/20 transition-all font-mono"
                />
                <button
                    onClick={handleSave}
                    disabled={!value || status === "saving"}
                    className={`
                        px-4 py-2 rounded-lg text-xs font-semibold transition-all duration-200
                        ${status === 'saved'
                            ? 'bg-green-500/20 text-green-300 hover:bg-green-500/30'
                            : 'bg-white/10 hover:bg-white/20 text-white hover:shadow-lg hover:shadow-white/5 active:scale-95'}
                        disabled:opacity-50 disabled:cursor-not-allowed
                    `}
                >
                    {status === 'saved' ? '✔' : status === 'saving' ? '...' : 'Set'}
                </button>
            </div>
        </div>
    );
};

export default SettingsPanel;
