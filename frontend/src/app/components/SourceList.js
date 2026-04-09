'use client';

/**
 * SourceList — Theme-aware collapsible source citations
 */

import { useState } from 'react';

export default function SourceList({ sources }) {
    const [open, setOpen] = useState(false);

    if (!sources || sources.length === 0) return null;

    return (
        <div style={{ marginTop: 8 }}>
            <button
                onClick={() => setOpen(!open)}
                style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6,
                    padding: '6px 12px',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--glass-border)',
                    background: 'var(--glass-hover)',
                    color: 'var(--text-tertiary)',
                    fontSize: 11,
                    fontFamily: "'Inter', sans-serif",
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    width: '100%',
                    justifyContent: 'space-between',
                }}
            >
                <span>📄 {sources.length} source{sources.length > 1 ? 's' : ''}</span>
                <span
                    style={{
                        transform: open ? 'rotate(180deg)' : 'rotate(0deg)',
                        transition: 'transform 0.2s ease',
                        fontSize: 10,
                    }}
                >
                    ▼
                </span>
            </button>

            {open && (
                <div
                    className="animate-fade-in"
                    style={{
                        marginTop: 4,
                        padding: '8px 12px',
                        borderRadius: 'var(--radius-sm)',
                        background: 'var(--glass-hover)',
                        border: '1px solid var(--glass-border)',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 6,
                    }}
                >
                    {sources.map((src, i) => (
                        <div key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: 8, fontSize: 12 }}>
                            <span style={{ color: 'var(--accent-dim)', flexShrink: 0 }}>•</span>
                            <div style={{ minWidth: 0 }}>
                                <span style={{ color: 'var(--text-secondary)', fontFamily: "'Inter', sans-serif" }}>
                                    {src.document || 'Source'}
                                </span>
                                {src.url && (
                                    <a
                                        href={src.url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        style={{
                                            display: 'block',
                                            color: 'var(--scheme-bright)',
                                            fontSize: 11,
                                            textDecoration: 'none',
                                            overflow: 'hidden',
                                            textOverflow: 'ellipsis',
                                            whiteSpace: 'nowrap',
                                            maxWidth: '100%',
                                        }}
                                    >
                                        {src.url}
                                    </a>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
