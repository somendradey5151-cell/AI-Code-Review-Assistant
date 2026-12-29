
import { useState } from "react";
import { api } from "../services/api";

export default function Auth({ onToken }) {
  const [isNew, setNew] = useState(true);
  const [forgotPassword, setForgotPassword] = useState(false);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);

    try {
      const body = Object.fromEntries(new FormData(e.target));

      const result = await api(
        isNew ? "/register" : "/login",
        { method: "POST", body }
      );

      onToken(result.token);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function sendResetLink(e) {
    e.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);

    try {
      const body = Object.fromEntries(new FormData(e.target));

      const result = await api("/forgot-password", {
        method: "POST",
        body,
      });

      setMessage(result.message);
      e.target.reset();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid min-h-[calc(100vh-100px)] w-full items-center gap-12 md:grid-cols-[1.15fr_0.85fr]">

      {/* LEFT SECTION */}
      <section className="space-y-6">

        <p className="inline-block rounded-full bg-blue-100 px-4 py-2 text-sm font-semibold text-blue-700">
          AI-Powered Development Tool
        </p>

        <h2 className="text-4xl font-bold leading-tight text-gray-900">
          Write Better Code.
          <br />
          <span className="text-blue-600">
            Build With Confidence.
          </span>
        </h2>

        <p className="text-lg leading-relaxed text-gray-600">
          Your personal AI Code Review Assistant helps you identify
          coding mistakes, improve code quality, detect potential
          security issues and understand your code better.
        </p>

        <div className="space-y-4 pt-3">

          <div className="flex gap-4">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-100 font-bold text-blue-700">
              01
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">
                Static Code Analysis
              </h3>
              <p className="text-sm text-gray-600">
                Detect syntax errors, code smells and potential
                security vulnerabilities.
              </p>
            </div>
          </div>

          <div className="flex gap-4">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-100 font-bold text-blue-700">
              02
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">
                AI-Powered Feedback
              </h3>
              <p className="text-sm text-gray-600">
                Get understandable suggestions to improve your
                code and learn better programming practices.
              </p>
            </div>
          </div>

          <div className="flex gap-4">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-100 font-bold text-blue-700">
              03
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">
                Code Quality Metrics
              </h3>
              <p className="text-sm text-gray-600">
                Understand code complexity, maintainability
                and overall quality through useful metrics.
              </p>
            </div>
          </div>

        </div>

        <p className="border-t pt-5 text-sm text-gray-500">
          Supporting Python, JavaScript and Java code reviews.
        </p>

      </section>

      {/* RIGHT SECTION */}
      <section className="rounded-xl border border-gray-200 bg-white p-7 shadow-lg">

        {forgotPassword ? (

          <>
            <div className="mb-6">
              <h2 className="text-2xl font-bold text-gray-900">
                Forgot Password?
              </h2>

              <p className="mt-2 text-sm text-gray-600">
                Enter your registered email address.
                We'll send you a password reset link.
              </p>
            </div>

            <form onSubmit={sendResetLink} className="space-y-4">

              <div>
                <label className="mb-1 block text-sm font-medium text-gray-700">
                  Email Address
                </label>

                <input
                  name="email"
                  type="email"
                  placeholder="Enter your registered email"
                  required
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              {error && (
                <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  {error}
                </p>
              )}

              {message && (
                <p className="rounded-lg bg-green-50 p-3 text-sm text-green-700">
                  {message}
                </p>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-blue-600 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:opacity-60"
              >
                {loading ? "Sending..." : "Send Reset Link"}
              </button>

            </form>

            <div className="mt-6 border-t pt-5 text-center">
              <button
                type="button"
                onClick={() => {
                  setForgotPassword(false);
                  setError("");
                  setMessage("");
                }}
                className="text-sm font-semibold text-blue-600 hover:underline"
              >
                Back to Login
              </button>
            </div>
          </>

        ) : (

          <>
            <div className="mb-6">
              <h2 className="text-2xl font-bold text-gray-900">
                {isNew ? "Create Your Account" : "Welcome Back"}
              </h2>

              <p className="mt-2 text-sm text-gray-600">
                {isNew
                  ? "Get started and make your code better."
                  : "Log in to continue reviewing your code."}
              </p>
            </div>

            <form onSubmit={submit} className="space-y-4">

              {isNew && (
                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Full Name
                  </label>

                  <input
                    name="name"
                    type="text"
                    placeholder="Enter your name"
                    required
                    className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"
                  />
                </div>
              )}

              <div>
                <label className="mb-1 block text-sm font-medium text-gray-700">
                  Email Address
                </label>

                <input
                  name="email"
                  type="email"
                  placeholder="Enter your email"
                  required
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium text-gray-700">
                  Password
                </label>

                <input
                  name="password"
                  type="password"
                  placeholder="Enter your password"
                  minLength={8}
                  required
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              {!isNew && (
                <div className="text-right">
                  <button
                    type="button"
                    onClick={() => {
                      setForgotPassword(true);
                      setError("");
                      setMessage("");
                    }}
                    className="text-sm font-semibold text-blue-600 hover:underline"
                  >
                    Forgot Password?
                  </button>
                </div>
              )}

              {error && (
                <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  {error}
                </p>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-blue-600 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:opacity-60"
              >
                {loading
                  ? "Please wait..."
                  : isNew
                    ? "Create Account"
                    : "Log In"}
              </button>

            </form>

            <div className="my-6 border-t"></div>

            <p className="text-center text-sm text-gray-600">
              {isNew
                ? "Already have an account?"
                : "Don't have an account?"}

              <button
                type="button"
                onClick={() => {
                  setNew(!isNew);
                  setError("");
                  setMessage("");
                }}
                className="ml-2 font-semibold text-blue-600 hover:underline"
              >
                {isNew ? "Log In" : "Create Account"}
              </button>
            </p>
          </>

        )}

      </section>

    </div>
  );
}
