import React, { useState, useEffect } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import AdminPanel from "./admin";

import Signup from "./Signup";
import Login from "./Login";
import Dashboard from "./Dashboard";

function App() {
  const [user, setUser] = useState(null);
  const [signedUp, setSignedUp] = useState(false);

  useEffect(() => {
    // === DEV: clear old data to always start with Signup first ===
    localStorage.removeItem("user");
    localStorage.removeItem("signedUp");
    setUser(null);
    setSignedUp(false);

    // === End DEV ===

    // If you want to preserve sessions, uncomment this instead:
    // const signupFlag = localStorage.getItem("signedUp");
    // if (signupFlag) setSignedUp(true);
    // const storedUser = localStorage.getItem("user");
    // if (storedUser) setUser(JSON.parse(storedUser));
  }, []);

  const handleSignup = () => {
    localStorage.setItem("signedUp", "true");
    setSignedUp(true);
  };

  const handleLogin = (userData) => {
    localStorage.setItem("user", JSON.stringify(userData));
    setUser(userData);
  };

  const handleLogout = () => {
    localStorage.removeItem("user");
    setUser(null);
  };

  return (
    <Router>
      <Routes>
        {/* Signup route */}
        <Route
          path="/"
          element={!signedUp ? <Signup onSignup={handleSignup} /> : <Navigate to="/login" />}
        />
        <Route
          path="/signup"
          element={!signedUp ? <Signup onSignup={handleSignup} /> : <Navigate to="/login" />}
        />

        {/* Login route */}
        <Route
          path="/login"
          element={
            signedUp
              ? !user
                ? <Login onLogin={handleLogin} />
                : <Navigate to="/dashboard" />
              : <Navigate to="/signup" />
          }
        />

        {/* Dashboard route */}
        <Route
          path="/dashboard"
          element={
            user ? (
              <Dashboard onLogout={handleLogout} user={user} />
            ) : (
              <Navigate to="/login" />
            )
          }
        />

        {/* ⭐ Admin Panel route */}
        <Route
          path="/admin"
          element={user ? <AdminPanel user={user} /> : <Navigate to="/login" />}
        />

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Router>
  );
}

export default App;
