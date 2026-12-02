// main.tsx — The first file that runs in the browser.
// It "mounts" our React app into <div id="root"> from index.html.

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import App from "./App";
import { AuthProvider } from "./auth";
import "./index.css";

// React Query remembers ("caches") data from the server so pages load instantly
// and don't refetch the same thing again and again.
const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

// Providers wrap the app so every component inside can use them:
//   BrowserRouter       → page navigation (/login, /vocabulary ...)
//   QueryClientProvider → server data fetching
//   AuthProvider        → who is logged in
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </QueryClientProvider>
    </BrowserRouter>
  </StrictMode>,
);
