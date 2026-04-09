'use client';

/**
 * ThemeContext — Global theme, mode, and accessibility state
 *
 * Themes: "kerala" (Apple × Kerala) | "betelgeuse" (Pure Apple liquid glass)
 * Modes:  "dark" | "light"
 * Accessibility: font scale, high contrast, reduced motion, large targets
 *
 * Persisted to localStorage. Applies data-theme / data-mode on <html>.
 */

import { createContext, useContext, useState, useEffect, useCallback } from 'react';

const ThemeContext = createContext(null);

const STORAGE_KEY = 'jana-mitra-prefs';

const DEFAULT_PREFS = {
    theme: 'kerala',       // 'kerala' | 'betelgeuse'
    mode: 'dark',          // 'dark' | 'light'
    appLanguage: 'ml',     // 'ml' | 'en'
    fontScale: 100,        // 100–150 (percent)
    highContrast: false,
    reducedMotion: false,
    largeTargets: false,
    screenReader: false,
};

function loadPrefs() {
    if (typeof window === 'undefined') return DEFAULT_PREFS;
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) return { ...DEFAULT_PREFS, ...JSON.parse(raw) };
    } catch { }
    return DEFAULT_PREFS;
}

function savePrefs(prefs) {
    if (typeof window === 'undefined') return;
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch { }
}

export function ThemeProvider({ children }) {
    const [prefs, setPrefs] = useState(DEFAULT_PREFS);
    const [mounted, setMounted] = useState(false);

    // Load from localStorage on mount
    useEffect(() => {
        setPrefs(loadPrefs());
        setMounted(true);
    }, []);

    // Apply to <html> attributes + save whenever prefs change
    useEffect(() => {
        if (!mounted) return;
        const root = document.documentElement;

        root.setAttribute('data-theme', prefs.theme);
        root.setAttribute('data-mode', prefs.mode);

        // Font scaling
        root.style.fontSize = `${prefs.fontScale}%`;

        // High contrast
        if (prefs.highContrast) {
            root.setAttribute('data-contrast', 'high');
        } else {
            root.removeAttribute('data-contrast');
        }

        // Reduced motion
        if (prefs.reducedMotion) {
            root.setAttribute('data-motion', 'reduced');
        } else {
            root.removeAttribute('data-motion');
        }

        // Large targets
        if (prefs.largeTargets) {
            root.setAttribute('data-targets', 'large');
        } else {
            root.removeAttribute('data-targets');
        }

        savePrefs(prefs);
    }, [prefs, mounted]);

    const updatePref = useCallback((key, value) => {
        setPrefs(prev => ({ ...prev, [key]: value }));
    }, []);

    const toggleMode = useCallback(() => {
        setPrefs(prev => ({ ...prev, mode: prev.mode === 'dark' ? 'light' : 'dark' }));
    }, []);

    const toggleTheme = useCallback(() => {
        setPrefs(prev => ({ ...prev, theme: prev.theme === 'kerala' ? 'betelgeuse' : 'kerala' }));
    }, []);

    const value = {
        ...prefs,
        mounted,
        updatePref,
        toggleMode,
        toggleTheme,
    };

    return (
        <ThemeContext.Provider value={value}>
            {children}
        </ThemeContext.Provider>
    );
}

export function useTheme() {
    const ctx = useContext(ThemeContext);
    if (!ctx) throw new Error('useTheme must be used within ThemeProvider');
    return ctx;
}
