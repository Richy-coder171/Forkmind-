import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import "reactflow/dist/style.css";
import "./styles.css";
import { App } from "./App";
import { Dashboard } from "./pages/Dashboard";
import { MemoryFeed } from "./pages/MemoryFeed";
import { ConflictInbox } from "./pages/ConflictInbox";
import { AskForkMind } from "./pages/AskForkMind";
import { MemoryGraph } from "./pages/MemoryGraph";

const queryClient = new QueryClient();

const router = createBrowserRouter([
  {
    path: "/",
    element: <App />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: "memories", element: <MemoryFeed /> },
      { path: "conflicts", element: <ConflictInbox /> },
      { path: "ask", element: <AskForkMind /> },
      { path: "graph", element: <MemoryGraph /> }
    ]
  }
]);

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </React.StrictMode>
);

