import { api } from "./client";

export const listApplications = async () => (await api.get("/tracker/applications")).data;
export const updateStatus = async (jobId, status) => (await api.put(`/tracker/status/${jobId}`, { status })).data;
export const getStats = async () => (await api.get("/tracker/stats")).data;
export const getReminders = async () => (await api.get("/tracker/reminders")).data;
export const getRejectionAnalysis = async () => (await api.get("/tracker/rejection-analysis")).data;
