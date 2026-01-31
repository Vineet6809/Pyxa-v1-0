import React, { useState, useEffect } from 'react';

const API_BASE = "http://localhost:8000";

const MetricsCard = () => {
    const [metrics, setMetrics] = useState({
        tokens_total: 0,
        tokens_input: 0,
        tokens_output: 0,
        uptime_cycles: 0
    });

    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                const res = await fetch(`${API_BASE}/stats`);
                if (res.ok) {
                    const data = await res.json();
                    setMetrics(data);
                }
            } catch (e) {
                // ignore
            }
        }, 2000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="bg-glass-panel p-4 rounded-xl border border-white/10 backdrop-blur-md">
            <h3 className="text-white/60 text-xs font-mono mb-3 uppercase tracking-wider">Metrics</h3>

            <div className="grid grid-cols-2 gap-4">
                {/* Token Usage */}
                <div className="bg-black/20 rounded-lg p-3">
                    <div className="text-xs text-white/40 mb-1">Tokens Used</div>
                    <div className="text-lg font-mono text-cyan-400">
                        {(metrics.tokens_total / 1000).toFixed(1)}k
                    </div>
                    <div className="text-[10px] text-white/30 flex justify-between mt-1">
                        <span>In: {(metrics.tokens_input / 1000).toFixed(1)}k</span>
                        <span>Out: {(metrics.tokens_output / 1000).toFixed(1)}k</span>
                    </div>
                </div>

                {/* Uptime */}
                <div className="bg-black/20 rounded-lg p-3">
                    <div className="text-xs text-white/40 mb-1">Uptime Cycles</div>
                    <div className="text-lg font-mono text-emerald-400">
                        {metrics.uptime_cycles}
                    </div>
                    <div className="text-[10px] text-white/30 mt-1">
                        OODA Loops
                    </div>
                </div>
            </div>
        </div>
    );
};

export default MetricsCard;
