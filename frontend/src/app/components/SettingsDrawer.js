'use client';

/**
 * SettingsDrawer — Theme, mode, and accessibility controls
 * Supports: Kerala ↔ Betelgeuse, Dark ↔ Light, accessibility features
 */

import { useTheme } from '../contexts/ThemeContext';

export default function SettingsDrawer({ open, onClose }) {
    const {
        theme, mode, appLanguage, fontScale, highContrast, reducedMotion,
        largeTargets, screenReader, updatePref, toggleMode, toggleTheme,
    } = useTheme();

    if (!open) return null;

    const Section = ({ title, children }) => (
        <div style={{ marginBottom: 24 }}>
            <h3
                style={{
                    fontSize: 12,
                    fontWeight: 600,
                    color: 'var(--text-tertiary)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.8px',
                    marginBottom: 12,
                    fontFamily: "'Inter', sans-serif",
                }}
            >
                {title}
            </h3>
            {children}
        </div>
    );

    const Toggle = ({ label, labelMl, checked, onChange }) => (
        <label
            style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '12px 14px',
                borderRadius: 'var(--radius-sm)',
                background: 'var(--glass-hover)',
                border: '1px solid var(--glass-border)',
                cursor: 'pointer',
                marginBottom: 8,
                transition: 'all 0.2s ease',
            }}
        >
            <div>
                <div style={{ fontSize: 14, color: 'var(--text-primary)', fontFamily: 'var(--font-ml)' }}>
                    {labelMl || label}
                </div>
                {labelMl && (
                    <div style={{ fontSize: 11, color: 'var(--text-tertiary)', fontFamily: "'Inter', sans-serif", marginTop: 2 }}>
                        {label}
                    </div>
                )}
            </div>
            <div
                onClick={(e) => { e.preventDefault(); onChange(!checked); }}
                style={{
                    width: 48,
                    height: 28,
                    borderRadius: 14,
                    background: checked
                        ? 'linear-gradient(135deg, var(--accent-primary), var(--accent-bright))'
                        : 'var(--bg-tertiary)',
                    padding: 3,
                    cursor: 'pointer',
                    transition: 'all 0.3s var(--ease-spring)',
                    flexShrink: 0,
                }}
            >
                <div
                    style={{
                        width: 22,
                        height: 22,
                        borderRadius: '50%',
                        background: 'white',
                        transform: checked ? 'translateX(20px)' : 'translateX(0)',
                        transition: 'transform 0.3s var(--ease-spring)',
                        boxShadow: '0 1px 3px rgba(0,0,0,0.3)',
                    }}
                />
            </div>
        </label>
    );

    return (
        <>
            {/* Backdrop */}
            <div
                onClick={onClose}
                className="animate-fade-in"
                style={{
                    position: 'fixed',
                    inset: 0,
                    background: 'rgba(0,0,0,0.5)',
                    zIndex: 60,
                }}
            />

            {/* Drawer */}
            <div
                className="animate-slide-right"
                style={{
                    position: 'fixed',
                    right: 0,
                    top: 0,
                    bottom: 0,
                    width: 'min(400px, 92vw)',
                    zIndex: 70,
                    background: 'var(--bg-secondary)',
                    backdropFilter: 'blur(24px)',
                    WebkitBackdropFilter: 'blur(24px)',
                    borderLeft: '1px solid var(--glass-border)',
                    boxShadow: '-8px 0 40px rgba(0,0,0,0.5)',
                    overflowY: 'auto',
                    padding: '24px 20px',
                }}
            >
                {/* Header */}
                <div
                    style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        marginBottom: 28,
                    }}
                >
                    <h2
                        style={{
                            fontSize: 20,
                            fontWeight: 600,
                            fontFamily: 'var(--font-ml)',
                        }}
                        className="text-gradient-accent"
                    >
                        {theme === 'kerala' ? 'ക്രമീകരണങ്ങൾ' : 'Settings'}
                    </h2>
                    <button
                        onClick={onClose}
                        aria-label="Close settings"
                        style={{
                            width: 32,
                            height: 32,
                            borderRadius: 8,
                            border: '1px solid var(--glass-border)',
                            background: 'var(--glass-hover)',
                            color: 'var(--text-secondary)',
                            fontSize: 14,
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                        }}
                    >
                        ✕
                    </button>
                </div>

                {/* ── Language Selection ───────────────────────────── */}
                <Section title={theme === 'kerala' ? 'ഭാഷ' : 'Language'}>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                        <button
                            onClick={() => updatePref('appLanguage', 'ml')}
                            style={{
                                padding: '14px',
                                borderRadius: 'var(--radius-md)',
                                border: appLanguage === 'ml'
                                    ? '2px solid var(--accent-primary)'
                                    : '1px solid var(--glass-border)',
                                background: appLanguage === 'ml' ? 'var(--accent-glow)' : 'var(--glass-hover)',
                                cursor: 'pointer',
                                textAlign: 'center',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <div style={{ fontSize: 24, marginBottom: 4 }}>അ</div>
                            <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)', fontFamily: 'var(--font-ml)' }}>
                                മലയാളം
                            </div>
                        </button>
                        <button
                            onClick={() => updatePref('appLanguage', 'en')}
                            style={{
                                padding: '14px',
                                borderRadius: 'var(--radius-md)',
                                border: appLanguage === 'en'
                                    ? '2px solid var(--accent-primary)'
                                    : '1px solid var(--glass-border)',
                                background: appLanguage === 'en' ? 'var(--accent-glow)' : 'var(--glass-hover)',
                                cursor: 'pointer',
                                textAlign: 'center',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <div style={{ fontSize: 24, marginBottom: 4 }}>A</div>
                            <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)', fontFamily: 'var(--font-ml)' }}>
                                English
                            </div>
                        </button>
                    </div>
                </Section>

                {/* ── Theme Selection ────────────────────────────── */}
                <Section title="Design Theme">
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                        {/* Kerala */}
                        <button
                            onClick={() => updatePref('theme', 'kerala')}
                            style={{
                                padding: '16px 14px',
                                borderRadius: 'var(--radius-md)',
                                border: theme === 'kerala'
                                    ? '2px solid #c8a951'
                                    : '1px solid var(--glass-border)',
                                background: theme === 'kerala'
                                    ? 'rgba(200,169,81,0.08)'
                                    : 'var(--glass-hover)',
                                cursor: 'pointer',
                                textAlign: 'center',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <div style={{ fontSize: 28, marginBottom: 6 }}>🏛️</div>
                            <div
                                style={{
                                    fontSize: 14,
                                    fontWeight: 600,
                                    color: theme === 'kerala' ? '#c8a951' : 'var(--text-primary)',
                                    fontFamily: "'Noto Sans Malayalam', sans-serif",
                                }}
                            >
                                കേരള
                            </div>
                            <div
                                style={{
                                    fontSize: 10,
                                    color: 'var(--text-tertiary)',
                                    fontFamily: "'Inter', sans-serif",
                                    marginTop: 2,
                                }}
                            >
                                Apple × Kerala
                            </div>
                            {/* Color preview dots */}
                            <div style={{ display: 'flex', gap: 4, justifyContent: 'center', marginTop: 8 }}>
                                <div style={{ width: 12, height: 12, borderRadius: '50%', background: '#1a1410', border: '1px solid rgba(255,255,255,0.1)' }} />
                                <div style={{ width: 12, height: 12, borderRadius: '50%', background: '#c8a951' }} />
                                <div style={{ width: 12, height: 12, borderRadius: '50%', background: '#0d9488' }} />
                            </div>
                        </button>

                        {/* Betelgeuse */}
                        <button
                            onClick={() => updatePref('theme', 'betelgeuse')}
                            style={{
                                padding: '16px 14px',
                                borderRadius: 'var(--radius-md)',
                                border: theme === 'betelgeuse'
                                    ? '2px solid #0a84ff'
                                    : '1px solid var(--glass-border)',
                                background: theme === 'betelgeuse'
                                    ? 'rgba(10,132,255,0.08)'
                                    : 'var(--glass-hover)',
                                cursor: 'pointer',
                                textAlign: 'center',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <div style={{ fontSize: 28, marginBottom: 6 }}>🍎</div>
                            <div
                                style={{
                                    fontSize: 14,
                                    fontWeight: 600,
                                    color: theme === 'betelgeuse' ? '#0a84ff' : 'var(--text-primary)',
                                    fontFamily: "'Inter', sans-serif",
                                }}
                            >
                                Betelgeuse
                            </div>
                            <div
                                style={{
                                    fontSize: 10,
                                    color: 'var(--text-tertiary)',
                                    fontFamily: "'Inter', sans-serif",
                                    marginTop: 2,
                                }}
                            >
                                Pure Apple
                            </div>
                            <div style={{ display: 'flex', gap: 4, justifyContent: 'center', marginTop: 8 }}>
                                <div style={{ width: 12, height: 12, borderRadius: '50%', background: '#000000', border: '1px solid rgba(255,255,255,0.1)' }} />
                                <div style={{ width: 12, height: 12, borderRadius: '50%', background: '#0a84ff' }} />
                                <div style={{ width: 12, height: 12, borderRadius: '50%', background: '#30d158' }} />
                            </div>
                        </button>
                    </div>
                </Section>

                {/* ── Mode ───────────────────────────────────────── */}
                <Section title={theme === 'kerala' ? 'രാത്രി / പകൽ' : 'Appearance'}>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                        <button
                            onClick={() => updatePref('mode', 'dark')}
                            style={{
                                padding: '14px',
                                borderRadius: 'var(--radius-md)',
                                border: mode === 'dark'
                                    ? '2px solid var(--accent-primary)'
                                    : '1px solid var(--glass-border)',
                                background: mode === 'dark' ? 'var(--accent-glow)' : 'var(--glass-hover)',
                                cursor: 'pointer',
                                textAlign: 'center',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <div style={{ fontSize: 24, marginBottom: 4 }}>🌙</div>
                            <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)', fontFamily: 'var(--font-ml)' }}>
                                {theme === 'kerala' ? 'ഇരുണ്ട' : 'Dark'}
                            </div>
                        </button>
                        <button
                            onClick={() => updatePref('mode', 'light')}
                            style={{
                                padding: '14px',
                                borderRadius: 'var(--radius-md)',
                                border: mode === 'light'
                                    ? '2px solid var(--accent-primary)'
                                    : '1px solid var(--glass-border)',
                                background: mode === 'light' ? 'var(--accent-glow)' : 'var(--glass-hover)',
                                cursor: 'pointer',
                                textAlign: 'center',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <div style={{ fontSize: 24, marginBottom: 4 }}>☀️</div>
                            <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--text-primary)', fontFamily: 'var(--font-ml)' }}>
                                {theme === 'kerala' ? 'തെളിച്ചം' : 'Light'}
                            </div>
                        </button>
                    </div>
                </Section>

                {/* ── Font Size ──────────────────────────────────── */}
                <Section title={theme === 'kerala' ? 'അക്ഷര വലിപ്പം' : 'Text Size'}>
                    <div
                        style={{
                            padding: '14px',
                            borderRadius: 'var(--radius-md)',
                            background: 'var(--glass-hover)',
                            border: '1px solid var(--glass-border)',
                        }}
                    >
                        <div
                            style={{
                                display: 'flex',
                                justifyContent: 'space-between',
                                marginBottom: 10,
                                fontSize: 13,
                                color: 'var(--text-secondary)',
                                fontFamily: "'Inter', sans-serif",
                            }}
                        >
                            <span style={{ fontSize: 12 }}>A</span>
                            <span style={{ fontWeight: 600 }}>{fontScale}%</span>
                            <span style={{ fontSize: 18 }}>A</span>
                        </div>
                        <input
                            type="range"
                            min={100}
                            max={150}
                            step={10}
                            value={fontScale}
                            onChange={(e) => updatePref('fontScale', Number(e.target.value))}
                            style={{
                                width: '100%',
                                accentColor: 'var(--accent-primary)',
                                cursor: 'pointer',
                            }}
                        />
                    </div>
                </Section>

                {/* ── Accessibility ──────────────────────────────── */}
                <Section title={theme === 'kerala' ? 'പ്രാപ്യത' : 'Accessibility'}>
                    <Toggle
                        label="High Contrast"
                        labelMl={theme === 'kerala' ? 'ഉയർന്ന ദൃശ്യതീവ്രത' : undefined}
                        checked={highContrast}
                        onChange={(v) => updatePref('highContrast', v)}
                    />
                    <Toggle
                        label="Reduced Motion"
                        labelMl={theme === 'kerala' ? 'ചലന കുറവ്' : undefined}
                        checked={reducedMotion}
                        onChange={(v) => updatePref('reducedMotion', v)}
                    />
                    <Toggle
                        label="Large Touch Targets"
                        labelMl={theme === 'kerala' ? 'വലിയ ബട്ടണുകൾ' : undefined}
                        checked={largeTargets}
                        onChange={(v) => updatePref('largeTargets', v)}
                    />
                    <Toggle
                        label="Screen Reader Mode"
                        labelMl={theme === 'kerala' ? 'സ്ക്രീൻ റീഡർ' : undefined}
                        checked={screenReader}
                        onChange={(v) => updatePref('screenReader', v)}
                    />
                </Section>

                {/* Info */}
                <div
                    style={{
                        padding: '12px 14px',
                        borderRadius: 'var(--radius-sm)',
                        background: 'var(--glass-hover)',
                        border: '1px solid var(--glass-border)',
                        fontSize: 12,
                        color: 'var(--text-tertiary)',
                        lineHeight: 1.6,
                        fontFamily: "'Inter', sans-serif",
                    }}
                >
                    {theme === 'kerala'
                        ? '📋 ക്രമീകരണങ്ങൾ ബ്രൗസറിൽ സേവ് ചെയ്യും — അടുത്ത തവണ ലോഡ് ചെയ്യുമ്പോൾ ഇതേ ക്രമീകരണങ്ങൾ ഉണ്ടാകും.'
                        : '📋 Settings are saved in your browser and will persist across sessions.'}
                </div>
            </div>
        </>
    );
}
