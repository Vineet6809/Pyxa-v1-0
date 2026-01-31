import { useState } from 'react';

function CommandDeck({ onSend }) {
    const [input, setInput] = useState('');
    const [history, setHistory] = useState([]);

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!input.trim()) return;

        onSend(input);
        setHistory(prev => [...prev.slice(-4), input]); // Keep last 5
        setInput('');
    };

    return (
        <section className="command-deck glass-panel">
            <h2>Command Deck</h2>

            <div className="history">
                {history.map((cmd, i) => (
                    <div key={i} className="history-item">
                        <span className="prompt">&gt;</span> {cmd}
                    </div>
                ))}
            </div>

            <form onSubmit={handleSubmit} className="input-form">
                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Enter command..."
                    className="command-input"
                    autoFocus
                />
                <button type="submit" className="send-btn">
                    Send
                </button>
            </form>

            <div className="quick-actions">
                <button onClick={() => onSend('stop')} className="action-btn danger">
                    ⏹ Stop
                </button>
                <button onClick={() => onSend('resume')} className="action-btn success">
                    ▶ Start
                </button>
                <button onClick={() => onSend('toggle_avatar')} className="action-btn">
                    👁 Avatar
                </button>
            </div>
        </section>
    );
}

export default CommandDeck;
