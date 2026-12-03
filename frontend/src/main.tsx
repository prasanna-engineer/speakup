// main.tsx — The first file that runs in the browser.
// It "mounts" our React app into <div id="root"> from index.html.

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";

import App from "./App";
import { AuthProvider } from "./auth";
import { ThemeProvider } from "./theme";
import "./index.css";

// React Query remembers ("caches") data from the server so pages load instantly
// and don't refetch the same thing again and again.
const queryClient: QueryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
  // After ANY change (a review, an answer, a finished chat...) XP may have changed,
  // so refresh the progress summary. One rule here instead of one in every page.
  mutationCache: new MutationCache({
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["progress"] }),
  }),
});

// Providers wrap the app so every component inside can use them:
//   BrowserRouter       → page navigation (/login, /vocabulary ...)
//   QueryClientProvider → server data fetching
//   AuthProvider        → who is logged in
//   ThemeProvider       → light/dark mode and accent colour
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider>
      <BrowserRouter>
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <App />
          </AuthProvider>
        </QueryClientProvider>
      </BrowserRouter>
    </ThemeProvider>
  </StrictMode>,
);
