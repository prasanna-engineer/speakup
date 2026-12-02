// Vite = the tool that runs our React app in development and bundles it for production.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [
    react(),       // Understands JSX/TSX (HTML-like code inside TypeScript)
    tailwindcss(), // Generates CSS from Tailwind class names like "bg-blue-500"
  ],
  server: {
    port: 5173,
    // "Proxy": when the React app calls /api/..., Vite forwards it to the Python server.
    // So the frontend never needs to know the backend's address during development.
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
});
