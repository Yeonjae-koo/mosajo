import axios from "axios";

export const http = axios.create({
  baseURL: "",   // ✅ 프록시 경유
  timeout: 10000,
});