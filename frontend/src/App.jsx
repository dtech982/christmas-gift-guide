import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import './App.css';

// Pages
import Login from './pages/Login';
import Signup from './pages/Signup';
import VerifyEmail from './pages/VerifyEmail';
import Dashboard from './pages/Dashboard';
import CreateSession from './pages/CreateSession';
import JoinSession from './pages/JoinSession';
import SessionDetails from './pages/SessionDetails';
import QuestionnaireForm from './pages/QuestionnaireForm';
import BrowseResponses from './pages/BrowseResponses';
import ClaimGiftee from './pages/ClaimGiftee';
import Verify2FA from './pages/Verify2FA';
import OrganizerDashboard from './pages/OrganizerDashboard';

// Auth context
export const AuthContext = React.createContext();

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      setIsAuthenticated(true);
    }
    setLoading(false);
  }, []);

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  return (
    <AuthContext.Provider value={{ isAuthenticated, setIsAuthenticated, user, setUser }}>
      <Router>
        <div className="app">
          <nav className="navbar">
            <div className="navbar-brand">
              <h1>🎄 Christmas Gift Guide</h1>
            </div>
            <div className="navbar-links">
              {isAuthenticated ? (
                <>
                  <a href="/dashboard">Dashboard</a>
                  <button
                    onClick={() => {
                      localStorage.removeItem('access_token');
                      setIsAuthenticated(false);
                      window.location.href = '/login';
                    }}
                  >
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <a href="/login">Login</a>
                  <a href="/signup">Signup</a>
                </>
              )}
            </div>
          </nav>

          <main className="main-content">
            <Routes>
              {/* Public routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/verify-email" element={<VerifyEmail />} />

              {/* Protected routes */}
              <Route
                path="/dashboard"
                element={isAuthenticated ? <Dashboard /> : <Navigate to="/login" />}
              />
              <Route
                path="/create-session"
                element={isAuthenticated ? <CreateSession /> : <Navigate to="/login" />}
              />
              <Route
                path="/join-session"
                element={isAuthenticated ? <JoinSession /> : <Navigate to="/login" />}
              />
              <Route
                path="/session/:sessionId"
                element={isAuthenticated ? <SessionDetails /> : <Navigate to="/login" />}
              />
              <Route
                path="/session/:sessionId/organizer"
                element={isAuthenticated ? <OrganizerDashboard /> : <Navigate to="/login" />}
              />
              <Route
                path="/session/:sessionId/questionnaire"
                element={isAuthenticated ? <QuestionnaireForm /> : <Navigate to="/login" />}
              />
              <Route
                path="/session/:sessionId/responses"
                element={isAuthenticated ? <BrowseResponses /> : <Navigate to="/login" />}
              />
              <Route
                path="/session/:sessionId/claim-giftee"
                element={isAuthenticated ? <ClaimGiftee /> : <Navigate to="/login" />}
              />
              <Route
                path="/verify-2fa"
                element={isAuthenticated ? <Verify2FA /> : <Navigate to="/login" />}
              />

              {/* Default redirect */}
              <Route path="/" element={<Navigate to="/dashboard" />} />
            </Routes>
          </main>
        </div>
      </Router>
    </AuthContext.Provider>
  );
}

export default App;