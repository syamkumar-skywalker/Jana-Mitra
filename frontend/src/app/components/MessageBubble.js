'use client';

/**
 * MessageBubble — Theme-aware chat message with markdown rendering
 * Uses CSS variables for all colors — adapts to Kerala/Betelgeuse and Light/Dark
 */

import { useState, useMemo } from 'react';
import SchemeCard from './SchemeCard';
import SourceList from './SourceList';

/**
 * Lightweight inline markdown → JSX renderer
 * Supports: **bold**, *italic*, `code`, [links](url), bullet/numbered lists
 */
function renderMarkdown(text) {
    if (!text) return null;

    const lines = text.split('\n');
    const elements = [];
    let listItems = [];
    let listType = null; // 'ul' | 'ol'
    let key = 0;

    const flushList = () => {
        if (listItems.length > 0) {
            const Tag = listType === 'ol' ? 'ol' : 'ul';
            elements.push(
                <Tag key={`list-${key++}`} style={{
                    margin: '6px 0', paddingLeft: 20,
                    listStyleType: listType === 'ol' ? 'decimal' : 'disc',
                }}>
                    {listItems.map((li, i) => (
                        <li key={i} style={{ marginBottom: 2 }}>{renderInline(li)}</li>
                    ))}
                </Tag>
            );
            listItems = [];
            listType = null;
        }
    };

    for (const line of lines) {
        // Bullet list: - item or • item or * item (but not **bold**)
        const bulletMatch = line.match(/^\s*[-•]\s+(.+)/);
        const starBulletMatch = !line.match(/^\s*\*\*/) && line.match(/^\s*\*\s+(.+)/);
        // Numbered list: 1. item
        const numMatch = line.match(/^\s*\d+\.\s+(.+)/);

        if (bulletMatch || starBulletMatch) {
            if (listType === 'ol') flushList();
            listType = 'ul';
            listItems.push((bulletMatch || starBulletMatch)[1]);
        } else if (numMatch) {
            if (listType === 'ul') flushList();
            listType = 'ol';
            listItems.push(numMatch[1]);
        } else {
            flushList();
            if (line.trim() === '') {
                elements.push(<br key={`br-${key++}`} />);
            } else {
                elements.push(
                    <span key={`line-${key++}`}>
                        {renderInline(line)}
                        {'\n'}
                    </span>
                );
            }
        }
    }
    flushList();
    return elements;
}

/** Parse inline markdown: **bold**, *italic*, `code`, [text](url) */
function renderInline(text) {
    if (!text) return null;

    // Split by inline patterns — order matters
    const parts = [];
    let remaining = text;
    let partKey = 0;

    const patterns = [
        // **bold**
        { regex: /\*\*(.+?)\*\*/, render: (m) => <strong key={`b-${partKey++}`} style={{ fontWeight: 600 }}>{m[1]}</strong> },
        // `code`
        {
            regex: /`([^`]+)`/, render: (m) => (
                <code key={`c-${partKey++}`} style={{
                    background: 'var(--glass-hover)',
                    border: '1px solid var(--glass-border)',
                    padding: '1px 5px',
                    borderRadius: 4,
                    fontSize: '0.9em',
                    fontFamily: "'SF Mono', 'Fira Code', monospace",
                }}>{m[1]}</code>
            )
        },
        // *italic* (but not **)
        { regex: /(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)/, render: (m) => <em key={`i-${partKey++}`}>{m[1]}</em> },
        // [text](url)
        {
            regex: /\[([^\]]+)\]\(([^)]+)\)/, render: (m) => (
                <a key={`a-${partKey++}`} href={m[2]} target="_blank" rel="noopener noreferrer"
                    style={{ color: 'var(--scheme-bright)', textDecoration: 'underline', textUnderlineOffset: 2 }}
                >{m[1]}</a>
            )
        },
    ];

    // Simple iterative parse
    while (remaining.length > 0) {
        let earliest = null;
        let earliestIdx = Infinity;
        let earliestPattern = null;

        for (const p of patterns) {
            const match = remaining.match(p.regex);
            if (match && match.index < earliestIdx) {
                earliest = match;
                earliestIdx = match.index;
                earliestPattern = p;
            }
        }

        if (earliest && earliestPattern) {
            if (earliestIdx > 0) {
                parts.push(remaining.slice(0, earliestIdx));
            }
            parts.push(earliestPattern.render(earliest));
            remaining = remaining.slice(earliestIdx + earliest[0].length);
        } else {
            parts.push(remaining);
            break;
        }
    }

    return parts.length === 1 ? parts[0] : parts;
}

export default function MessageBubble({ message, isLast }) {
    const isUser = message.role === 'user';
    const renderedContent = useMemo(
        () => isUser ? message.content : renderMarkdown(message.content),
        [message.content, isUser]
    );

    return (
        <div
            className="animate-fade-in"
            style={{
                display: 'flex',
                justifyContent: isUser ? 'flex-end' : 'flex-start',
                padding: '4px 0',
                animationDelay: isLast ? '0.1s' : '0s',
            }}
        >
            <div
                style={{
                    maxWidth: isUser ? '80%' : '88%',
                    width: isUser ? 'auto' : undefined,
                    minWidth: 60,
                }}
            >
                {/* Main bubble */}
                <div
                    style={{
                        padding: '14px 18px',
                        borderRadius: isUser
                            ? '18px 18px 6px 18px'
                            : '18px 18px 18px 6px',
                        background: isUser
                            ? 'var(--user-bubble-bg)'
                            : 'var(--glass-bg)',
                        border: isUser
                            ? `1px solid var(--user-bubble-border)`
                            : '1px solid var(--glass-border)',
                        borderLeft: !isUser ? `3px solid var(--assistant-border-left)` : undefined,
                        backdropFilter: 'blur(16px)',
                        WebkitBackdropFilter: 'blur(16px)',
                        boxShadow: 'var(--shadow-sm)',
                    }}
                >
                    {/* Label */}
                    <div
                        style={{
                            fontSize: 11,
                            fontFamily: "'Inter', sans-serif",
                            color: isUser ? 'var(--accent-bright)' : 'var(--scheme-bright)',
                            marginBottom: 6,
                            fontWeight: 500,
                            letterSpacing: '0.3px',
                            textTransform: 'uppercase',
                        }}
                    >
                        {isUser ? 'You' : 'ജന മിത്ര'}
                    </div>

                    {/* Text content */}
                    <div
                        className={isUser ? undefined : 'markdown-content'}
                        style={{
                            fontSize: 15,
                            lineHeight: 1.7,
                            color: 'var(--text-primary)',
                            fontFamily: 'var(--font-ml)',
                            whiteSpace: isUser ? 'pre-wrap' : 'pre-wrap',
                            wordBreak: 'break-word',
                        }}
                    >
                        {renderedContent}
                    </div>

                    {/* Tier badge */}
                    {!isUser && message.tier && (
                        <div
                            style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: 4,
                                marginTop: 10,
                                padding: '3px 10px',
                                borderRadius: 'var(--radius-full)',
                                background: 'var(--scheme-glow)',
                                border: `1px solid rgba(var(--scheme-primary), 0.2)`,
                                fontSize: 11,
                                color: 'var(--scheme-bright)',
                                fontFamily: "'Inter', sans-serif",
                            }}
                        >
                            <span>🔍</span>
                            <span>{message.tier}</span>
                            {message.confidence > 0 && (
                                <span style={{ opacity: 0.7 }}>
                                    {Math.round(message.confidence * 100)}%
                                </span>
                            )}
                        </div>
                    )}
                </div>

                {/* Scheme cards */}
                {!isUser && message.schemes?.length > 0 && (
                    <div style={{ marginTop: 8, display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {message.schemes.map((scheme, i) => (
                            <SchemeCard key={i} scheme={scheme} />
                        ))}
                    </div>
                )}

                {/* Sources */}
                {!isUser && message.sources?.length > 0 && (
                    <SourceList sources={message.sources} />
                )}

                {/* RTI badge */}
                {!isUser && message.rti_generated && (
                    <div
                        className="animate-slide-up"
                        style={{
                            marginTop: 8,
                            padding: '10px 14px',
                            borderRadius: 'var(--radius-md)',
                            background: 'rgba(16,185,129,0.1)',
                            border: '1px solid rgba(16,185,129,0.2)',
                            fontSize: 13,
                            color: 'var(--success)',
                            fontFamily: 'var(--font-ml)',
                        }}
                    >
                        ✅ RTI അപേക്ഷ തയ്യാറായി — ID: {message.rti_document_id}
                    </div>
                )}

                {/* Timestamp */}
                <div
                    style={{
                        fontSize: 10,
                        color: 'var(--text-tertiary)',
                        marginTop: 4,
                        textAlign: isUser ? 'right' : 'left',
                        padding: '0 4px',
                        fontFamily: "'Inter', sans-serif",
                    }}
                >
                    {message.timestamp || ''}
                </div>
            </div>
        </div>
    );
}
