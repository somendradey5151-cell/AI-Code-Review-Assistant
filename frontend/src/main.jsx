
import { useState } from "react";
import { createRoot } from "react-dom/client";

import Auth from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import Profile from "./pages/Profile";
import ResetPassword from "./pages/ResetPassword";

import "./index.css";

function App() {
  const [token, setToken] = useState(
    sessionStorage.getItem("token")
  );

  const [showProfile, setShowProfile] = useState(false);

  // Read password reset token from the email link
  const [resetToken, setResetToken] = useState(
    new URLSearchParams(window.location.search).get("reset_token")
  );

  const save = (t) => {
    if (t) {
      sessionStorage.setItem("token", t);
    } else {
      sessionStorage.clear();
      setShowProfile(false);
    }

    setToken(t);
  };

  return (
    <main className="min-h-screen w-full px-6 py-6 md:px-12 lg:px-20">

      <header className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold">
          Code Review Assistant
        </h1>

        {token && !resetToken && (
          <div className="flex gap-3">

            <button
              onClick={() => setShowProfile(!showProfile)}
              className="underline"
            >
              {showProfile ? "Dashboard" : "My Profile"}
            </button>

            <button onClick={() => save(null)}>
              Log out
            </button>

          </div>
        )}
      </header>

      {/* PASSWORD RESET PAGE */}
      {resetToken ? (

        <ResetPassword
          token={resetToken}
          onComplete={() => {
            setResetToken(null);

            window.history.replaceState(
              {},
              "",
              "/"
            );
          }}
        />

      ) : token ? (

        /* LOGGED-IN USER PAGES */
        showProfile ? (

          <Profile
            onBack={() => setShowProfile(false)}
          />

        ) : (

          <Dashboard />

        )

      ) : (

        /* LOGIN / REGISTRATION PAGE */
        <Auth onToken={save} />

      )}

    </main>
  );
}

createRoot(
  document.getElementById("root")
).render(<App />);