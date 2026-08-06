import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { gifteesAPI } from '../api';

function Verify2FA() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState('verifying');
  const [message, setMessage] = useState('Verifying your gift assignment...');
  const [recipientInfo, setRecipientInfo] = useState(null);

  useEffect(() => {
    const verify2FA = async () => {
      const token = searchParams.get('token');
      if (!token) {
        setStatus('error');
        setMessage('No verification token found.');
        return;
      }

      try {
        const response = await gifteesAPI.verify2FA(token);
        setStatus('success');
        setRecipientInfo(response.data);
        setMessage('Verified! Here is the recipient information:');
      } catch (err) {
        setStatus('error');
        setMessage(
          err.response?.data?.detail || '2FA verification failed. Please try again.'
        );
      }
    };

    verify2FA();
  }, [searchParams]);

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h2>Verify Gift Assignment</h2>

        {status === 'verifying' && <p>⏳ {message}</p>}

        {status === 'error' && <div className="error-message">❌ {message}</div>}

        {status === 'success' && (
          <>
            <div className="success-message">✅ {message}</div>
            {recipientInfo && (
              <div className="recipient-info">
                <h3>Ship to:</h3>
                <p>
                  <strong>Name:</strong> {recipientInfo.recipient_name}
                </p>
                <p>
                  <strong>Age Range:</strong> {recipientInfo.recipient_age_range}
                </p>
                <p>
                  <strong>Address:</strong>
                </p>
                <p className="address-box">{recipientInfo.shipping_address}</p>
                <p>
                  <small>Address verified at: {new Date(recipientInfo.verified_at).toLocaleString()}</small>
                </p>

                <button onClick={() => navigate('/dashboard')}>
                  Return to Dashboard
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default Verify2FA;