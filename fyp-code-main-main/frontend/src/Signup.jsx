import React, { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import "./App.css";

const Signup = ({ onSignup }) => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const validateEmail = (email) => /\S+@\S+\.\S+/.test(email);
  const validatePassword = (password) =>
    /^(?=.*[a-z])(?=.*[A-Z]).{8,}$/.test(password);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");

    if (!validateEmail(email)) {
      setMessage("Invalid email format (example: user@domain.com).");
      return;
    }
    if (!validatePassword(password)) {
      setMessage(
        "Password must be at least 8 characters and include uppercase and lowercase letters."
      );
      return;
    }

    setLoading(true);
    try {
      await axios.post(
        `${process.env.REACT_APP_BACKEND || "http://localhost:5000"}/api/auth/signup`,
        { email, password }
      );
      setMessage("Registered successfully. Redirecting to login...");

      // **Set signedUp flag only, do NOT log in**
      if (onSignup) onSignup();

      setTimeout(() => navigate("/login"), 900);
    } catch (err) {
      setMessage(err.response?.data?.message || "Signup failed. Try again.");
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
        <h1>Create your account</h1>
        <p>Sign up to access the dashboard and realtime protections.</p>
      </header>

      <div className="grid-container" style={{ justifyContent: "center" }}>
        <div className="card" style={{ maxWidth: 420 }}>
          <form onSubmit={handleSubmit}>
            <h3>Sign Up</h3>

            <input
              type="email"
              placeholder="Email (user@domain.com)"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />

            <input
              type="password"
              placeholder="Password (min 8 chars, upper & lower case)"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />

            <button className="primary-btn" type="submit" disabled={loading}>
              {loading ? "Signing up..." : "Sign Up"}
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

export default Signup;

