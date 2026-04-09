'use client';

/**
 * SchemeCard — Theme-aware scheme display
 * Uses CSS vars for scheme accent (teal in Kerala, green in Betelgeuse)
 */

export default function SchemeCard({ scheme }) {
    if (!scheme) return null;

    return (
        <div
            className="animate-slide-up"
            style={{
                padding: '14px 16px',
                borderRadius: 'var(--radius-md)',
                background: 'var(--scheme-glow)',
                border: `1px solid var(--scheme-glow)`,
                borderLeft: '3px solid var(--scheme-primary)',
            }}
        >
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                <span style={{ fontSize: 18 }}>🏛️</span>
                <div>
                    <h3
                        style={{
                            fontSize: 14,
                            fontWeight: 600,
                            color: 'var(--scheme-bright)',
                            fontFamily: 'var(--font-ml)',
                            lineHeight: 1.4,
                        }}
                    >
                        {scheme.name_malayalam || scheme.name_english}
                    </h3>
                    {scheme.name_malayalam && scheme.name_english && (
                        <p style={{ fontSize: 12, color: 'var(--text-tertiary)', fontFamily: "'Inter', sans-serif", marginTop: 2 }}>
                            {scheme.name_english}
                        </p>
                    )}
                </div>
            </div>

            {scheme.benefit && (
                <div style={{ marginTop: 8, fontSize: 13, color: 'var(--text-secondary)', fontFamily: 'var(--font-ml)', lineHeight: 1.5 }}>
                    💰 {scheme.benefit}
                </div>
            )}

            {scheme.eligibility_met?.length > 0 && (
                <div style={{ marginTop: 10, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {scheme.eligibility_met.map((criteria, i) => (
                        <span
                            key={i}
                            style={{
                                padding: '3px 10px',
                                borderRadius: 'var(--radius-full)',
                                background: 'var(--accent-glow)',
                                border: `1px solid var(--glass-border)`,
                                fontSize: 11,
                                color: 'var(--accent-bright)',
                                fontFamily: "'Inter', sans-serif",
                            }}
                        >
                            ✓ {criteria}
                        </span>
                    ))}
                </div>
            )}

            {scheme.apply_url && (
                <a
                    href={scheme.apply_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 6,
                        marginTop: 10,
                        padding: '6px 14px',
                        borderRadius: 'var(--radius-full)',
                        background: `linear-gradient(135deg, var(--scheme-primary), var(--scheme-bright))`,
                        color: 'white',
                        fontSize: 12,
                        fontWeight: 500,
                        fontFamily: "'Inter', sans-serif",
                        textDecoration: 'none',
                        transition: 'all 0.2s ease',
                        boxShadow: 'var(--shadow-sm)',
                    }}
                >
                    Apply Now →
                </a>
            )}
        </div>
    );
}
