import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api",
});

export async function uploadVideo(formData) {
  const response = await api.post("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function getStatus(jobId) {
  const response = await api.get(`/status/${jobId}`);
  return response.data;
}

export async function getResult(jobId) {
  const response = await api.get(`/result/${jobId}`);
  return response.data;
}
