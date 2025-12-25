import React, { useState } from "react";

function AuthPage({ onLogin }) {
  const [isLogin, setIsLogin] = useState(false); // false = show signup first
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState({});

  const validate = () => {
    const newErrors = {};
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    const passRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\W).{8,}$/;

    if (!emailRegex.test(email)) newErrors.email = "Invalid email format";
    if (!passRegex.test(password))
      newErrors.password = "Password must be ≥8 chars, include upper, lower, and a symbol";
    if (!isLogin && !name.trim()) newErrors.name = "Name is required";

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!validate()) return;

    // For demo: store user locally
    const userData = { name: name || "User", email };
    onLogin(userData);
  };

  const containerStyle = {
    minHeight: "100vh",
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
    alignItems: "center",
    background: "#f9f9f9",
    color: "#000",
    padding: "1rem",
  };

  const cardStyle = {
    maxWidth: "400px",
    width: "100%",
    background: "#fff",
    borderRadius: "20px",
    padding: "2rem",
    boxShadow: "0 10px 30px rgba(0,0,0,0.1)",
  };

  const inputStyle = {
    width: "100%",
    padding: "0.8rem 1rem",
    marginBottom: "1rem",
    border: "1px solid #ccc",
    borderRadius: "12px",
    fontSize: "1rem",
    outline: "none",
  };

  const buttonStyle = {
    width: "100%",
    padding: "0.8rem",
    borderRadius: "12px",
    border: "none",
    background: "linear-gradient(90deg, #3b82f6, #6366f1)",
    color: "#fff",
    cursor: "pointer",
    fontSize: "1rem",
  };

  const linkStyle = { color: "#3b82f6", cursor: "pointer" };

  return (
    <div style={containerStyle}>
      <div style={cardStyle}>
        <h1 style={{ textAlign: "center", marginBottom: "1rem" }}>
          {isLogin ? "Login" : "Sign Up"}
        </h1>

        <form onSubmit={handleSubmit}>
          {!isLogin && (
            <>
              <input
                type="text"
                placeholder="Full Name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                style={inputStyle}
              />
              {errors.name && <p style={{ color: "red" }}>{errors.name}</p>}
            </>
          )}

          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={inputStyle}
          />
          {errors.email && <p style={{ color: "red" }}>{errors.email}</p>}

          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={inputStyle}
          />
          {errors.password && <p style={{ color: "red" }}>{errors.password}</p>}

          <button type="submit" style={buttonStyle}>
            {isLogin ? "Login" : "Sign Up"}
          </button>
        </form>

        <p style={{ textAlign: "center", marginTop: "1rem" }}>
          {isLogin ? (
            <>
              Don’t have an account?{" "}
              <span style={linkStyle} onClick={() => setIsLogin(false)}>
                Sign Up
              </span>
            </>
          ) : (
            <>
              Already have an account?{" "}
              <span style={linkStyle} onClick={() => setIsLogin(true)}>
                Login
              </span>
            </>
          )}
        </p>
      </div>
    </div>
  );
}

export default AuthPage;
