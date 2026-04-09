'use client';

/**
 * ProfileDrawer — Theme-aware slide-out user profile form
 */

import { useState } from 'react';
import { useTheme } from '../contexts/ThemeContext';

export default function ProfileDrawer({ open, onClose, profile, onSave }) {
    const { theme } = useTheme();
    const isKerala = theme === 'kerala';

    const [form, setForm] = useState(profile || {
        name: '',
        age: '',
        gender: 'male',
        district: '',
        panchayat: '',
        income_category: 'APL',
        caste_category: 'General',
        is_disabled: false,
        is_widow: false,
    });

    const handleChange = (key, value) => {
        setForm((prev) => ({ ...prev, [key]: value }));
    };

    const handleSave = () => {
        onSave(form);
        onClose();
    };

    if (!open) return null;

    const Field = ({ label, children }) => (
        <div style={{ marginBottom: 16 }}>
            <label
                style={{
                    display: 'block',
                    fontSize: 12,
                    fontWeight: 500,
                    color: 'var(--text-tertiary)',
                    marginBottom: 6,
                    fontFamily: 'var(--font-ml)',
                }}
            >
                {label}
            </label>
            {children}
        </div>
    );

    const inputStyle = {
        width: '100%',
        padding: '10px 14px',
        borderRadius: 'var(--radius-sm)',
        border: '1px solid var(--glass-border)',
        background: 'var(--glass-hover)',
        color: 'var(--text-primary)',
        fontSize: 14,
        fontFamily: 'var(--font-ml)',
        outline: 'none',
        transition: 'border-color 0.2s ease',
    };

    const districts = [
        'Thiruvananthapuram', 'Kollam', 'Pathanamthitta', 'Alappuzha',
        'Kottayam', 'Idukki', 'Ernakulam', 'Thrissur', 'Palakkad',
        'Malappuram', 'Kozhikode', 'Wayanad', 'Kannur', 'Kasaragod',
    ];

    return (
        <>
            <div
                onClick={onClose}
                className="animate-fade-in"
                style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 60 }}
            />

            <div
                className="animate-slide-right"
                style={{
                    position: 'fixed',
                    right: 0,
                    top: 0,
                    bottom: 0,
                    width: 'min(380px, 90vw)',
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
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
                    <h2 style={{ fontSize: 18, fontWeight: 600, fontFamily: 'var(--font-ml)' }} className="text-gradient-accent">
                        {isKerala ? 'പ്രൊഫൈൽ' : 'Profile'}
                    </h2>
                    <button
                        onClick={onClose}
                        style={{
                            width: 32, height: 32, borderRadius: 8,
                            border: '1px solid var(--glass-border)',
                            background: 'var(--glass-hover)',
                            color: 'var(--text-secondary)',
                            fontSize: 14, cursor: 'pointer',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                        }}
                    >
                        ✕
                    </button>
                </div>

                <p style={{ fontSize: 13, color: 'var(--text-tertiary)', marginBottom: 20, lineHeight: 1.5, fontFamily: 'var(--font-ml)' }}>
                    {isKerala
                        ? 'നിങ്ങളുടെ വിവരങ്ങൾ രേഖപ്പെടുത്തിയാൽ, നിങ്ങൾക്ക് യോഗ്യതയുള്ള പദ്ധതികൾ കണ്ടെത്താം.'
                        : 'Fill in your details to find schemes you may be eligible for.'}
                </p>

                <Field label={isKerala ? 'പേര് (Name)' : 'Name'}>
                    <input style={inputStyle} value={form.name} onChange={(e) => handleChange('name', e.target.value)} placeholder="Full name" />
                </Field>

                <Field label={isKerala ? 'പ്രായം (Age)' : 'Age'}>
                    <input style={inputStyle} type="number" value={form.age} onChange={(e) => handleChange('age', e.target.value)} placeholder="Age" min={1} max={120} />
                </Field>

                <Field label={isKerala ? 'ലിംഗം (Gender)' : 'Gender'}>
                    <select style={inputStyle} value={form.gender} onChange={(e) => handleChange('gender', e.target.value)}>
                        <option value="male">{isKerala ? 'Male / പുരുഷൻ' : 'Male'}</option>
                        <option value="female">{isKerala ? 'Female / സ്ത്രീ' : 'Female'}</option>
                        <option value="other">{isKerala ? 'Other / മറ്റ്' : 'Other'}</option>
                    </select>
                </Field>

                <Field label={isKerala ? 'ജില്ല (District)' : 'District'}>
                    <select style={inputStyle} value={form.district} onChange={(e) => handleChange('district', e.target.value)}>
                        <option value="">Select district</option>
                        {districts.map((d) => (<option key={d} value={d}>{d}</option>))}
                    </select>
                </Field>

                <Field label={isKerala ? 'പഞ്ചായത്ത് (Panchayat)' : 'Panchayat / Municipality'}>
                    <input style={inputStyle} value={form.panchayat} onChange={(e) => handleChange('panchayat', e.target.value)} placeholder="Panchayat / Municipality" />
                </Field>

                <Field label={isKerala ? 'വരുമാന വിഭാഗം (Income)' : 'Income Category'}>
                    <select style={inputStyle} value={form.income_category} onChange={(e) => handleChange('income_category', e.target.value)}>
                        <option value="BPL">{isKerala ? 'BPL (ദാരിദ്ര്യരേഖ)' : 'BPL (Below Poverty Line)'}</option>
                        <option value="APL">APL</option>
                        <option value="EWS">{isKerala ? 'EWS (സാമ്പത്തിക ദുർബല)' : 'EWS (Economically Weaker)'}</option>
                    </select>
                </Field>

                <Field label={isKerala ? 'ജാതി വിഭാഗം (Category)' : 'Social Category'}>
                    <select style={inputStyle} value={form.caste_category} onChange={(e) => handleChange('caste_category', e.target.value)}>
                        <option value="General">General</option>
                        <option value="OBC">OBC</option>
                        <option value="SC">SC</option>
                        <option value="ST">ST</option>
                    </select>
                </Field>

                <div style={{ display: 'flex', gap: 16, marginBottom: 20 }}>
                    <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-secondary)', cursor: 'pointer', fontFamily: 'var(--font-ml)' }}>
                        <input type="checkbox" checked={form.is_disabled} onChange={(e) => handleChange('is_disabled', e.target.checked)} style={{ accentColor: 'var(--accent-primary)' }} />
                        {isKerala ? 'ഭിന്നശേഷി' : 'Disabled'}
                    </label>
                    <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-secondary)', cursor: 'pointer', fontFamily: 'var(--font-ml)' }}>
                        <input type="checkbox" checked={form.is_widow} onChange={(e) => handleChange('is_widow', e.target.checked)} style={{ accentColor: 'var(--accent-primary)' }} />
                        {isKerala ? 'വിധവ' : 'Widow'}
                    </label>
                </div>

                <button
                    onClick={handleSave}
                    style={{
                        width: '100%',
                        padding: '14px',
                        borderRadius: 'var(--radius-md)',
                        border: 'none',
                        background: `linear-gradient(135deg, var(--accent-primary), var(--accent-bright))`,
                        color: 'var(--text-inverse)',
                        fontSize: 15,
                        fontWeight: 600,
                        fontFamily: 'var(--font-ml)',
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                        boxShadow: 'var(--shadow-accent)',
                    }}
                >
                    {isKerala ? 'സേവ് ചെയ്യുക' : 'Save Profile'}
                </button>
            </div>
        </>
    );
}
