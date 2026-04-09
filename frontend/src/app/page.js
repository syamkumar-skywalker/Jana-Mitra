'use client';

/**
 * Jana Mitra — Main Chat Page
 * Dual theme: Kerala (Apple × God's Own Country) | Betelgeuse (Pure Apple)
 * With light/dark mode and accessibility features
 */

import { useState, useRef, useEffect, useCallback } from 'react';
import { ThemeProvider, useTheme } from './contexts/ThemeContext';
import Header from './components/Header';
import MessageBubble from './components/MessageBubble';
import ChatInput from './components/ChatInput';
import ProfileDrawer from './components/ProfileDrawer';
import SettingsDrawer from './components/SettingsDrawer';
import ErrorBoundary from './components/ErrorBoundary';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

function now() {
  return new Date().toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
}

// ── Inner App (needs ThemeProvider above it) ──────────────────

function ChatApp() {
  const { theme, mounted, appLanguage } = useTheme();
  const isKerala = theme === 'kerala';
  const isMalayalam = appLanguage === 'ml';

  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [profile, setProfile] = useState(null);
  const messagesEndRef = useRef(null);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Hide content until theme is loaded from localStorage
  if (!mounted) {
    return (
      <div style={{ minHeight: '100dvh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column' }}>
        {/* Loading skeleton */}
        <div style={{ height: 64, background: 'var(--bg-secondary)', borderBottom: '1px solid var(--glass-border)' }} />
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16, padding: 40 }}>
          <div className="shimmer" style={{ width: 72, height: 72, borderRadius: 20 }} />
          <div className="shimmer" style={{ width: 160, height: 24, borderRadius: 8 }} />
          <div className="shimmer" style={{ width: 280, height: 16, borderRadius: 6 }} />
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, width: '100%', maxWidth: 340, marginTop: 16 }}>
            {[...Array(6)].map((_, i) => (
              <div key={i} className="shimmer" style={{ height: 52, borderRadius: 14 }} />
            ))}
          </div>
        </div>
      </div>
    );
  }

  // ── Suggestion chips (language-aware) ─────────────────────────

  const SUGGESTIONS = isMalayalam ? [
    { emoji: '👴', text: 'വൃദ്ധജന പെൻഷൻ', en: 'Old age pension' },
    { emoji: '🏠', text: 'LIFE Mission വീട്', en: 'Free housing' },
    { emoji: '💊', text: 'ആയുഷ്മാൻ ഭാരത്', en: 'Health insurance' },
    { emoji: '🌾', text: 'PM KISAN ആനുകൂല്യം', en: 'Farm income support' },
    { emoji: '📋', text: 'RTI ഫയൽ ചെയ്യണം', en: 'File RTI application' },
    { emoji: '🏭', text: 'MSME രജിസ്ട്രേഷൻ', en: 'MSME registration' },
  ] : [
    { emoji: '👴', text: 'Old age pension', en: 'Govt pension schemes' },
    { emoji: '🏠', text: 'Housing schemes', en: 'PM Awas & LIFE Mission' },
    { emoji: '💊', text: 'Health insurance', en: 'Ayushman Bharat' },
    { emoji: '🌾', text: 'Farm income support', en: 'PM KISAN benefits' },
    { emoji: '📋', text: 'File RTI application', en: 'Right to Information' },
    { emoji: '🏭', text: 'MSME registration', en: 'Start a business' },
  ];

  // ── Send text ──────────────────────────────────────────────

  const sendMessage = async (text) => {
    if (!text.trim() || loading) return;

    const userMsg = { role: 'user', content: text, timestamp: now() };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const body = {
        message: text,
        user_profile: profile || undefined,
        conversation_history: messages.slice(-6).map((m) => ({
          role: m.role, content: m.content,
        })),
        language: appLanguage,
      };

      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();

      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: data.response_text || (isKerala
          ? 'ക്ഷമിക്കണം, ഒരു പിശക് സംഭവിച്ചു.'
          : 'Sorry, an error occurred.'),
        timestamp: now(),
        sources: data.sources || [],
        schemes: data.schemes_found || [],
        tier: data.retrieval_tier_used || '',
        agent: data.agent_used || '',
        rti_generated: data.rti_generated || false,
        rti_document_id: data.rti_document_id || null,
      }]);

      if (data.response_audio_base64) {
        const audio = new Audio(`data:audio/wav;base64,${data.response_audio_base64}`);
        audio.play().catch(() => { });
      }
    } catch (err) {
      console.error('Chat error:', err);
      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: isMalayalam
          ? 'സെർവറിലേക്ക് കണക്ട് ചെയ്യാൻ കഴിയുന്നില്ല. ദയവായി വീണ്ടും ശ്രമിക്കുക.'
          : 'Cannot connect to server. Please try again.',
        timestamp: now(), sources: [], schemes: [],
      }]);
    } finally {
      setLoading(false);
    }
  };

  // ── Send voice ─────────────────────────────────────────────

  const sendVoice = async (audioBase64) => {
    if (loading) return;

    setMessages((prev) => [...prev, {
      role: 'user',
      content: '🎙️ ' + (isMalayalam ? 'ശബ്ദ സന്ദേശം...' : 'Voice message...'),
      timestamp: now(),
    }]);
    setLoading(true);

    try {
      const body = {
        message: '',
        audio_base64: audioBase64,
        user_profile: profile || undefined,
        conversation_history: messages.slice(-6).map((m) => ({
          role: m.role, content: m.content,
        })),
        language: appLanguage,
      };

      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();

      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: data.response_text || (isKerala
          ? 'ക്ഷമിക്കണം, ഒരു പിശക് സംഭവിച്ചു.'
          : 'Sorry, an error occurred.'),
        timestamp: now(),
        sources: data.sources || [],
        schemes: data.schemes_found || [],
        tier: data.retrieval_tier_used || '',
        agent: data.agent_used || '',
      }]);

      if (data.response_audio_base64) {
        const audio = new Audio(`data:audio/wav;base64,${data.response_audio_base64}`);
        audio.play().catch(() => { });
      }
    } catch (err) {
      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: isMalayalam
          ? 'ശബ്ദ സന്ദേശം പ്രോസസ് ചെയ്യാൻ കഴിയുന്നില്ല.'
          : 'Unable to process voice message.',
        timestamp: now(),
      }]);
    } finally {
      setLoading(false);
    }
  };

  // ── Welcome Screen ─────────────────────────────────────────

  const WelcomeScreen = () => (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        flex: 1,
        padding: '40px 20px',
        textAlign: 'center',
        minHeight: '60vh',
      }}
    >
      <div
        className="animate-fade-in"
        style={{
          width: 72, height: 72,
          borderRadius: isKerala ? 20 : 16,
          background: `linear-gradient(135deg, var(--accent-glow), transparent)`,
          border: '1px solid var(--glass-border)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 36, marginBottom: 20,
          boxShadow: 'var(--shadow-accent)',
        }}
      >
        {isKerala ? '🏛️' : '🍎'}
      </div>

      <h2
        className="animate-fade-in text-gradient-accent"
        style={{
          fontSize: 28, fontWeight: 600,
          fontFamily: 'var(--font-ml)',
          marginBottom: 8,
          animationDelay: '0.1s',
        }}
      >
        {isMalayalam ? 'ജന മിത്ര' : 'Jana Mitra'}
      </h2>

      <p
        className="animate-fade-in"
        style={{
          fontSize: 14, color: 'var(--text-tertiary)',
          maxWidth: 340, lineHeight: 1.6,
          fontFamily: 'var(--font-ml)',
          animationDelay: '0.2s', marginBottom: 32,
        }}
      >
        {isMalayalam
          ? 'സർക്കാർ പദ്ധതികൾ, പെൻഷൻ, RTI, ബിസിനസ് സഹായം — എല്ലാ ചോദ്യങ്ങൾക്കും ഞാൻ ഇവിടെയുണ്ട്.'
          : 'Government schemes, pensions, RTI, business assistance — I\'m here for all your questions.'}
      </p>

      <div
        className="animate-fade-in"
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
          gap: 10, width: '100%', maxWidth: 500,
          animationDelay: '0.3s',
        }}
      >
        {SUGGESTIONS.map((s, i) => (
          <button
            key={i}
            onClick={() => sendMessage(s.text)}
            style={{
              padding: '12px 16px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--glass-border)',
              background: 'var(--glass-hover)',
              color: 'var(--text-primary)',
              fontSize: 13, fontFamily: 'var(--font-ml)',
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              textAlign: 'left',
              display: 'flex', alignItems: 'center', gap: 10,
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'var(--accent-glow)';
              e.currentTarget.style.borderColor = 'var(--accent-primary)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'var(--glass-hover)';
              e.currentTarget.style.borderColor = 'var(--glass-border)';
            }}
          >
            <span style={{ fontSize: 20, flexShrink: 0 }}>{s.emoji}</span>
            <div>
              <div style={{ fontWeight: 500 }}>{s.text}</div>
              <div style={{ fontSize: 11, color: 'var(--text-tertiary)', fontFamily: "'Inter', sans-serif", marginTop: 2 }}>
                {s.en}
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );

  // ── Typing Indicator ───────────────────────────────────────

  const TypingIndicator = () => (
    <div className="animate-fade-in" style={{ display: 'flex', justifyContent: 'flex-start', padding: '4px 0' }}>
      <div
        style={{
          padding: '14px 18px',
          borderRadius: '18px 18px 18px 6px',
          background: 'var(--glass-bg)',
          border: '1px solid var(--glass-border)',
          borderLeft: '3px solid var(--accent-primary)',
          backdropFilter: 'blur(16px)',
        }}
      >
        <div style={{ fontSize: 11, fontFamily: "'Inter', sans-serif", color: 'var(--scheme-bright)', marginBottom: 6, fontWeight: 500, letterSpacing: '0.3px', textTransform: 'uppercase' }}>
          {isMalayalam ? 'ജന മിത്ര' : 'Jana Mitra'}
        </div>
        <div className="typing-indicator"><span /><span /><span /></div>
      </div>
    </div>
  );

  // ── Render ─────────────────────────────────────────────────

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100dvh', position: 'relative' }}>
      <Header
        onProfileToggle={() => { setProfileOpen(!profileOpen); setSettingsOpen(false); }}
        onSettingsToggle={() => { setSettingsOpen(!settingsOpen); setProfileOpen(false); }}
        profileOpen={profileOpen}
      />

      <main className="hide-scrollbar" style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column' }}>
        <div style={{ maxWidth: 900, margin: '0 auto', width: '100%', padding: '12px 16px', flex: 1, display: 'flex', flexDirection: 'column' }}>
          {messages.length === 0 ? (
            <WelcomeScreen />
          ) : (
            <>
              {messages.map((msg, i) => (
                <MessageBubble key={i} message={msg} isLast={i === messages.length - 1} />
              ))}
              {loading && <TypingIndicator />}
            </>
          )}
          <div ref={messagesEndRef} />
        </div>
      </main>

      <ChatInput onSend={sendMessage} onVoice={sendVoice} loading={loading} />

      <ProfileDrawer open={profileOpen} onClose={() => setProfileOpen(false)} profile={profile} onSave={setProfile} />
      <SettingsDrawer open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  );
}

// ── Export with ThemeProvider wrapper ──────────────────────────

export default function Home() {
  return (
    <ThemeProvider>
      <ErrorBoundary>
        <ChatApp />
      </ErrorBoundary>
    </ThemeProvider>
  );
}
