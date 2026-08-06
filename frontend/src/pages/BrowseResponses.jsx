import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { responsesAPI } from '../api';

function BrowseResponses() {
  const { sessionId } = useParams();
  const [responses, setResponses] = useState([]);
  const [selectedResponse, setSelectedResponse] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [ageFilter, setAgeFilter] = useState('');

  useEffect(() => {
    fetchResponses();
  }, [sessionId, ageFilter]);

  const fetchResponses = async () => {
    try {
      setLoading(true);
      const response = await responsesAPI.browseResponses(sessionId, ageFilter || null);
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

  if (loading) return <div className="loading">Loading responses...</div>;

  return (
    <div className="responses-container">
      <div className="responses-layout">
        <div className="responses-list">
          <h2>Gift Preferences</h2>
          {error && <div className="error-message">{error}</div>}

          <div className="filter-section">
            <label>Filter by age:</label>
            <select value={ageFilter} onChange={(e) => setAgeFilter(e.target.value)}>
              <option value="">All Ages</option>
              <option value="18-24">18-24</option>
              <option value="25-34">25-34</option>
              <option value="35-44">35-44</option>
              <option value="45-54">45-54</option>
              <option value="55-64">55-64</option>
              <option value="65+">65+</option>
            </select>
          </div>

          {responses.length === 0 ? (
            <p>No responses yet</p>
          ) : (
            responses.map((response) => (
              <div
                key={response.id}
                className={`response-item ${selectedResponse?.id === response.id ? 'active' : ''}`}
                onClick={() => handleSelectResponse(response.id)}
              >
                <div>
                  <p>
                    <strong>Age:</strong> {response.age_range}
                  </p>
                  <small>{new Date(response.created_at).toLocaleDateString()}</small>
                </div>
                <span>→</span>
              </div>
            ))
          )}
        </div>

        <div className="response-detail">
          {selectedResponse ? (
            <>
              <h3>Preferences</h3>
              <div className="preference-section">
                <h4>🎯 Activities</h4>
                <p>{selectedResponse.free_time_activities.join(', ') || 'None listed'}</p>

                <h4>🎨 Aesthetics</h4>
                <p>{selectedResponse.aesthetic_ranking.join(', ') || 'None listed'}</p>

                <h4>💡 Values</h4>
                <p>{selectedResponse.values.join(', ') || 'None listed'}</p>

                <h4>🌟 Lifestyle Gap</h4>
                <p>{selectedResponse.lifestyle_gap || 'None listed'}</p>

                <h4>🎁 Gift Preference</h4>
                <p>{selectedResponse.gift_preference.join(', ') || 'None listed'}</p>

                <h4>⚠️ Avoid</h4>
                <p>{selectedResponse.avoid_text || 'Nothing specific'}</p>

                <h4>🎄 Seasonal Focus</h4>
                <p>{selectedResponse.seasonal_focus.join(', ') || 'None listed'}</p>

                <h4>💭 Open Thoughts</h4>
                <p>{selectedResponse.open_thoughts || 'None'}</p>
              </div>
            </>
          ) : (
            <p>Select a response to view details</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default BrowseResponses;