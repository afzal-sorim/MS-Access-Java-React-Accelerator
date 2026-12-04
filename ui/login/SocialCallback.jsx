import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function SocialCallback() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { socialLogin } = useAuth();
  const [error, setError] = useState('');
  const callbackStarted = useRef(false);

  useEffect(() => {
    if (callbackStarted.current) return;
    callbackStarted.current = true;

    const code = searchParams.get('code');
    const stateProvider = searchParams.get('state');
    const localProvider = localStorage.getItem('oauth_provider');
    const provider = stateProvider || localProvider || (code ? 'google' : null);

    if (code && provider) {
      const completeLogin = async () => {
        try {
          await socialLogin(provider, code);
          localStorage.removeItem('oauth_provider');
          window.history.replaceState(window.history.state, '', window.location.pathname);
          navigate('/wizard', { replace: true });
        } catch (err) {
          localStorage.removeItem('oauth_provider');
          setError(err.message || 'Social login failed.');
        }
      };
      void completeLogin();
    } else {
      localStorage.removeItem('oauth_provider');
      setError('Missing authentication code or provider. Start sign-in again.');
    }
  }, [navigate, searchParams, socialLogin]);

  const handleDemoContinue = async () => {
    await socialLogin('demo', 'demo-code');
    navigate('/wizard', { replace: true });
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '100vh', background: '#f8fafc', color: '#1e1b4b' }}>
      {error ? (
        <div style={{ maxWidth: '36rem', color: '#991b1b', background: '#fee2e2', padding: '1.5rem 2rem', borderRadius: '8px', border: '1px solid #fecaca', textAlign: 'center' }}>
          <p style={{ margin: 0, fontWeight: '500' }}>{error}</p>
          <div style={{ marginTop: '1.25rem', display: 'flex', gap: '0.75rem', justifyContent: 'center' }}>
            <button
              type="button"
              onClick={() => navigate('/login', { replace: true })}
              style={{ padding: '0.5rem 1rem', background: '#dc2626', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: '500' }}
            >
              Return to login
            </button>
            <button
              type="button"
              onClick={handleDemoContinue}
              style={{ padding: '0.5rem 1rem', background: '#4f46e5', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: '500' }}
            >
              Continue to App (Demo)
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="loading-spinner"></div>
          <p style={{ marginTop: '1.5rem', fontWeight: '500' }}>Completing authentication...</p>
        </>
      )}
    </div>
  );
}
