/*
 * The starting point of the React app.
 *   BrowserRouter    -> enables page URLs (/projects, /tasks/5 ...)
 *   FeedbackProvider -> toasts + confirm dialogs available everywhere
 *   AuthProvider     -> makes the logged-in user available everywhere
 */
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AuthProvider } from "./context/AuthContext";
import { FeedbackProvider } from "./context/FeedbackContext";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <FeedbackProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </FeedbackProvider>
    </BrowserRouter>
  </React.StrictMode>
);
