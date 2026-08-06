import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { responsesAPI, gifteesAPI } from '../api';

function ClaimGiftee() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [responses, setResponses] = useState([]);
  const [selectedResponse, setSelectedResponse] = useState(null);
  const [loading, setLoading] = useState(true);
  const [claimLoading, setClaimLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    fetchResponses();
  }, [sessionId]);

  const fetchResponses = async () => {
    try {
      const response = await responsesAPI.browseResponses(sessionId);
      setResponses(response.data.responses);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load responses');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectResponse = async (formId) => {
    try {
      const response = await responsesAPI.getPreview(formId);
      setSelectedResponse(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load response');
    }
  };

  const handleClaim = async () => {
    if (!selectedResponse) {
      setError('Please select someone to gift to');
      return;
    }

    setClaimLoading(true);
    setError('');

    try {
      await gifteesAPI.claim(sessionId, selectedResponse.id);
      setSuccess('Giftee claimed! Check your email for verification.');
      setTimeout(() => navigate(`/session/${sessionId}`), 2000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to claim giftee');
    } finally {
      setClaimLoading(false);
    }
  };

  if (loading) return <div className="loading">Loading participants...</div>;

  return (
    <div className="responses-container">
      <h2>Choose Who to Gift To</h2>
      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}

      <div className="responses-layout">
        <div className="responses-list">
          {responses.length === 0 ? (
            <p>No participants yet</p>
          ) : (
            responses.map((response) => (
              <div
                key={response.id}
                className={`response-item ${selectedResponse?.id === response.id ? 'active' : ''}`}
                onClick={() => handleSelectResponse(response.id)}
              >
                <p>Age: {response.age_range}</p>
                <span>→</span>
              </div>
            ))
          )}
        </div>

        <div className="response-detail">
          {selectedResponse ? (
            <>
              <h3>Their Preferences</h3>
              <div className="preference-section">
                <h4>🎯 Activities</h4>
                <p>{selectedResponse.free_time_activities.join(', ')}</p>

                <h4>🎨 Aesthetics</h4>
                <p>{selectedResponse.aesthetic_ranking.join(', ')}</p>

                <h4>💡 Values</h4>
                <p>{selectedResponse.values.join(', ')}</p>

                <h4>🌟 Lifestyle Gap</h4>
                <p>{selectedResponse.lifestyle_gap}</p>

                <h4>🎁 Gift Preference</h4>
                <p>{selectedResponse.gift_preference.join(', ')}</p>

                <h4>⚠️ Avoid</h4>
                <p>{selectedResponse.avoid_text || 'Nothing specific'}</p>
              </div>

              <button
                onClick={handleClaim}
                disabled={claimLoading}
                className="btn-primary"
              >
                {claimLoading ? 'Claiming...' : '🎁 Claim This Person'}
              </button>
            </>
          ) : (
            <p>Select someone to see their preferences and claim them</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default ClaimGiftee;