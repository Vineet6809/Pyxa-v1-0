import React, { useState, useEffect } from 'react';

const API_BASE = "http://localhost:8000";

// Risk badge component
const RiskBadge = ({ level }) => {
    const config = {
        LOW: { color: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30', icon: '🛡️', label: 'Safe' },
        MEDIUM: { color: 'bg-amber-500/20 text-amber-400 border-amber-500/30', icon: '⚠️', label: 'Internet' },
        HIGH: { color: 'bg-red-500/20 text-red-400 border-red-500/30', icon: '🔴', label: 'System' }
    };
    const c = config[level] || config.LOW;

    return (
        <span className={`px-2 py-1 rounded-full text-xs font-medium border ${c.color}`}>
            {c.icon} {c.label}
        </span>
    );
};

// Individual skill card
const SkillCard = ({ skill, onInstall }) => {
    const [installing, setInstalling] = useState(false);
    const [status, setStatus] = useState(null);

    const handleInstall = async () => {
        setInstalling(true);
        setStatus('scanning');

        try {
            const res = await fetch(`${API_BASE}/store/install`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ skill_id: skill.id })
            });

            if (res.ok) {
                const data = await res.json();
                setStatus('installed');
                if (onInstall) onInstall(data);
            } else {
                const err = await res.json();
                if (err.detail?.includes('approval')) {
                    setStatus('approval_required');
                } else {
                    setStatus('error');
                }
            }
        } catch (e) {
            console.error('Install failed', e);
            setStatus('error');
        }

        setInstalling(false);
    };

    const getRiskLevel = () => {
        const perms = skill.permissions || [];
        if (perms.includes('admin') || perms.includes('subprocess') || perms.includes('filesystem-write')) {
            return 'HIGH';
        }
        if (perms.includes('internet') || perms.includes('browser-control')) {
            return 'MEDIUM';
        }
        return 'LOW';
    };

    return (
        <div className="skill-card group">
            <div className="skill-card-header">
                <div className="skill-icon">
                    {skill.name?.charAt(0) || '?'}
                </div>
                <RiskBadge level={getRiskLevel()} />
            </div>

            <h3 className="skill-title">{skill.name}</h3>
            <p className="skill-description">{skill.description}</p>

            <div className="skill-meta">
                <span className="skill-author">by {skill.author || 'unknown'}</span>
                <span className="skill-version">v{skill.version || '1.0'}</span>
            </div>

            <button
                className={`skill-install-btn ${status === 'installed' ? 'installed' : ''}`}
                onClick={handleInstall}
                disabled={installing || status === 'installed'}
            >
                {installing ? (
                    <><span className="animate-spin">⟳</span> Scanning...</>
                ) : status === 'installed' ? (
                    <>✓ Installed</>
                ) : status === 'approval_required' ? (
                    <>🔐 Approval Required</>
                ) : status === 'error' ? (
                    <>✗ Failed</>
                ) : (
                    <>↓ Install</>
                )}
            </button>
        </div>
    );
};

// Main SkillStore component
const SkillStore = () => {
    const [skills, setSkills] = useState([]);
    const [searchQuery, setSearchQuery] = useState('');
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchSkills();
    }, []);

    const fetchSkills = async (query = '') => {
        setLoading(true);
        try {
            const res = await fetch(`${API_BASE}/store/search?q=${encodeURIComponent(query)}`);
            if (res.ok) {
                const data = await res.json();
                setSkills(data);
            }
        } catch (e) {
            console.error('Failed to load skills', e);
        }
        setLoading(false);
    };

    const handleSearch = (e) => {
        e.preventDefault();
        fetchSkills(searchQuery);
    };

    return (
        <div className="skill-store">
            <div className="store-header">
                <h2 className="store-title">
                    <span className="store-icon">🧩</span>
                    ClawHub Store
                </h2>
                <p className="store-subtitle">Install community skills to extend PyXA</p>
            </div>

            <form className="store-search" onSubmit={handleSearch}>
                <input
                    type="text"
                    placeholder="Search skills..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="store-search-input"
                />
                <button type="submit" className="store-search-btn">Search</button>
            </form>

            {loading ? (
                <div className="store-loading">
                    <span className="animate-pulse">Loading skills...</span>
                </div>
            ) : skills.length === 0 ? (
                <div className="store-empty">
                    <p>No skills found. Try a different search.</p>
                </div>
            ) : (
                <div className="skill-grid">
                    {skills.map((skill) => (
                        <SkillCard
                            key={skill.id}
                            skill={skill}
                            onInstall={(data) => console.log('Installed:', data)}
                        />
                    ))}
                </div>
            )}
        </div>
    );
};

export default SkillStore;
