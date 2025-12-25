chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  if (changeInfo.status !== "loading") return;
  if (!tab.url) return;

  try {
    const url = new URL(tab.url);
    const domain = url.hostname;

    // Ignore internal / local pages
    if (
      domain.includes("localhost") ||
      domain.includes("127.0.0.1") ||
      domain.startsWith("chrome") ||
      tab.url.includes("warning.html")
    ) return;

    const res = await fetch("http://127.0.0.1:5002/predict_domain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ domain })
    });

    const data = await res.json();

    if (data.result && data.result.toLowerCase().includes("phishing")) {
      chrome.tabs.update(tabId, {
        url: chrome.runtime.getURL("warning.html")
      });
    }

  } catch (err) {
    console.error("Domain check failed:", err);
  }
});
