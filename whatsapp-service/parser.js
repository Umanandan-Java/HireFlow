export function extractJobFromMessage(messageText) {
  const text = (messageText || "").trim();
  if (!text) return null;

  const titleMatch = text.match(/(hiring|looking for)\s+([a-zA-Z0-9\s\-+/]+)/i);
  const companyMatch = text.match(/(company|at)\s*[:\-]?\s*([a-zA-Z0-9\s&]+)/i);
  const locationMatch = text.match(/(location|loc)\s*[:\-]?\s*([a-zA-Z0-9,\s]+)/i);

  const title = titleMatch ? titleMatch[2].trim() : "Job Opportunity";
  const company = companyMatch ? companyMatch[2].trim() : "Unknown Company";
  const location = locationMatch ? locationMatch[2].trim() : "India";

  return {
    title,
    company,
    location,
    source: "whatsapp",
    job_url: `whatsapp://${Date.now()}`,
    description: text,
    job_type: "Unknown"
  };
}
