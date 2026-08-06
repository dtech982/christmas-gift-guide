import React from 'react';
import { useNavigate } from 'react-router-dom';

function Dashboard() {
  const navigate = useNavigate();

  return (
    <div className="dashboard">
      <h2>Welcome to Christmas Gift Guide</h2>
      <p>Organize your gift exchange with friends and family!</p>

      <div className="dashboard-actions">
        <div className="action-card">
          <h3>🎁 Create a Session</h3>
          <p>Start a new gift exchange group and invite people.</p>
          <button onClick={() => navigate('/create-session')}>
            Create Session
          </button>
        </div>

        <div className="action-card">
          <h3>🎉 Join a Session</h3>
          <p>Join an existing gift group with a session code.</p>
          <button onClick={() => navigate('/join-session')}>
            Join Session
          </button>
        </div>
      </div>

      <section className="how-it-works">
        <h3>How It Works</h3>
        <ol>
          <li>Create or join a session</li>
          <li>Fill out your gift preferences questionnaire</li>
          <li>Browse other members' preferences</li>
          <li>Claim someone to shop for</li>
          <li>Receive their shipping address securely</li>
          <li>Send your gift! 🎄</li>
        </ol>
      </section>
    </div>
  );
}

export default Dashboard;