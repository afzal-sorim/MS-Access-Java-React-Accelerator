import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './LoginPage.css';
import Access2JavaLogo from './Access2JavaLogo';
import MigrationHero from './MigrationHero';

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, socialLogin, user } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [parallax, setParallax] = useState({ x: 0, y: 0 });

  const handleMouseMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
    const y = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
    setParallax({ x, y });
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      await login(email, password, rememberMe);
      const from = location.state?.from?.pathname || '/wizard';
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || 'Invalid credentials. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSocialLogin = (provider) => {
    const GOOGLE_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID;
    const GITHUB_ID = import.meta.env.VITE_GITHUB_CLIENT_ID;

    const clientId = provider === 'google' ? GOOGLE_ID : GITHUB_ID;
    if (!clientId || clientId.startsWith('YOUR_') || clientId.includes('placeholder')) {
      const from = location.state?.from?.pathname || '/wizard';
      void socialLogin(provider, 'demo-code').then(() => {
        navigate(from, { replace: true });
      });
      return;
    }

    let url = '';
    const redirectUri = `${window.location.origin}/auth/callback`;

    if (provider === 'google') {
      if (!GOOGLE_ID?.trim()) {
        setError('Google sign-in is not configured. Set GOOGLE_CLIENT_ID in converter/.env or VITE_GOOGLE_CLIENT_ID in ui/.env, then restart Vite.');
        return;
      }
      url = `https://accounts.google.com/o/oauth2/v2/auth?client_id=${GOOGLE_ID}&redirect_uri=${encodeURIComponent(redirectUri)}&response_type=code&scope=openid%20email%20profile&state=${provider}`;
    } else if (provider === 'github') {
      if (!GITHUB_ID?.trim()) {
        setError('GitHub sign-in is not configured. Set GITHUB_CLIENT_ID in converter/.env or VITE_GITHUB_CLIENT_ID in ui/.env, then restart Vite.');
        return;
      }
      url = `https://github.com/login/oauth/authorize?client_id=${GITHUB_ID}&redirect_uri=${encodeURIComponent(redirectUri)}&scope=user:email&state=${provider}`;
    }

    if (url) {
      localStorage.setItem('oauth_provider', provider);
      window.location.href = url;
    }
  };

  const features = [
    {
      icon: (
        <svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="9" y1="13" x2="15" y2="13"/>
          <line x1="9" y1="17" x2="13" y2="17"/>
        </svg>
      ),
      title: 'Smart Discovery',
      desc: 'Automatically analyze Access forms, queries, tables, reports, VBA and relationships.',
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <rect x="2" y="3" width="20" height="14" rx="2"/>
          <line x1="8" y1="21" x2="16" y2="21"/>
          <line x1="12" y1="17" x2="12" y2="21"/>
        </svg>
      ),
      title: 'Modern UI in React',
      desc: 'Access forms transformed into responsive, modern React components.',
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="16 18 22 12 16 6"/>
          <polyline points="8 6 2 12 8 18"/>
        </svg>
      ),
      title: 'Intelligent Conversion',
      desc: 'AI + rule based engine converts Access objects to Java, React and PostgreSQL efficiently.',
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <ellipse cx="12" cy="5" rx="9" ry="3"/>
          <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>
          <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>
        </svg>
      ),
      title: 'PostgreSQL Ready',
      desc: 'Access tables and relationships converted to optimized PostgreSQL schema.',
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          <polyline points="9 12 11 14 15 10"/>
        </svg>
      ),
      title: 'Business Logic Preservation',
      desc: 'VBA and business rules are understood and converted to robust Java services.',
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>
          <rect x="8" y="2" width="8" height="4" rx="1" ry="1"/>
          <polyline points="9 14 11 16 15 12"/>
        </svg>
      ),
      title: 'Validation & Assurance',
      desc: 'Built-in validation, comparison and reports to ensure zero data loss and business continuity.',
    },
  ];

  const migrationFlow = [
    {
      name: 'MS Access',
      label: 'SOURCE',
      icon: (
        <svg viewBox="0 0 24 24" width="100%" height="100%">
          <path fill="#a4373a" d="M12,5.5 C16.4,5.5 20,6.5 20,7.8 V16.2 C20,17.5 16.4,18.5 12,18.5 V5.5 Z"/>
          <path fill="#ffffff" d="M12,6.5 C15.9,6.5 19,7.1 19,7.8 C19,8.5 15.9,9.1 12,9.1 C8.1,9.1 5,8.5 5,7.8 C5,7.1 8.1,6.5 12,6.5 Z M12,9.8 C15.9,9.8 19,10.4 19,11.1 C19,11.8 15.9,12.4 12,12.4 C8.1,12.4 5,11.8 5,11.1 C5,10.4 8.1,9.8 12,9.8 Z M12,13.1 C15.9,13.1 19,13.7 19,14.4 C19,15.1 15.9,15.7 12,15.7 C8.1,15.7 5,15.1 5,14.4 C5,13.7 8.1,13.1 12,13.1 Z"/>
          <path fill="#a4373a" d="M11.5,4L2.5,5.8V18.2L11.5,20V4Z"/>
          <path fill="#ffffff" d="M8.3,16L7.4,12.5H5.8L4.9,16H3.6L6,8.2H7.2L9.6,16H8.3ZM6,11.5H7.1L6.6,9.1L6,11.5Z"/>
        </svg>
      )
    },
    {
      name: 'React',
      label: 'FRONTEND',
      icon: (
        <svg viewBox="-11.5 -10.23174 23 20.46348" width="100%" height="100%">
          <circle cx="0" cy="0" r="2.05" fill="#61DAFB"/>
          <g stroke="#61DAFB" strokeWidth="1" fill="none">
            <ellipse rx="11" ry="4.2"/>
            <ellipse rx="11" ry="4.2" transform="rotate(60)"/>
            <ellipse rx="11" ry="4.2" transform="rotate(120)"/>
          </g>
        </svg>
      )
    },
    {
      name: 'Spring Boot',
      label: 'BACKEND',
      icon: (
        <svg viewBox="0 0 128 128" fill="#6DB33F" width="100%" height="100%">
          <path d="M116.452 6.643a59.104 59.104 0 01-6.837 12.136A64.249 64.249 0 0064.205-.026C28.984-.026 0 28.982 0 64.242a64.316 64.316 0 0019.945 46.562l2.368 2.1a64.22 64.22 0 0041.358 15.122c33.487 0 61.637-26.24 64.021-59.683 1.751-16.371-3.051-37.077-11.24-61.7zM29.067 111.17a5.5 5.5 0 01-4.269 2.034c-3.018 0-5.487-2.484-5.487-5.502 0-3.017 2.485-5.501 5.487-5.501 1.25 0 2.485.433 3.452 1.234 2.351 1.9 2.718 5.384.817 7.735zm87.119-19.238c-15.843 21.122-49.68 14.003-71.376 15.02 0 0-3.852.234-7.721.867 0 0 1.45-.617 3.335-1.334 15.226-5.301 22.43-6.335 31.685-11.086 17.427-8.869 34.654-28.274 38.24-48.463-6.637 19.422-26.75 36.11-45.077 42.895-12.557 4.635-35.238 9.136-35.238 9.136l-.917-.484c-15.442-7.518-15.91-40.977 12.157-51.78 12.291-4.735 24.048-2.134 37.323-5.302 14.175-3.367 30.568-14.004 37.238-27.874 7.471 22.19 16.46 56.932.35 78.405z"/>
        </svg>
      )
    },
    {
      name: 'PostgreSQL',
      label: 'DATABASE',
      icon: (
        <svg viewBox="0 0 128 128" width="100%" height="100%">
          <circle cx="64" cy="64" r="56" fill="#336791" />
          <path fill="#fff" d="M64 28c-19.9 0-36 16.1-36 36 0 13.7 7.7 25.6 19 31.7V104c0 3.3 2.7 6 6 6h22c3.3 0 6-2.7 6-6v-8.3c11.3-6.1 19-18 19-31.7 0-19.9-16.1-36-36-36zm0 12c13.3 0 24 10.7 24 24s-10.7 24-24 24-24-10.7-24-24 10.7-24 24-24z" />
        </svg>
      )
    }
  ];










  return (
    <div
      className="lp-root"
      onMouseMove={handleMouseMove}
      style={{
        '--mx': parallax.x.toFixed(3),
        '--my': parallax.y.toFixed(3),
      }}
    >
      <div className="lp-bg-decor lp-bg-blob-1"></div>
      <div className="lp-bg-decor lp-bg-blob-2"></div>
      <div className="lp-bg-decor lp-bg-blob-3"></div>
      <div className="lp-bg-dots"></div>

      {/* Floating 3D Isometric Cubes */}
      <div className="lp-cube lp-cube-1" aria-hidden="true"></div>
      <div className="lp-cube lp-cube-2" aria-hidden="true"></div>
      <div className="lp-cube lp-cube-3" aria-hidden="true"></div>

      <div className="lp-left">
        <div className="lp-logo">
          <Access2JavaLogo size="md" />
        </div>

        <div className="lp-hero-wrap">
          <div className="lp-hero">
            <div className="lp-platform-badge">
              <span className="lp-badge-bolt">⚡</span>
              <span>Modern Migration Platform</span>
            </div>
            <h1 className="lp-headline">
              Migrate MS Access Applications<br/>
              to <span className="lp-headline-gradient">Modern. Smart. Future-Ready.</span>
            </h1>
            <p className="lp-hero-desc">
              Access2Java helps you automatically analyze, convert and migrate your MS Access applications to Java, React and PostgreSQL with accuracy and confidence.
            </p>
          </div>

          {/* 3D Enterprise Migration Hero Illustration */}
          <MigrationHero />
        </div>

        <div className="lp-migration-container" style={{ margin: '0.5rem 0 1rem 0', padding: '0.25rem 0' }}>
          <svg className="lp-migration-bg" viewBox="0 0 800 100" preserveAspectRatio="none">
            <defs>
              <linearGradient id="lpDnaGradA" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#5636E8" stopOpacity="0.35" />
                <stop offset="50%" stopColor="#7847FF" stopOpacity="0.85" />
                <stop offset="100%" stopColor="#38BDF8" stopOpacity="0.55" />
              </linearGradient>
              <linearGradient id="lpDnaGradB" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.35" />
                <stop offset="50%" stopColor="#5636E8" stopOpacity="0.75" />
                <stop offset="100%" stopColor="#7847FF" stopOpacity="0.55" />
              </linearGradient>
            </defs>
            {/* DNA Base-Pair Rungs */}
            <g stroke="#7847FF" strokeWidth="1.2" opacity="0.28">
              <line x1="160" y1="36" x2="160" y2="64" />
              <line x1="230" y1="22" x2="230" y2="78" />
              <line x1="300" y1="16" x2="300" y2="84" />
              <line x1="370" y1="30" x2="370" y2="70" />
              <line x1="430" y1="70" x2="430" y2="30" />
              <line x1="500" y1="84" x2="500" y2="16" />
              <line x1="570" y1="78" x2="570" y2="22" />
              <line x1="640" y1="64" x2="640" y2="36" />
            </g>
            {/* DNA Strand A */}
            <path fill="none" stroke="url(#lpDnaGradA)" strokeWidth="2.4" d="M100,50 C175,15 225,15 300,50 C375,85 425,85 500,50 C575,15 625,15 700,50" />
            <path className="lp-flow-pulse" fill="none" stroke="#7847FF" strokeWidth="2.4" opacity="0.7" d="M100,50 C175,15 225,15 300,50 C375,85 425,85 500,50 C575,15 625,15 700,50" />
            {/* DNA Strand B (Mirrored Helix) */}
            <path fill="none" stroke="url(#lpDnaGradB)" strokeWidth="2.4" d="M100,50 C175,85 225,85 300,50 C375,15 425,15 500,50 C575,85 625,85 700,50" />
            <path className="lp-flow-pulse" fill="none" stroke="#38BDF8" strokeWidth="2.2" opacity="0.65" d="M100,50 C175,85 225,85 300,50 C375,15 425,15 500,50 C575,85 625,85 700,50" />
            {/* Glowing Particles along both DNA strands */}
            <circle r="4" fill="#38BDF8" filter="drop-shadow(0 0 6px #38BDF8)">
              <animateMotion dur="3.6s" repeatCount="indefinite" path="M100,50 C175,15 225,15 300,50 C375,85 425,85 500,50 C575,15 625,15 700,50" />
            </circle>
            <circle r="3.5" fill="#7847FF" filter="drop-shadow(0 0 6px #7847FF)">
              <animateMotion dur="3.6s" begin="1.8s" repeatCount="indefinite" path="M100,50 C175,85 225,85 300,50 C375,15 425,15 500,50 C575,85 625,85 700,50" />
            </circle>
          </svg>

          <div className="lp-migration-cards">
            {migrationFlow.map((tech, i) => (
              <React.Fragment key={i}>
                <div className="lp-migration-node">
                  <div className="lp-migration-card">
                    <div className="lp-migration-icon">
                      {tech.icon}
                    </div>
                    <div style={{ textAlign: 'center' }}>
                      <div className="lp-migration-name">{tech.name}</div>
                      <div className="lp-migration-label">{tech.label}</div>
                    </div>
                  </div>
                  <div className="lp-migration-pedestal"></div>
                </div>
                {i < migrationFlow.length - 1 && (
                  <div className="lp-migration-arrow" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                      <line x1="5" y1="12" x2="19" y2="12"/>
                      <polyline points="12 5 19 12 12 19"/>
                    </svg>
                  </div>
                )}
              </React.Fragment>
            ))}
          </div>
        </div>


        <div className="lp-section">
          <h2 className="lp-section-title">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="#4338CA" stroke="none">
              <path d="M13.13 22.19L11.5 18.36C13.07 17.78 14.54 17 15.9 16.09L13.13 22.19M5.64 12.5L1.81 10.87L7.91 8.1C7 9.46 6.22 10.93 5.64 12.5M21.61 2.39C21.61 2.39 16.66.269 11 5.93C8.81 8.12 7.5 10.53 6.65 12.64C6.37 13.39 6.56 14.21 7.11 14.77L9.24 16.89C9.79 17.45 10.61 17.63 11.36 17.35C13.5 16.53 15.88 15.19 18.07 13C23.73 7.34 21.61 2.39 21.61 2.39M14.54 9.46C13.76 8.68 13.76 7.41 14.54 6.63C15.32 5.85 16.59 5.85 17.37 6.63C18.14 7.41 18.15 8.68 17.37 9.46C16.59 10.24 15.32 10.24 14.54 9.46M8.88 16.53L7.47 15.12L8.88 16.53M6.24 22L9.88 18.36C9.54 18.27 9.21 18.12 8.91 17.91L4.83 22H6.24M2 22H3.41L8.18 17.24L6.76 15.83L2 20.59V22M2 19.17L6.09 15.09C5.88 14.79 5.73 14.46 5.64 14.12L2 17.76V19.17Z"/>
            </svg>
            Powerful Features
          </h2>

          <div className="lp-features-grid">
            {features.map((f, i) => (
              <div className="lp-feat-card" key={i}>
                <div className="lp-feat-icon">{f.icon}</div>
                <div>
                  <div className="lp-feat-title">{f.title}</div>
                  <div className="lp-feat-desc">{f.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>





        <div className="lp-footer-bar">
          <div className="lp-stat">
            <svg viewBox="0 0 24 24" width="24" height="24" stroke="white" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              <polyline points="9 12 11 14 15 10"/>
            </svg>
            <div className="lp-stat-text">
              <span className="lp-stat-title">Secure</span>
              <span className="lp-stat-sub">Enterprise Grade Security</span>
            </div>
          </div>
          <div className="lp-divider"/>
          <div className="lp-stat">
            <svg viewBox="0 0 24 24" width="24" height="24" stroke="white" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
            </svg>
            <div className="lp-stat-text">
              <span className="lp-stat-title">Fast</span>
              <span className="lp-stat-sub">Accelerated Migration</span>
            </div>
          </div>
          <div className="lp-divider"/>
          <div className="lp-stat">
            <svg viewBox="0 0 24 24" width="24" height="24" stroke="white" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
              <polyline points="22 4 12 14.01 9 11.01"/>
            </svg>
            <div className="lp-stat-text">
              <span className="lp-stat-title">Accurate</span>
              <span className="lp-stat-sub">Zero Data Loss</span>
            </div>
          </div>
          <div className="lp-divider"/>
          <div className="lp-stat">
            <svg viewBox="0 0 24 24" width="24" height="24" stroke="white" fill="none" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <rect x="2" y="3" width="20" height="14" rx="2" ry="2"/>
              <line x1="8" y1="21" x2="16" y2="21"/>
              <line x1="12" y1="17" x2="12" y2="21"/>
            </svg>
            <div className="lp-stat-text">
              <span className="lp-stat-title">Reliable</span>
              <span className="lp-stat-sub">Production Ready</span>
            </div>
          </div>
        </div>
      </div>

      <div className="lp-right">
        <div className="lp-card">
          <div className="lp-avatar-wrap">
            <span className="lp-avatar-orb lp-avatar-orb-1" aria-hidden="true"></span>
            <span className="lp-avatar-orb lp-avatar-orb-2" aria-hidden="true"></span>
            <div className="lp-avatar">
              <svg viewBox="0 0 24 24" width="36" height="36">
                <path fill="#a4373a" d="M12,5.5 C16.4,5.5 20,6.5 20,7.8 V16.2 C20,17.5 16.4,18.5 12,18.5 V5.5 Z"/>
                <path fill="#ffffff" d="M12,6.5 C15.9,6.5 19,7.1 19,7.8 C19,8.5 15.9,9.1 12,9.1 C8.1,9.1 5,8.5 5,7.8 C5,7.1 8.1,6.5 12,6.5 Z M12,9.8 C15.9,9.8 19,10.4 19,11.1 C19,11.8 15.9,12.4 12,12.4 C8.1,12.4 5,11.8 5,11.1 C5,10.4 8.1,9.8 12,9.8 Z M12,13.1 C15.9,13.1 19,13.7 19,14.4 C19,15.1 15.9,15.7 12,15.7 C8.1,15.7 5,15.1 5,14.4 C5,13.7 8.1,13.1 12,13.1 Z"/>
                <path fill="#a4373a" d="M11.5,4L2.5,5.8V18.2L11.5,20V4Z"/>
                <path fill="#ffffff" d="M8.3,16L7.4,12.5H5.8L4.9,16H3.6L6,8.2H7.2L9.6,16H8.3ZM6,11.5H7.1L6.6,9.1L6,11.5Z"/>
              </svg>
            </div>
          </div>

          <h2 className="lp-card-title">Welcome Back!</h2>
          <p className="lp-card-sub">Login to access your migration projects</p>

          {error && <div className="lp-error-msg">{error}</div>}

          <form className="lp-form" onSubmit={handleLogin}>
            <div className="lp-field">
              <label className="lp-label">Email Address</label>
              <div className="lp-input-wrap">
                <span className="lp-input-icon">
                  <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
                    <polyline points="22,6 12,13 2,6"/>
                  </svg>
                </span>
                <input
                  type="email"
                  placeholder="Enter your email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  required
                  disabled={isLoading}
                  autoComplete="off"
                />
              </div>
            </div>

            <div className="lp-field">
              <label className="lp-label">Password</label>
              <div className="lp-input-wrap">
                <span className="lp-input-icon">
                  <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
                    <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
                  </svg>
                </span>
                <input
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Enter your password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  required
                  disabled={isLoading}
                  autoComplete="new-password"
                />
                <button type="button" className="lp-eye-btn" onClick={() => setShowPassword(!showPassword)}>
                  {showPassword ? (
                    <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/>
                      <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/>
                      <line x1="1" y1="1" x2="23" y2="23"/>
                    </svg>
                  ) : (
                    <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                      <circle cx="12" cy="12" r="3"/>
                    </svg>
                  )}
                </button>
              </div>
            </div>

            <div className="lp-row-remember">
              <label className="lp-remember">
                <input type="checkbox" checked={rememberMe} onChange={e => setRememberMe(e.target.checked)}/>
                Remember me
              </label>
              <Link to="/forgot-password" className={`lp-forgot ${isLoading ? 'lp-link-disabled' : ''}`}>Forgot Password?</Link>
            </div>

            <button type="submit" className="lp-btn-login" disabled={isLoading}>
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>
                <polyline points="10 17 15 12 10 7"/>
                <line x1="15" y1="12" x2="3" y2="12"/>
              </svg>
              <span>{isLoading ? 'Signing in...' : 'Login'}</span>
            </button>
          </form>

          <div className="lp-or-divider"><span>or</span></div>

          <div className="lp-social-btns" style={{ marginBottom: '-0.5rem' }}>
            <button type="button" className="lp-btn-social lp-btn-google" onClick={() => handleSocialLogin('google')} disabled={isLoading}>
              <svg viewBox="0 0 24 24" width="18" height="18">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.66l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
              </svg>
              Login with Google
            </button>

            <button type="button" className="lp-btn-social lp-btn-github" onClick={() => handleSocialLogin('github')} disabled={isLoading}>
              <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor">
                <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
              </svg>
              Login with GitHub
            </button>
          </div>

          <div className="lp-no-account" style={{ marginTop: '0.75rem' }}>
            Don't have an account?&nbsp;
            <Link to="/signup" className="lp-signup-link">Sign Up</Link>
          </div>
        </div>

        <div className="lp-payment-strip" aria-label="Free Trial and Payment Gateways">
          <div className="lp-trial-banner">
            <span className="lp-trial-badge">FREE TRIAL</span>
            <span className="lp-trial-text">
              First register &amp; sign in free • Upgrade to <strong>Pay &amp; Use</strong>
            </span>
          </div>
          <div className="lp-trial-limits">
            <span className="lp-limit-pill">Max 20 Tables</span>
            <span className="lp-limit-pill">Max 20 Files / Size Limit</span>
          </div>
          <div className="lp-payment-header">
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
              <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
            </svg>
            <span>Secure Payment Gateways</span>
          </div>
          <div className="lp-payment-badges">
            <span className="lp-pay-badge lp-pay-visa">VISA</span>
            <span className="lp-pay-badge lp-pay-mc">
              <span className="lp-mc-dot lp-mc-red" />
              <span className="lp-mc-dot lp-mc-amber" />
              Mastercard
            </span>
            <span className="lp-pay-badge lp-pay-stripe">stripe</span>
            <span className="lp-pay-badge lp-pay-razor">Razorpay</span>
            <span className="lp-pay-badge lp-pay-upi">UPI</span>
          </div>
        </div>
      </div>
    </div>
  );
}
