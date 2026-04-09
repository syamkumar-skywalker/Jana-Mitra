'use client';

/**
 * ErrorBoundary — Catches runtime errors and shows a friendly fallback UI
 * Uses theme-aware CSS variables for styling
 */

import { Component } from 'react';

export default class ErrorBoundary extends Component {
    constructor(props) {
        super(props);
        this.state = { hasError: false, error: null };
    }

    static getDerivedStateFromError(error) {
        return { hasError: true, error };
    }

    componentDidCatch(error, info) {
        console.error('ErrorBoundary caught:', error, info);
    }

    handleRetry = () => {
        this.setState({ hasError: false, error: null });
    };

    render() {
        if (this.state.hasError) {
            return (
                <div
                    style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        minHeight: '60vh',
                        padding: '40px 20px',
                        textAlign: 'center',
                    }}
                >
                    <div
                        style={{
                            width: 64,
                            height: 64,
                            borderRadius: 16,
                            background: 'rgba(239,68,68,0.1)',
                            border: '1px solid rgba(239,68,68,0.2)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: 28,
                            marginBottom: 20,
                        }}
                    >
                        ⚠️
                    </div>

                    <h2
                        style={{
                            fontSize: 20,
                            fontWeight: 600,
                            color: 'var(--text-primary)',
                            marginBottom: 8,
                            fontFamily: 'var(--font-ml)',
                        }}
                    >
                        Something went wrong
                    </h2>

                    <p
                        style={{
                            fontSize: 14,
                            color: 'var(--text-tertiary)',
                            maxWidth: 340,
                            lineHeight: 1.6,
                            marginBottom: 24,
                            fontFamily: "'Inter', sans-serif",
                        }}
                    >
                        An unexpected error occurred. Please try refreshing the page.
                    </p>

                    <button
                        onClick={this.handleRetry}
                        style={{
                            padding: '12px 28px',
                            borderRadius: 'var(--radius-md)',
                            border: 'none',
                            background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-bright))',
                            color: 'var(--text-inverse)',
                            fontSize: 14,
                            fontWeight: 600,
                            fontFamily: "'Inter', sans-serif",
                            cursor: 'pointer',
                            transition: 'all 0.2s ease',
                            boxShadow: 'var(--shadow-accent)',
                        }}
                    >
                        Try Again
                    </button>
                </div>
            );
        }

        return this.props.children;
    }
}
