'use client';

/**
 * Header — Logo, title, health indicator, settings + profile toggle
 * Uses theme-aware CSS variables for all colors
 */

import { useState, useEffect } from 'react';
import { useTheme } from '../contexts/ThemeContext';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function Header({ onProfileToggle, onSettingsToggle, profileOpen }) {
    const { theme } = useTheme();
    const [health, setHealth] = useState(null);

    useEffect(() => {
        fetch(`${API_BASE}/api/health`)
            .then(r => r.json())
            .then(setHealth)
            .catch(() => setHealth(null));
    }, []);

    const isKerala = theme === 'kerala';

    return (
        <header
            style={{
                position: 'sticky',
                top: 0,
                zIndex: 50,
                background: 'var(--header-bg)',
                backdropFilter: 'blur(20px)',
                WebkitBackdropFilter: 'blur(20px)',
                borderBottom: '1px solid var(--glass-border)',
                padding: '0 20px',
            }}
        >
            <div
                style={{
                    maxWidth: 900,
                    margin: '0 auto',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    height: 64,
                }}
            >
                {/* Logo + Title */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div
                        style={{
                            width: 36,
                            height: 36,
                            borderRadius: 10,
                            background: `linear-gradient(135deg, var(--accent-primary), var(--accent-bright))`,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: 18,
                            boxShadow: 'var(--shadow-accent)',
                        }}
                    >
                        {isKerala ? '🏛️' : '🍎'}
                    </div>
                    <div>
                        <h1
                            style={{
                                fontSize: 18,
                                fontWeight: 600,
                                fontFamily: 'var(--font-ml)',
                                lineHeight: 1.2,
                            }}
                            className="text-gradient-accent"
                        >
                            {isKerala ? 'ജന മിത്ര' : 'Jana Mitra'}
                        </h1>
                        <p
                            style={{
                                fontSize: 11,
                                color: 'var(--text-tertiary)',
                                fontFamily: "'Inter', sans-serif",
                                letterSpacing: '0.5px',
                            }}
                        >
                            {isKerala ? 'Jana Mitra' : 'Government AI Assistant'}
                        </p>
                    </div>
                </div>

                {/* Right: Health + Settings + Profile */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    {/* Health dot */}
                    <div
                        style={{
                            width: 7,
                            height: 7,
                            borderRadius: '50%',
                            background: health?.status === 'healthy' ? 'var(--success)' : 'var(--error)',
                            boxShadow: health?.status === 'healthy'
                                ? '0 0 6px rgba(16,185,129,0.5)'
                                : '0 0 6px rgba(239,68,68,0.5)',
                        }}
                    />

                    {/* Settings button */}
                    <button
                        onClick={onSettingsToggle}
                        aria-label="Settings"
                        style={{
                            width: 36,
                            height: 36,
                            borderRadius: 10,
                            border: '1px solid var(--glass-border)',
                            background: 'var(--glass-hover)',
                            color: 'var(--text-secondary)',
                            fontSize: 16,
                            cursor: 'pointer',
                            transition: 'all 0.2s ease',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                        }}
                    >
                        ⚙️
                    </button>

                    {/* Profile button */}
                    <button
                        onClick={onProfileToggle}
                        aria-label="Profile"
                        style={{
                            width: 36,
                            height: 36,
                            borderRadius: 10,
                            border: '1px solid var(--glass-border)',
                            background: profileOpen
                                ? 'var(--accent-glow)'
                                : 'var(--glass-hover)',
                            color: 'var(--accent-primary)',
                            fontSize: 16,
                            cursor: 'pointer',
                            transition: 'all 0.2s ease',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                        }}
                    >
                        👤
                    </button>
                </div>
            </div>

            {/* Accent line */}
            <div
                style={{
                    height: 1,
                    background: `linear-gradient(90deg, transparent, var(--accent-glow), transparent)`,
                }}
            />
        </header>
    );
}
