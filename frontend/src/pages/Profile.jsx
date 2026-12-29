import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Profile({ onBack }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadProfile() {
      try {
        const data = await api("/profile");
        setName(data.name);
        setEmail(data.email);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadProfile();
  }, []);

  async function saveProfile(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    setSaving(true);

    try {
      const body = { name };

      if (password.trim()) {
        body.password = password;
      }

      await api("/profile", {
        method: "PUT",
        body,
      });

      setPassword("");
      setMessage("Profile updated successfully!");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p>Loading profile...</p>;
  }

  return (
    <section className="mx-auto max-w-lg space-y-5">
      <button onClick={onBack} className="underline">
        ← Back to Dashboard
      </button>

      <h2 className="text-2xl font-bold">My Profile</h2>

      <form onSubmit={saveProfile} className="space-y-4">
        <div>
          <label className="mb-1 block font-medium">Full Name</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            className="w-full rounded border p-2"
          />
        </div>

        <div>
          <label className="mb-1 block font-medium">Email</label>
          <input
            type="email"
            value={email}
            disabled
            className="w-full rounded border bg-gray-100 p-2"
          />
        </div>

        <div>
          <label className="mb-1 block font-medium">
            New Password (optional)
          </label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            placeholder="Enter a new password"
            className="w-full rounded border p-2"
          />
        </div>

        {message && <p className="text-green-700">{message}</p>}
        {error && <p className="text-red-700">{error}</p>}

        <button
          type="submit"
          disabled={saving}
          className="rounded bg-blue-600 px-4 py-2 text-white"
        >
          {saving ? "Saving..." : "Save Changes"}
        </button>
      </form>
    </section>
  );
}