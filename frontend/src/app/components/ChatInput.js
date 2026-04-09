'use client';

/**
 * ChatInput — Theme-aware text input bar with voice button
 */

import { useState, useRef } from 'react';
import VoiceButton from './VoiceButton';

export default function ChatInput({ onSend, onVoice, loading }) {
    const [text, setText] = useState('');
    const textareaRef = useRef(null);

    const handleSend = () => {
        const msg = text.trim();
        if (!msg || loading) return;
        onSend(msg);
        setText('');
        if (textareaRef.current) {
            textareaRef.current.style.height = '44px';
        }
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleInput = (e) => {
        setText(e.target.value);
        const el = e.target;
        el.style.height = '44px';
        el.style.height = Math.min(el.scrollHeight, 120) + 'px';
    };

    return (
        <div
            style={{
                position: 'sticky',
                bottom: 0,
                zIndex: 40,
                padding: '12px 16px',
                paddingBottom: 'max(12px, env(safe-area-inset-bottom))',
                background: 'var(--input-gradient)',
            }}
        >
            <div
                style={{
                    maxWidth: 900,
                    margin: '0 auto',
                    display: 'flex',
                    alignItems: 'flex-end',
                    gap: 10,
                    padding: '8px 8px 8px 16px',
                    borderRadius: 'var(--radius-xl)',
                    background: 'var(--glass-bg)',
                    backdropFilter: 'blur(24px)',
                    WebkitBackdropFilter: 'blur(24px)',
                    border: '1px solid var(--glass-border)',
                    boxShadow: 'var(--shadow-lg)',
                }}
            >
                <textarea
                    ref={textareaRef}
                    value={text}
                    onChange={handleInput}
                    onKeyDown={handleKeyDown}
                    placeholder="ചോദ്യം ഇവിടെ ടൈപ്പ് ചെയ്യുക..."
                    disabled={loading}
                    rows={1}
                    style={{
                        flex: 1,
                        background: 'transparent',
                        border: 'none',
                        outline: 'none',
                        color: 'var(--text-primary)',
                        fontSize: 15,
                        fontFamily: 'var(--font-ml)',
                        lineHeight: 1.5,
                        resize: 'none',
                        height: 44,
                        padding: '10px 0',
                        maxHeight: 120,
                    }}
                />

                <VoiceButton onAudioReady={onVoice} disabled={loading} />

                <button
                    onClick={handleSend}
                    disabled={!text.trim() || loading}
                    aria-label="Send message"
                    style={{
                        width: 44,
                        height: 44,
                        borderRadius: '50%',
                        border: 'none',
                        background: text.trim()
                            ? 'linear-gradient(135deg, var(--accent-primary), var(--accent-bright))'
                            : 'var(--bg-elevated)',
                        color: text.trim() ? 'var(--text-inverse)' : 'var(--text-tertiary)',
                        fontSize: 18,
                        cursor: text.trim() && !loading ? 'pointer' : 'default',
                        transition: 'all 0.3s var(--ease-spring)',
                        transform: text.trim() ? 'scale(1)' : 'scale(0.9)',
                        opacity: text.trim() ? 1 : 0.5,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                        boxShadow: text.trim() ? 'var(--shadow-accent)' : 'none',
                    }}
                >
                    ↑
                </button>
            </div>

            <div
                style={{
                    position: 'absolute',
                    top: 0,
                    left: '10%',
                    right: '10%',
                    height: 1,
                    background: `linear-gradient(90deg, transparent, var(--accent-glow), transparent)`,
                }}
            />
        </div>
    );
}
