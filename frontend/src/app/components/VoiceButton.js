'use client';

/**
 * VoiceButton — Theme-aware microphone button
 * Kerala: gold gradient | Betelgeuse: blue gradient
 */

import { useState, useRef, useCallback } from 'react';

export default function VoiceButton({ onAudioReady, disabled }) {
    const [recording, setRecording] = useState(false);
    const [duration, setDuration] = useState(0);
    const mediaRecorder = useRef(null);
    const chunks = useRef([]);
    const timerRef = useRef(null);

    const startRecording = useCallback(async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            const recorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
            chunks.current = [];

            recorder.ondataavailable = (e) => {
                if (e.data.size > 0) chunks.current.push(e.data);
            };

            recorder.onstop = async () => {
                const blob = new Blob(chunks.current, { type: 'audio/webm' });
                const reader = new FileReader();
                reader.onloadend = () => {
                    const base64 = reader.result.split(',')[1];
                    onAudioReady?.(base64);
                };
                reader.readAsDataURL(blob);
                stream.getTracks().forEach(t => t.stop());
                clearInterval(timerRef.current);
                setDuration(0);
            };

            mediaRecorder.current = recorder;
            recorder.start(250);
            setRecording(true);

            let d = 0;
            timerRef.current = setInterval(() => {
                d += 1;
                setDuration(d);
                if (d >= 30) stopRecording();
            }, 1000);
        } catch (err) {
            console.error('Microphone access denied:', err);
        }
    }, [onAudioReady]);

    const stopRecording = useCallback(() => {
        if (mediaRecorder.current && recording) {
            mediaRecorder.current.stop();
            setRecording(false);
            clearInterval(timerRef.current);
        }
    }, [recording]);

    const formatTime = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

    return (
        <div style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: 8 }}>
            {recording && (
                <span
                    className="animate-fade-in"
                    style={{
                        fontSize: 12,
                        fontFamily: "'Inter', sans-serif",
                        color: 'var(--accent-bright)',
                        fontVariantNumeric: 'tabular-nums',
                    }}
                >
                    {formatTime(duration)}
                </span>
            )}

            {recording && (
                <>
                    <div
                        style={{
                            position: 'absolute',
                            right: 0,
                            width: 48,
                            height: 48,
                            borderRadius: '50%',
                            border: `2px solid var(--accent-glow)`,
                            animation: 'pulse-ring 1.5s ease-out infinite',
                            pointerEvents: 'none',
                        }}
                    />
                    <div
                        style={{
                            position: 'absolute',
                            right: 0,
                            width: 48,
                            height: 48,
                            borderRadius: '50%',
                            border: `2px solid var(--accent-glow)`,
                            animation: 'pulse-ring 1.5s ease-out 0.5s infinite',
                            pointerEvents: 'none',
                        }}
                    />
                </>
            )}

            <button
                onClick={recording ? stopRecording : startRecording}
                disabled={disabled}
                aria-label={recording ? 'Stop recording' : 'Start voice input'}
                style={{
                    width: 44,
                    height: 44,
                    borderRadius: '50%',
                    border: 'none',
                    background: recording
                        ? 'linear-gradient(135deg, #ef4444, #dc2626)'
                        : 'linear-gradient(135deg, var(--accent-primary), var(--accent-bright))',
                    color: recording ? 'white' : 'var(--text-inverse)',
                    fontSize: recording ? 16 : 20,
                    cursor: disabled ? 'not-allowed' : 'pointer',
                    opacity: disabled ? 0.5 : 1,
                    transition: 'all 0.3s var(--ease-spring)',
                    transform: recording ? 'scale(1.1)' : 'scale(1)',
                    boxShadow: recording
                        ? '0 0 20px rgba(239,68,68,0.4)'
                        : 'var(--shadow-accent)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    position: 'relative',
                    zIndex: 1,
                    flexShrink: 0,
                }}
            >
                {recording ? '■' : '🎙️'}
            </button>
        </div>
    );
}
