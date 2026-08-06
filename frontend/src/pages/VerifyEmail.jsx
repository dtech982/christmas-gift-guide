import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { authAPI } from '../api';

function VerifyEmail() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState('verifying');
  const [message, setMessage] = useState('Verifying your email...');

  useEffect(() => {
    const verifyEmail = async () => {
      const token = searchParams.get('token');
      if (!token) {
        setStatus('error');
        setMessage('No verification token found.');
        return;
      }

      try {
        await authAPI.verifyEmail(token);
        setStatus('success');
        setMessage('Email verified! Redirecting to login...');
        setTimeout(() => navigate('/login'), 2000);
      } catch (err) {
        setStatus('error');
        setMessage(
          err.response?.data?.detail || 'Email verification failed. Please try again.'
        );
      }
    };

    verifyEmail();
  }, [searchParams, navigate]);

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h2>Email Verification</h2>
        <div className={`message ${status}`}>
          {status === 'verifying' && <p>⏳ {message}</p>}
          {status === 'success' && <p>✅ {message}</p>}
          {status === 'error' && <p>❌ {message}</p>}
        </div>
      </div>
    </div>
  );
}

export default VerifyEmail;