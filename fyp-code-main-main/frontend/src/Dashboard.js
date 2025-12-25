import React, { useState, useEffect } from "react";
import axios from "axios";
import "./App.css";
import io from "socket.io-client";
import debounce from "lodash.debounce";

const BACKEND = process.env.REACT_APP_BACKEND || "http://localhost:5002";






function App() {
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [urls, setUrls] = useState("");
  const [domain, setDomain] = useState("");
  const [result, setResult] = useState("");
  const [loading, setLoading] = useState(false);
  const [emails, setEmails] = useState([]);
  const [query, setQuery] = useState("");
  const [liveResult, setLiveResult] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [threatFeed, setThreatFeed] = useState([]);

  const [sqliLoading, setSqliLoading] = useState(false);


  const [faqOpen, setFaqOpen] = useState(null);
  const fullText = "AI Powered Phishing Detector";
const [typedText, setTypedText] = useState("");
const [chatOpen, setChatOpen] = useState(false);
const [chatInput, setChatInput] = useState("");
const [issueText, setIssueText] = useState("");
const [issueSent, setIssueSent] = useState(false);

const [messages, setMessages] = useState([
  { sender: "bot", text: "Hi 👋 I’m your Security Assistant. Ask me anything!" }
]);






  

  // Gmail polling
useEffect(() => {
  const fetchPolledEmails = async () => {
    try {
      const res = await axios.get(`${BACKEND}/get_polled_emails`);
      const data = res.data || [];


       
      // Remove duplicates using subject + result
      const uniqueEmails = Array.from(
        new Map(
          data.map((item) => [
            `${item.subject?.trim()}|${item.result?.trim()}`,
            item,
          ])
        ).values()
      );

      setEmails(uniqueEmails.reverse()); // show newest first
    } catch (error) {
      console.error("Error fetching polled emails:", error);
    }
  };

  fetchPolledEmails();
  const interval = setInterval(fetchPolledEmails, 10000);
  return () => clearInterval(interval);
}, []);



// Threat feed polling
useEffect(() => {
  const fetchThreatFeed = async () => {
    try {
      const res = await axios.get(`${BACKEND}/get_threat_feed`);
      setThreatFeed(res.data || []);
    } catch (err) {
      console.error("Threat feed error:", err);
    }
  };

  fetchThreatFeed();
  const interval = setInterval(fetchThreatFeed, 15000); // every 15 sec
  return () => clearInterval(interval);
}, []);



  // Realtime SQLi alerts
  useEffect(() => {
    const socket = io(BACKEND, { transports: ["websocket", "polling"] });
    socket.on("sqli_alert", (payload) => {
      setAlerts((prev) => [payload, ...prev].slice(0, 100));
    });
    return () => socket.disconnect();
  }, []);

  // Debounced SQLi predictor
  const debouncedPredict = React.useRef(
    debounce(async (txt) => {
      if (!txt || txt.trim().length < 3) {
        setLiveResult(null);
        setSqliLoading(false);
        return;
      }
      try {
        setSqliLoading(true);
        const res = await axios.post(`${BACKEND}/predict_sqli`, { text: txt });
        setLiveResult(res.data);
      } catch (err) {
        console.error("SQLi predict error:", err);
      } finally {
        setSqliLoading(false);
      }
    }, 300)
  ).current;

  useEffect(() => {
    setSqliLoading(true);
    debouncedPredict(query);
    return () => debouncedPredict.cancel && debouncedPredict.cancel();
  }, [query, debouncedPredict]);

  const handleEmailSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResult("");
    try {
      const response = await fetch(`${BACKEND}/predict_email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject, body, urls }),
      });
      const data = await response.json();
      setResult(data.result);
    } catch {
      setResult("❌ Error connecting to backend.");
    }
    setLoading(false);
  };

  const handleDomainSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResult("");
    try {
      const response = await fetch(`${BACKEND}/predict_domain`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ domain }),
      });
      const data = await response.json();
      setResult(data.result);
    } catch {
      setResult("❌ Error connecting to backend.");
    }
    setLoading(false);
  };

  const handleReset = () => {
    setSubject("");
    setBody("");
    setUrls("");
    setDomain("");
    setResult("");
    setQuery("");
    setLiveResult(null);
  };
  useEffect(() => {
    let index = 0;
    let isDeleting = false;
  
    const interval = setInterval(() => {
      setTypedText((prev) => {
        if (!isDeleting) {
          const next = fullText.slice(0, index + 1);
          index++;
  
          if (index === fullText.length) {
            setTimeout(() => (isDeleting = true), 1000);
          }
          return next;
        } else {
          const next = prev.slice(0, -1);
          if (next.length === 0) {
            isDeleting = false;
            index = 0;
          }
          return next;
        }
      });
    }, 120); // typing speed
  
    return () => clearInterval(interval);
  }, []);
  


  const faqs = [
    {
      question: "What is this AI-Powered Phishing Detection System?",
      answer:
        "It is a machine learning based system that detects phishing attempts by analyzing emails, domains, and SQL queries."
    },
    {
      question: "How does the system detect phishing emails?",
      answer:
        "The system uses trained Random Forest models that analyze email text, URLs, sender behavior, and suspicious patterns."
    },
    {
      question: "Can I manually check an email for phishing?",
      answer:
        "Yes. Users can paste email content into the system and instantly get a phishing or legitimate result."
    },
    {
      question: "Does the system scan my Gmail automatically?",
      answer:
        "Yes. It securely polls only your Gmail inbox and analyzes emails without accessing other user accounts."
    },
    {
      question: "Are my emails stored or shared?",
      answer:
        "No. Emails are only processed for detection and are not shared with any third party."
    },
    {
      question: "How does domain phishing detection work?",
      answer:
        "Users can input a domain, and the system extracts URL features to identify whether it is malicious or safe."
    },
    {
      question: "What is SQL Injection detection in this system?",
      answer:
        "The system analyzes SQL queries to detect injection attacks using a dedicated machine learning model."
    },
    {
      question: "What machine learning models are used?",
      answer:
        "Three separate Random Forest models trained for email phishing, domain phishing, and SQL injection detection."
    },
    {
      question: "What technologies are used in this project?",
      answer:
        "Frontend is built with React, backend with Flask, and machine learning with Scikit-learn."
    }
  ];


  const sendMessage = async () => {
    if (!chatInput.trim()) return;
  
    const userMsg = { sender: "user", text: chatInput };
    setMessages((prev) => [...prev, userMsg]);
    setChatInput("");
  
    try {
      const res = await axios.post(`${BACKEND}/chat`, {
        message: chatInput
      });
  
      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: res.data.reply }
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: "❌ Chat service unavailable." }
      ]);
    }
  };


  const submitIssue = async () => {
    if (!issueText.trim()) return;
  
    try {
      await axios.post(`${BACKEND}/report_issue`, {
        message: issueText
      });
      setIssueSent(true);
      setIssueText("");
    } catch (err) {
      alert("Failed to send issue");
    }
  };
  
  
  
 

  return (
    <div className="App">
      {/* ===== Navbar ===== */}
      <nav className="navbar">
      <h2 className="typing-title">
  🛡️ <span>{typedText}</span>
</h2>

        

      </nav>
      {/* ===== Dashboard Intro Section ===== */}
<div className="intro-section">
  <h1>Welcome to Your Security Dashboard 🔐</h1>
  <p>
    This dashboard uses AI and real-time threat intelligence to protect you from
    phishing attacks, malicious domains, and SQL injection attempts.
  </p>
  <p>
    Analyze emails, check suspicious domains, monitor Gmail activity, and detect SQLi —
    all in one place.
  </p>

  <button className="logout-btn" onClick={() => window.location.href = "/login"}>
    Logout
  </button>
  <button className="reset-btn" type="button" onClick={handleReset}>
        Reset
      </button>
</div>





      
     


      {/* ===== Highlight Result FIRST ===== */}
      {loading && <div className="loader"></div>}

      {result && (
        <div
          className={`result-card ${
            result.toLowerCase().includes("phish")
              ? "danger"
              : result.toLowerCase().includes("legit")
              ? "safe"
              : ""
          }`}
        >
          <h3>🔎 Detection Result</h3>
          <p>{result}</p>
        </div>
      )}

      

      {/* ===== Forms ===== */}
      <div className="grid-container1">
        <div className="card">
          <form onSubmit={handleEmailSubmit} className="form-section">
            <h3>📧 Check Email</h3>
            <input
              type="text"
              placeholder="Email Subject"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              required
            />
            <textarea
              placeholder="Email Body"
              value={body}
              onChange={(e) => setBody(e.target.value)}
              rows={5}
              required
            />
            <input
              type="text"
              placeholder="Email URLs (optional)"
              value={urls}
              onChange={(e) => setUrls(e.target.value)}
            />
            <button type="submit" className="primary-btn">
              Go
            </button>
          </form>
        </div>

        <div className="card">
          <form onSubmit={handleDomainSubmit} className="form-section">
            <h3>🌐 Check Website Domain</h3>
            <input
              type="text"
              placeholder="Enter website domain (e.g. example.com)"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              required
            />
            <button type="submit" className="primary-btn">
              Go
            </button>
          </form>
        </div>
      </div>



      {/* ===== Gmail Section Moved Up ===== */}
      <div className="card gmail-section">
        <h3>📬 Recent Gmail Detections</h3>
        {emails.length === 0 ? (
          <p>No emails processed yet...</p>
        ) : (
          <ul className="email-list">
            {emails.map((email, idx) => (
              <li
                key={idx}
                className={email.result.includes("Phish") ? "phish" : "legit"}
              >
                <strong>{email.subject}</strong>
                <br />
                <small>{email.result}</small>
              </li>
            ))}
          </ul>
        )}
      </div>







      



  


      {/* ===== SQLi Detector ===== */}
      <div className="card">
        <h3>🧪 SQLi Detector (Live & Realtime)</h3>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          rows={5}
          placeholder="Type SQL here..."
          style={{
            width: "90%",
            padding: 10,
            borderRadius: 6,
            border: "1px solid #ddd",
          }}
        />
        <div style={{ marginTop: 8 }}>
          <strong>Status:</strong>{" "}
          {sqliLoading
            ? "Checking..."
            : liveResult
            ? liveResult.flagged
              ? "Flagged as SQLi ⚠️"
              : "Looks safe ✅"
            : "No input"}
        </div>
      </div>


      <div className="faq-container">
  <h2 className="faq-title">Frequently Asked Questions</h2>

  {faqs.map((faq, index) => (
    <div className="faq-item" key={index}>
      <button
        className="faq-question"
        onClick={() =>
          setFaqOpen(faqOpen === index ? null : index)
        }
      >
        {faq.question}
        <span
          className={`faq-icon ${faqOpen === index ? "open" : ""}`}
        >
          +
        </span>
      </button>

      {faqOpen === index && (
        <div className="faq-answer">
          {faq.answer}
        </div>
      )}
    </div>
  ))}
</div>


{/* ===== Chatbot ===== */}
<div className={`chatbot ${chatOpen ? "open" : ""}`}>
  <div className="chat-header" onClick={() => setChatOpen(!chatOpen)}>
    🤖 Security Assistant
  </div>

  {chatOpen && (
    <div className="chat-body">
      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`msg ${msg.sender}`}>
            {msg.text}
          </div>
        ))}
      </div>

      <div className="chat-input">
        <input
          value={chatInput}
          onChange={(e) => setChatInput(e.target.value)}
          placeholder="Ask about phishing, domains, SQLi..."
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
        />
        <button onClick={sendMessage}>Send</button>
      </div>
    </div>
  )}
</div>
<div className="card threat-feed">
  <h3>🌍 Global Threat Feed</h3>

  {threatFeed.length === 0 ? (
    <p>No threat updates available</p>
  ) : (
    <ul>
      {threatFeed.map((item, idx) => (
        <li key={idx} className={`threat ${item.severity}`}>
          <span className="dot"></span>
          {item.title}
        </li>
      ))}
    </ul>
  )}
</div>



     


<div className="info-card">
  <h3 className="info-title">💡 Security Tips</h3>
  <ul>
    <li>🔒 Never click on unknown links in emails.</li>
    <li>🌐 Check website domains carefully before submitting credentials.</li>
    <li>🧩 Use unique, strong passwords for each account.</li>
    <li>🛡️ Monitor SQL queries and web inputs for suspicious activity.</li>
  </ul>
</div>


{/* ===== Report Issue ===== */}
<div className="card">
  <h3>🆘 Report a Security Issue</h3>

  <textarea
    placeholder="Describe your problem..."
    value={issueText}
    onChange={(e) => setIssueText(e.target.value)}
    rows={4}
    style={{ width: "100%", padding: 10 }}
  />

  <button
    onClick={submitIssue}
    className="primary-btn"
    style={{ marginTop: 10 }}
  >
    Submit Issue
  </button>

  {issueSent && (
    <p style={{ color: "green", marginTop: 8 }}>
      ✅ Issue sent to admin
    </p>
  )}
</div>







      <footer className="footer">
        <p>© 2025 AI Phishing Detector | Built with 💻 Flask + React</p>
        
      </footer>
    </div>
  );
}

export default App;
