import React, { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { sessionsAPI } from '../api';
import { AuthContext } from '../App';

function CreateSession() {
  const navigate = useNavigate();
  const { isAuthenticated } = useContext(AuthContext);
  const [sessionName, setSessionName] = useState('');
  const [requiresApproval, setRequiresApproval] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [sessionCode, setSessionCode] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    setError('');
    setLoading(true);

    try {
      const response = await sessionsAPI.create(sessionName, requiresApproval);
      setSessionCode(response.data.session_code);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create session');
    } finally {
      setLoading(false);
    }
  };

  if (sessionCode) {
    return (
      <div className="session-container">
        <div className="session-card success">
          <h2>✅ Session Created!</h2>
          <p>Share this code with your friends:</p>
          <div className="session-code">{sessionCode}</div>
          <p className="session-name">Session: {sessionName}</p>
          <button onClick={() => navigate(`/session/${sessionCode}`)}>
            View Session
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="session-container">
      <div className="session-card">
        <h2>Create a Gift Exchange Session</h2>
        {error && <div className="error-message">{error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Session Name</label>
            <input
              type="text"
              value={sessionName}
              onChange={(e) => setSessionName(e.target.value)}
              placeholder="e.g., Friends Holiday 2024"
              required
            />
          </div>

          <div className="form-group">
            <label>
              <input
                type="checkbox"
                checked={requiresApproval}
                onChange={(e) => setRequiresApproval(e.target.checked)}
              />
              Require approval for new members
            </label>
            <small>
              If checked, you'll approve each person who joins. If unchecked, they're
              automatically approved.
            </small>
          </div>

          <button type="submit" disabled={loading}>
            {loading ? 'Creating...' : 'Create Session'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default CreateSession;