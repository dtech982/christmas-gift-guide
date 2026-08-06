import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { sessionsAPI } from '../api';

function SessionDetails() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchSession = async () => {
      try {
        const response = await sessionsAPI.getSession(sessionId);
        setSession(response.data);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load session');
      } finally {
        setLoading(false);
      }
    };

    fetchSession();
  }, [sessionId]);

  if (loading) return <div className="loading">Loading session...</div>;
  if (error) return <div className="error-message">{error}</div>;
  if (!session) return <div>Session not found</div>;

  return (
    <div className="session-container">
      <div className="session-card">
        <h2>{session.session_name}</h2>
        <div className="session-info">
          <p>
            <strong>Session Code:</strong> {session.session_code}
          </p>
          <p>
            <strong>Status:</strong> {session.status}
          </p>
          <p>
            <strong>Created:</strong> {new Date(session.created_at).toLocaleDateString()}
          </p>
        </div>

        <div className="session-actions">
          <button onClick={() => navigate(`/session/${sessionId}/questionnaire`)}>
            📝 Fill Questionnaire
          </button>
          <button onClick={() => navigate(`/session/${sessionId}/responses`)}>
            👥 View Responses
          </button>
          <button onClick={() => navigate(`/session/${sessionId}/claim-giftee`)}>
            🎁 Claim Giftee
          </button>
          {/* Check if organizer */}
          <button onClick={() => navigate(`/session/${sessionId}/organizer`)}>
            ⚙️ Organizer Dashboard
          </button>
        </div>
      </div>
    </div>
  );
}

export default SessionDetails;