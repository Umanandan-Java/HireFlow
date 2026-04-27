import { useEffect, useState } from "react";
import { getProfile, rematchAll, updateProfileDetails, updateSkills, uploadProfile } from "../api/profileApi";

export default function ProfilePage() {
  const [profile, setProfile] = useState(null);
  const [details, setDetails] = useState({
    name: "",
    email: "",
    phone: "",
    linkedin_url: "",
    github_url: ""
  });
  const [skills, setSkills] = useState("");
  const [file, setFile] = useState(null);
  const [message, setMessage] = useState("");

  const loadProfile = async () => {
    const data = await getProfile();
    setProfile(data);
    setSkills((data.skills || []).join(", "));
    setDetails({
      name: data.name || "",
      email: data.email || "",
      phone: data.phone || "",
      linkedin_url: data.linkedin_url || "",
      github_url: data.github_url || ""
    });
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const handleUpload = async () => {
    if (!file) return;
    const res = await uploadProfile(file);
    setMessage(res.message);
    await loadProfile();
  };

  const handleSkillsSave = async () => {
    const payload = skills
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean);
    await updateSkills(payload);
    setMessage("Skills updated");
    await loadProfile();
  };

  const handleRematch = async () => {
    const res = await rematchAll();
    setMessage(`Re-matched ${res.updated_jobs} jobs.`);
  };

  const handleDetailsSave = async () => {
    const res = await updateProfileDetails(details);
    setMessage(res.message || "Profile details updated");
    await loadProfile();
  };

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 text-lg font-semibold">Upload Resume</h2>
        <div className="flex flex-wrap items-center gap-2">
          <input type="file" accept=".pdf,.docx" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          <button className="rounded bg-slate-900 px-3 py-1 text-sm text-white" onClick={handleUpload}>
            Upload
          </button>
          <button className="rounded bg-blue-600 px-3 py-1 text-sm text-white" onClick={handleRematch}>
            Re-run Match
          </button>
        </div>
      </section>
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 text-lg font-semibold">Profile Details</h2>
        <div className="grid gap-3 md:grid-cols-2">
          <input
            className="rounded border border-slate-300 p-2 text-sm"
            placeholder="Full name"
            value={details.name}
            onChange={(e) => setDetails((current) => ({ ...current, name: e.target.value }))}
          />
          <input
            className="rounded border border-slate-300 p-2 text-sm"
            placeholder="Email"
            value={details.email}
            onChange={(e) => setDetails((current) => ({ ...current, email: e.target.value }))}
          />
          <input
            className="rounded border border-slate-300 p-2 text-sm"
            placeholder="Phone"
            value={details.phone}
            onChange={(e) => setDetails((current) => ({ ...current, phone: e.target.value }))}
          />
          <input
            className="rounded border border-slate-300 p-2 text-sm"
            placeholder="LinkedIn URL"
            value={details.linkedin_url}
            onChange={(e) => setDetails((current) => ({ ...current, linkedin_url: e.target.value }))}
          />
          <input
            className="rounded border border-slate-300 p-2 text-sm md:col-span-2"
            placeholder="GitHub URL"
            value={details.github_url}
            onChange={(e) => setDetails((current) => ({ ...current, github_url: e.target.value }))}
          />
        </div>
        <button className="mt-3 rounded bg-slate-900 px-3 py-1 text-sm text-white" onClick={handleDetailsSave}>
          Save Details
        </button>
      </section>
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 text-lg font-semibold">Skills</h2>
        <textarea
          className="min-h-24 w-full rounded border border-slate-300 p-2 text-sm"
          value={skills}
          onChange={(e) => setSkills(e.target.value)}
        />
        <button className="mt-2 rounded bg-emerald-600 px-3 py-1 text-sm text-white" onClick={handleSkillsSave}>
          Save Skills
        </button>
      </section>
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-2 text-lg font-semibold">Profile Summary</h2>
        <p className="text-sm text-slate-700">Name: {profile?.name || "Candidate"}</p>
        <p className="text-sm text-slate-700">Email: {profile?.email || "-"}</p>
        <p className="text-sm text-slate-700">Phone: {profile?.phone || "-"}</p>
        <p className="text-sm text-slate-700">LinkedIn: {profile?.linkedin_url || "-"}</p>
        <p className="text-sm text-slate-700">GitHub: {profile?.github_url || "-"}</p>
      </section>
      {message && <p className="text-sm text-slate-700">{message}</p>}
    </div>
  );
}
