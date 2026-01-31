import React, { useState, useEffect } from 'react';

const API_BASE = "http://localhost:8000";

const ApprovalModal = () => {
    const [pendingApprovals, setPendingApprovals] = useState([]);

    // Poll for pending approvals
    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                const res = await fetch(`${API_BASE}/control/pending`);
                if (res.ok) {
                    const data = await res.json();
                    setPendingApprovals(data.pending || []);
                }
            } catch (e) {
                // ignore
            }
        }, 1000);
        return () => clearInterval(interval);
    }, []);

    const handleDecision = async (skillName, decision) => {
        try {
            await fetch(`${API_BASE}/control/approve`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ skill_name: skillName, decision })
            });
            // Remove from local state immediately
            setPendingApprovals(prev => prev.filter(p => p.skill_name !== skillName));
        } catch (e) {
            console.error("Approval failed", e);
        }
    };

    if (pendingApprovals.length === 0) return null;

    const approval = pendingApprovals[0]; // Show one at a time

    return (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
            <div className="bg-[#1a1c2e] border border-amber-500/30 rounded-2xl p-6 max-w-md w-full mx-4 shadow-2xl">
                {/* Header */}
                <div className="flex items-center gap-3 mb-4">
                    <div className="w-12 h-12 rounded-full bg-amber-500/20 flex items-center justify-center">
                        <span className="text-2xl">🔐</span>
                    </div>
                    <div>
                        <h2 className="text-lg font-bold text-white">Permission Required</h2>
                        <p className="text-xs text-white/50">Community skill wants to run</p>
                    </div>
                </div>

                {/* Skill Info */}
                <div className="bg-black/30 rounded-xl p-4 mb-4">
                    <div className="flex justify-between items-center mb-2">
                        <span className="text-white font-mono text-sm">{approval.skill_name}</span>
                        <span className={`px-2 py-0.5 rounded text-xs font-bold ${approval.risk_level === 'HIGH' ? 'bg-red-500/20 text-red-400' :
                                approval.risk_level === 'MEDIUM' ? 'bg-amber-500/20 text-amber-400' :
                                    'bg-green-500/20 text-green-400'
                            }`}>
                            {approval.risk_level}
                        </span>
                    </div>
                    {approval.flags && approval.flags.length > 0 && (
                        <div className="text-xs text-white/40">
                            {approval.flags.join(', ')}
                        </div>
                    )}
                </div>

                {/* Question */}
                <p className="text-white/70 text-sm mb-6 text-center">
                    Allow <span className="text-cyan-400 font-bold">{approval.skill_name}</span> to execute?
                </p>

                {/* Buttons */}
                <div className="flex gap-3">
                    <button
                        onClick={() => handleDecision(approval.skill_name, "deny")}
                        className="flex-1 py-3 px-4 rounded-xl bg-red-500/20 hover:bg-red-500/30 text-red-400 font-bold transition-all border border-red-500/30"
                    >
                        ✗ DENY
                    </button>
                    <button
                        onClick={() => handleDecision(approval.skill_name, "grant")}
                        className="flex-1 py-3 px-4 rounded-xl bg-green-500/20 hover:bg-green-500/30 text-green-400 font-bold transition-all border border-green-500/30"
                    >
                        ✓ ALLOW
                    </button>
                </div>
            </div>
        </div>
    );
};

export default ApprovalModal;
