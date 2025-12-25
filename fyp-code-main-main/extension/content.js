console.log("🛡️ AI SQL Firewall content script ACTIVE on", location.href);

const BACKEND = "http://127.0.0.1:5002";




document.addEventListener(
  "submit",
  async (e) => {
    const form = e.target;

    // Stop submission FIRST
    e.preventDefault();

    // Collect safe inputs only
    let combined = "";
    form.querySelectorAll(
      "input[type='text'], input[type='search'], textarea"
    ).forEach(el => {
      combined += " " + el.value;
    });

    if (!combined.trim()) {
      form.submit(); // nothing to check
      return;
    }

    try {
      const res = await fetch(`${BACKEND}/predict_sqli`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: combined })
      });

      const data = await res.json();

      if (data.flagged) {
        alert(
          "🚨 SQL Injection Blocked!\n\n" +
          `Confidence: ${data.ml_proba}\n\n` +
          "This request was stopped by AI SQL Firewall."
        );
        return; // ❌ block
      }

      // ✅ safe → allow submission
      form.submit();

    } catch (err) {
      console.error("AI SQL Firewall error:", err);
      // Fail-open to avoid breaking sites
      form.submit();
    }
  },
  true // capture phase (IMPORTANT)
);
