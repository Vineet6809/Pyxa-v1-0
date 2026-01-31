import { useState, useEffect } from 'react';
import StatusHub from './components/StatusHub';
import CommandDeck from './components/CommandDeck';
import ControlPanel from './components/ControlPanel';
import AvatarToggle from './components/AvatarToggle';
import MetricsCard from './components/MetricsCard';
import './index.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [status, setStatus] = useState({
    state: 'OFFLINE',
    cycle: 0,
    paused: false,
    active_window: 'Unknown',
    last_confidence: 0,
    metrics: {}
  });

  // Poll status every 500ms
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE}/status`);
        if (res.ok) {
          const data = await res.json();
          setStatus(data);
        }
      } catch (err) {
        setStatus(prev => ({ ...prev, state: 'OFFLINE' }));
      }
    }, 500);

    return () => clearInterval(interval);
  }, []);

  const sendCommand = async (command) => {
    try {
      await fetch(`${API_BASE}/command`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command })
      });
    } catch (err) {
      console.error('Command failed:', err);
    }
  };

  return (
    <div className="mission-control min-h-screen bg-gradient-to-br from-[#1a1c2e] to-[#0f1016] text-white p-6 font-sans">
      <header className="glass-header flex justify-between items-center mb-6 p-4 rounded-xl bg-white/5 backdrop-blur-lg border border-white/10">
        <div className="flex items-center gap-4">
          <h1 className="title text-xl font-bold tracking-widest text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-purple-400">
            PYXA MISSION CONTROL
          </h1>
          <div className={`status-pill px-3 py-1 rounded-full text-xs font-bold flex items-center gap-2 ${status.state === 'OFFLINE' ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>
            <span className={`w-2 h-2 rounded-full ${status.state === 'OFFLINE' ? 'bg-red-500 animate-pulse' : 'bg-green-500 animate-pulse'}`}></span>
            {status.state}
          </div>
        </div>

        <AvatarToggle />
      </header>

      <main className="dashboard grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left Column: Controls & Metrics */}
        <div className="flex flex-col gap-6">
          <ControlPanel />
          <MetricsCard />
        </div>

        {/* Middle Column: Status Hub (Wider) */}
        <div className="md:col-span-2 flex flex-col gap-6">
          <StatusHub status={status} />
          <CommandDeck onSend={sendCommand} />
        </div>
      </main>
    </div>
  );
}

export default App;
