import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { sessionsAPI } from '../api';

function OrganizerDashboard() {
  const { sessionId } = useParams();
  const [pendingMembers, setPendingMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  useEffect(() => {
    fetchPendingApprovals();
  }, [sessionId]);

  const fetchPendingApprovals = async () => {
    try {
      const response = await sessionsAPI.getPendingApprovals(sessionId);
      setPendingMembers(response.data.pending_members);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load pending approvals');
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async (memberId) => {
    try {
      await sessionsAPI.approveMember(sessionId, memberId);
      setSuccessMessage('Member approved!');
      fetchPendingApprovals();
      setTimeout(() => setSuccessMessage(''), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to approve member');
    }
  };

  const handleBan = async (memberId) => {
    if (!window.confirm('Are you sure you want to ban this member?')) {
      return;
    }
    try {
      await sessionsAPI.banMember(sessionId, memberId);
      setSuccessMessage('Member banned!');
      fetchPendingApprovals();
      setTimeout(() => setSuccessMessage(''), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to ban member');
    }
  };

  if (loading) return <div className="loading">Loading organizer dashboard...</div>;

  return (
    <div className="session-container">
      <div className="session-card">
        <h2>Organizer Dashboard</h2>
        {error && <div className="error-message">{error}</div>}
        {successMessage && <div className="success-message">{successMessage}</div>}

        <section>
          <h3>Pending Approvals</h3>
          {pendingMembers.length === 0 ? (
            <p>No pending approvals</p>
          ) : (
            <div className="members-list">
              {pendingMembers.map((member) => (
                <div key={member.account_id} className="member-item">
                  <div>
                    <p>
                      <strong>{member.email}</strong>
                    </p>
                    <small>Joined: {new Date(member.joined_at).toLocaleDateString()}</small>
                  </div>
                  <div className="member-actions">
                    <button
                      onClick={() => handleApprove(member.account_id)}
                      className="btn-approve"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => handleBan(member.account_id)}
                      className="btn-ban"
                    >
                      Deny
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export default OrganizerDashboard;