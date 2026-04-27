import { api } from "./client";

export const fetchJobs = async (params = {}) => (await api.get("/jobs", { params })).data;
export const fetchSources = async () => (await api.post("/jobs/fetch")).data;
export const searchJobs = async (q) => (await api.get(`/jobs/search?q=${encodeURIComponent(q)}`)).data;
export const tailorResume = async (jobId) => (await api.post(`/resume/tailor/${jobId}`)).data;
export const downloadResumeUrl = (jobId) => `${api.defaults.baseURL}/resume/download/${jobId}`;
export const applyToJob = async (jobId) => (await api.post(`/tracker/apply/${jobId}`)).data;
export const parseJobUrl = async (url) => (await api.post("/jobs/parse-url", { url })).data;
export const fetchSourceConfigs = async () => (await api.get("/jobs/sources")).data;
export const updateSourceConfig = async (sourceName, payload) => (await api.put(`/jobs/sources/${sourceName}`, payload)).data;
export const getTailoredResume = async (jobId) => (await api.get(`/resume/${jobId}`)).data;
export const getCoverLetter = async (jobId) => (await api.get(`/resume/cover-letter/${jobId}`)).data;
export const updateCoverLetter = async (jobId, coverLetter) =>
  (await api.put(`/resume/cover-letter/${jobId}`, { cover_letter: coverLetter })).data;
export const getKeywordDensity = async (jobId) => (await api.get(`/resume/keywords/${jobId}`)).data;
export const getJobDescription = async (jobId) => (await api.get(`/jobs/${jobId}/jd`)).data;
export const getJobAnalysis = async (jobId) => (await api.get(`/resume/jd/${jobId}`)).data;
