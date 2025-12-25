import React, { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import "./App.css";

const Login = ({ onLogin }) => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setLoading(true);

    try {
      const res = await axios.post(
        `${process.env.REACT_APP_BACKEND || "http://localhost:5000"}/api/auth/login`,
        { email, password }
      );

      setMessage(res.data.message);

      if (res.data.success) {
        // Save token
        localStorage.setItem("token", res.data.token);

        // Call App.js onLogin to set user state
        if (onLogin) onLogin({ email });

        // Redirect to dashboard
        navigate("/dashboard");
      }
    } catch (err) {
      setMessage(err.response?.data?.message || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="App">
      <nav className="navbar">
        <h2>🛡️ AI Powered Phishing Detector</h2>
      </nav>

      <header className="header">
        <h1>Welcome Back</h1>
        <p>Login to access your dashboard and realtime phishing protections.</p>
      </header>

      <div className="grid-container" style={{ justifyContent: "center" }}>
        <div className="card" style={{ maxWidth: 420 }}>
          <form onSubmit={handleSubmit}>
            <h3>Login</h3>

            <input
              type="email"
              placeholder="Email (user@domain.com)"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />

            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />

            <button className="primary-btn" type="submit" disabled={loading}>
              {loading ? "Logging in..." : "Login"}
            </button>
          </form>

          {message && (
            <div
              className={`result-card ${
                message.toLowerCase().includes("success") ? "safe" : "danger"
              }`}
              style={{ marginTop: 12 }}
            >
              <p>{message}</p>
            </div>
          )}
        </div>
      </div>

      <footer className="footer" style={{ marginTop: 20 }}>
        <p>© 2025 AI Phishing Detector | Built with 💻 Flask + React</p>
      </footer>
    </div>
  );
};

export default Login;
