import React, { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { sessionsAPI } from '../api';
import { AuthContext } from '../App';

function JoinSession() {
  const navigate = useNavigate();
  const { isAuthenticated } = useContext(AuthContext);
  const [sessionCode, setSessionCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const response = await sessionsAPI.join(sessionCode.toUpperCase());
      setSuccess(response.data.message);
      setTimeout(() => {
        navigate(`/session/${sessionCode.toUpperCase()}`);
      }, 1500);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to join session');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="session-container">
      <div className="session-card">
        <h2>Join a Gift Exchange Session</h2>
        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Session Code</label>
            <input
              type="text"
              value={sessionCode}
              onChange={(e) => setSessionCode(e.target.value.toUpperCase())}
              placeholder="e.g., XMRG2F"
              maxLength="6"
              required
            />
            <small>Ask the session organizer for the 6-character code</small>
          </div>

          <button type="submit" disabled={loading}>
            {loading ? 'Joining...' : 'Join Session'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default JoinSession;