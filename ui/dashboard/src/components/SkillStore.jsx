import { useState, useEffect } from 'react';

const API_BASE = 'http://localhost:8000';

function SkillStore() {
    const [skills, setSkills] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState('');
    const [installing, setInstalling] = useState(null);

    useEffect(() => {
        fetchSkills();
    }, []);

    const fetchSkills = async () => {
        try {
            const res = await fetch(`${API_BASE}/store/list`);
            if (res.ok) {
                const data = await res.json();
                setSkills(data.skills || []);
            }
        } catch (e) {
            console.error(e);
        }
        setLoading(false);
    };

    const handleInstall = async (skillName) => {
        setInstalling(skillName);
        try {
            // Step 1: Request install (Triggers Backend Process)
            const res = await fetch(`${API_BASE}/store/install`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ skill_name: skillName })
            });
            const data = await res.json();

            if (data.status === 'success') {
                // Optimistically update UI
                setSkills(prev => prev.map(s =>
                    s.name === skillName ? { ...s, installed: true } : s
                ));
            }
        } catch (e) {
            console.error(e);
            alert('Install failed: ' + e.message);
        }
        setInstalling(null);
    };

    const filtered = skills.filter(s =>
        s.name.toLowerCase().includes(search.toLowerCase()) ||
        s.description.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="w-full max-w-5xl mx-auto p-4 animate-fade-in">
            <div className="flex items-center justify-between mb-8">
                <div>
                    <h2 className="text-2xl font-bold text-white flex items-center gap-2">
                        <span className="text-emerald-400">🧩</span> ClawHub Store
                    </h2>
                    <p className="text-white/40 text-sm mt-1">Discover and install verified skills from the community network.</p>
                </div>

                <div className="relative group">
                    <input
                        type="text"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search quantum modules..."
                        className="bg-slate-800/50 border border-white/10 rounded-xl px-4 py-2 pl-10 text-sm text-white focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/20 w-64 transition-all"
                    />
                    <span className="absolute left-3 top-2.5 text-white/20 group-focus-within:text-emerald-500/80">🔍</span>
                </div>
            </div>

            {loading ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {[1, 2, 3].map(i => (
                        <div key={i} className="h-48 rounded-2xl bg-white/5 animate-pulse border border-white/5"></div>
                    ))}
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {filtered.map((skill) => (
                        <SkillCard
                            key={skill.name}
                            skill={skill}
                            onInstall={() => handleInstall(skill.name)}
                            isInstalling={installing === skill.name}
                        />
                    ))}
                    {filtered.length === 0 && (
                        <div className="col-span-full text-center py-20 text-white/20">
                            No modules found matching frequency "{search}"
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

function SkillCard({ skill, onInstall, isInstalling }) {
    const isSystem = skill.author === 'system' || skill.author === 'pyxa-core';
    const riskColor = skill.risk_level === 'HIGH' ? 'text-red-400 bg-red-400/10 border-red-400/20' :
        skill.risk_level === 'MEDIUM' ? 'text-amber-400 bg-amber-400/10 border-amber-400/20' :
            'text-emerald-400 bg-emerald-400/10 border-emerald-400/20';

    return (
        <div className="group bg-slate-900/40 hover:bg-slate-800/60 border border-white/10 hover:border-emerald-500/30 rounded-2xl p-5 flex flex-col justify-between transition-all duration-300 hover:shadow-2xl hover:shadow-emerald-900/20 hover:-translate-y-1 relative overflow-hidden">

            {/* Decorative Glow */}
            <div className="absolute top-0 right-0 w-32 h-32 bg-emerald-500/5 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2 group-hover:bg-emerald-500/10 transition-colors"></div>

            <div>
                <div className="flex justify-between items-start mb-4">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center text-xl font-bold bg-gradient-to-br ${isSystem ? 'from-slate-700 to-slate-800 text-white' : 'from-emerald-500/20 to-teal-500/20 text-emerald-400'}`}>
                        {skill.name.substring(0, 1)}
                    </div>
                    {skill.risk_level && (
                        <span className={`text-[10px] font-mono px-2 py-1 rounded border ${riskColor}`}>
                            {skill.risk_level}
                        </span>
                    )}
                </div>

                <h3 className="text-white font-bold text-lg mb-1 group-hover:text-emerald-400 transition-colors">{skill.name}</h3>
                <p className="text-white/50 text-xs leading-relaxed mb-4 line-clamp-2 h-8">
                    {skill.description}
                </p>
            </div>

            <div className="mt-4 pt-4 border-t border-white/5 flex items-center justify-between">
                <div className="text-[10px] text-white/30 font-mono">
                    v{skill.version} • {skill.author}
                </div>

                <button
                    onClick={onInstall}
                    disabled={skill.installed || isInstalling}
                    className={`
                px-4 py-1.5 rounded-lg text-xs font-semibold transition-all
                ${skill.installed
                            ? 'bg-white/5 text-white/30 cursor-default'
                            : 'bg-emerald-500 hover:bg-emerald-400 text-slate-900 hover:shadow-lg hover:shadow-emerald-500/20 active:scale-95'}
            `}
                >
                    {skill.installed ? 'Installed' : isInstalling ? 'Downloading...' : 'Install'}
                </button>
            </div>
        </div>
    );
}

export default SkillStore;
