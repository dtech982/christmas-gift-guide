import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formsAPI } from '../api';

function QuestionnaireForm() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [formData, setFormData] = useState({
    fill_type: 'self',
    name: '',
    age_range: '25-34',
    shipping_address: '',
    free_time_activities: [],
    aesthetic_ranking: [],
    values: [],
    lifestyle_gap: '',
    gift_preference: [],
    avoid_items: [],
    avoid_text: '',
    color_material: [],
    seasonal_focus: [],
    open_thoughts: '',
  });

  const activities = ['Reading', 'Gaming', 'Cooking', 'Hiking', 'Art', 'Music', 'Sports'];
  const aesthetics = ['Minimalist', 'Vintage', 'Modern', 'Cozy', 'Luxury', 'Nature-inspired', 'Retro', 'Bohemian'];
  const values = ['Sustainability', 'Quality', 'Practicality', 'Uniqueness', 'Comfort'];
  const preferences = ['Practical', 'Wants', 'Experiences', 'Collectibles'];
  const ageRanges = ['18-24', '25-34', '35-44', '45-54', '55-64', '65+'];

  const handleArrayChange = (field, value) => {
    setFormData((prev) => {
      const arr = prev[field];
      if (arr.includes(value)) {
        return { ...prev, [field]: arr.filter((v) => v !== value) };
      } else {
        return { ...prev, [field]: [...arr, value] };
      }
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await formsAPI.submit(sessionId, formData);
      setSuccess('Questionnaire submitted successfully!');
      setTimeout(() => navigate(`/session/${sessionId}`), 2000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit questionnaire');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="form-container">
      <div className="form-card">
        <h2>Gift Preferences Questionnaire</h2>
        {error && <div className="error-message">{error}</div>}
        {success && <div className="success-message">{success}</div>}

        <form onSubmit={handleSubmit}>
          {/* Basic Info */}
          <section>
            <h3>About You</h3>

            <div className="form-group">
              <label>Name</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label>Age Range</label>
              <select
                value={formData.age_range}
                onChange={(e) => setFormData({ ...formData, age_range: e.target.value })}
              >
                {ageRanges.map((range) => (
                  <option key={range} value={range}>
                    {range}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Shipping Address</label>
              <textarea
                value={formData.shipping_address}
                onChange={(e) =>
                  setFormData({ ...formData, shipping_address: e.target.value })
                }
                placeholder="Street, City, State, ZIP"
                required
              />
            </div>
          </section>

          {/* Preferences */}
          <section>
            <h3>Your Interests</h3>

            <div className="form-group">
              <label>Free Time Activities (select up to 3)</label>
              <div className="checkbox-group">
                {activities.map((activity) => (
                  <label key={activity}>
                    <input
                      type="checkbox"
                      checked={formData.free_time_activities.includes(activity)}
                      onChange={() => handleArrayChange('free_time_activities', activity)}
                      disabled={
                        formData.free_time_activities.length >= 3 &&
                        !formData.free_time_activities.includes(activity)
                      }
                    />
                    {activity}
                  </label>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label>Aesthetic Preferences (select your top 3)</label>
              <div className="checkbox-group">
                {aesthetics.map((aesthetic) => (
                  <label key={aesthetic}>
                    <input
                      type="checkbox"
                      checked={formData.aesthetic_ranking.includes(aesthetic)}
                      onChange={() => handleArrayChange('aesthetic_ranking', aesthetic)}
                      disabled={
                        formData.aesthetic_ranking.length >= 3 &&
                        !formData.aesthetic_ranking.includes(aesthetic)
                      }
                    />
                    {aesthetic}
                  </label>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label>Core Values (select up to 3)</label>
              <div className="checkbox-group">
                {values.map((value) => (
                  <label key={value}>
                    <input
                      type="checkbox"
                      checked={formData.values.includes(value)}
                      onChange={() => handleArrayChange('values', value)}
                      disabled={
                        formData.values.length >= 3 &&
                        !formData.values.includes(value)
                      }
                    />
                    {value}
                  </label>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label>What's a lifestyle gap you'd like to fill?</label>
              <textarea
                value={formData.lifestyle_gap}
                onChange={(e) => setFormData({ ...formData, lifestyle_gap: e.target.value })}
                placeholder="e.g., I'd like to cook more..."
                maxLength="150"
              />
            </div>

            <div className="form-group">
              <label>Gift Preference</label>
              <div className="checkbox-group">
                {preferences.map((pref) => (
                  <label key={pref}>
                    <input
                      type="checkbox"
                      checked={formData.gift_preference.includes(pref)}
                      onChange={() => handleArrayChange('gift_preference', pref)}
                    />
                    {pref}
                  </label>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label>Things to Avoid</label>
              <textarea
                value={formData.avoid_text}
                onChange={(e) => setFormData({ ...formData, avoid_text: e.target.value })}
                placeholder="e.g., Allergies, dislikes, etc."
                maxLength="150"
              />
            </div>
          </section>

          <button type="submit" disabled={loading}>
            {loading ? 'Submitting...' : 'Submit Questionnaire'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default QuestionnaireForm;