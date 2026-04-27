import { api } from "./client";

export const getProfile = async () => (await api.get("/profile")).data;
export const uploadProfile = async (file) => {
  const formData = new FormData();
  formData.append("file", file);
  return (await api.post("/profile/upload", formData)).data;
};
export const updateSkills = async (skills) => (await api.put("/profile/skills", { skills })).data;
export const rematchAll = async () => (await api.post("/profile/match-all")).data;
export const updateProfileDetails = async (payload) => (await api.put("/profile", payload)).data;
