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
    const provider = localStorage.getItem('oauth_provider');
    window.history.replaceState(window.history.state, '', window.location.pathname);

    if (code && provider) {
      const completeLogin = async () => {
        try {
          await socialLogin(provider, code);
          localStorage.removeItem('oauth_provider');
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

  return (
    <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '100vh', background: '#f8fafc', color: '#1e1b4b' }}>
      {error ? (
        <div style={{ maxWidth: '36rem', color: '#991b1b', background: '#fee2e2', padding: '1rem 2rem', borderRadius: '8px', border: '1px solid #fecaca' }}>
          <p>{error}</p>
          <button type="button" onClick={() => navigate('/login', { replace: true })} style={{ marginTop: '1rem' }}>
            Return to login
          </button>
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
