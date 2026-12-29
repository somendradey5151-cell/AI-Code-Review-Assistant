import { useEffect, useState } from "react";
import { api } from "../services/api";

const API_BASE =
  (import.meta.env.VITE_API_URL || "http://localhost:5000") + "/api";

const severityColor = {
  high: "border-red-600",
  medium: "border-amber-500",
  low: "border-slate-400",
};

export default function Dashboard() {
  const [list, setList] = useState([]);
  const [review, setReview] = useState(null);
  const [q, setQ] = useState("");
  const [min, setMin] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState("");

  // PROJECT COMPARISON STATES
  const [compareFirst, setCompareFirst] = useState("");
  const [compareSecond, setCompareSecond] = useState("");
  const [comparison, setComparison] = useState(null);
  const [comparing, setComparing] = useState(false);

  const run = async (task) => {
    setError("");

    try {
      await task();
    } catch (e) {
      setError(e.message || "Something went wrong.");
    }
  };

  const load = () =>
    run(async () => {
      const data = await api(
        `/reviews?q=${encodeURIComponent(q)}&min_score=${min}`
      );

      setList(data);
    });

  useEffect(() => {
    load();
  }, [q, min]);

  async function submit(e) {
    e.preventDefault();

    const form = e.target;

    setBusy(true);
    setError("");

    try {
      const result = await api("/reviews", {
        method: "POST",
        body: new FormData(form),
      });

      setReview(result);
      form.reset();

      const history = await api(
        `/reviews?q=${encodeURIComponent(q)}&min_score=${min}`
      );

      setList(history);
    } catch (e) {
      setError(e.message || "Review failed.");
    } finally {
      setBusy(false);
    }
  }

  const remove = () =>
    run(async () => {
      if (!review) return;

      await api(`/reviews/${review.id}`, {
        method: "DELETE",
      });

      setReview(null);
      setComparison(null);

      const history = await api(
        `/reviews?q=${encodeURIComponent(q)}&min_score=${min}`
      );

      setList(history);
    });

  async function downloadReport(format) {
    if (!review) return;

    setDownloading(format);
    setError("");

    try {
      const token = sessionStorage.getItem("token");

      const response = await fetch(
        `${API_BASE}/reviews/${review.id}/export${format === "md" ? "" : `/${format}`}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error("Unable to download the report.");
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);

      const link = document.createElement("a");

      link.href = url;
      link.download = `code-review.${format}`;
      document.body.appendChild(link);
      link.click();
      link.remove();

      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e.message || "Download failed.");
    } finally {
      setDownloading("");
    }
  }

  // PROJECT COMPARISON FUNCTION
  async function compareReviews() {
    if (!compareFirst || !compareSecond) {
      setError("Please select two reviews to compare.");
      return;
    }

    if (compareFirst === compareSecond) {
      setError("Please select two different reviews.");
      return;
    }

    setComparing(true);
    setError("");
    setComparison(null);

    try {
      const result = await api(
        `/reviews/compare?first_id=${compareFirst}&second_id=${compareSecond}`
      );

      setComparison(result);
    } catch (e) {
      setError(e.message || "Comparison failed.");
    } finally {
      setComparing(false);
    }
  }

  const metrics = review?.details?.metrics || {};
  const findings = review?.findings || [];

  const counts = {
    high: findings.filter((f) => f.severity === "high").length,
    medium: findings.filter((f) => f.severity === "medium").length,
    low: findings.filter((f) => f.severity === "low").length,
  };

  return (
    <div className="space-y-8">

      {/* CODE SUBMISSION */}

      <section className="rounded-lg border bg-white p-5 shadow-sm">
        <h2 className="mb-4 text-xl font-bold">
          Submit Code for Review
        </h2>

        <form onSubmit={submit} className="space-y-3">

          <input
            name="project_name"
            placeholder="Project name"
            required
            maxLength={120}
          />

          {/* GITHUB REPOSITORY IMPORT */}

          <div className="space-y-2">
            <label className="block text-sm font-medium">
              Import from GitHub (Public Repository)
            </label>

            <input
              type="url"
              name="github_url"
              placeholder="https://github.com/username/repository"
              className="w-full rounded border border-gray-300 p-3"
            />

            <p className="text-sm text-slate-500">
              Paste a public GitHub repository URL to import its supported
              Python, JavaScript and Java files. Maximum 10 files per review.
            </p>
          </div>

          <label className="block text-sm font-medium">
            Upload Python or JavaScript files
          </label>

          <input
            name="files"
            type="file"
            multiple
            accept=".py,.js,.jsx,.java"
          />

          <p className="text-sm text-slate-500">
            Or paste your code below.
          </p>

          <input
            name="filename"
            placeholder="Filename (example.py)"
          />

          <textarea
            name="code"
            rows="9"
            className="font-mono"
            placeholder="Paste your code here..."
          />

          <button disabled={busy}>
            {busy ? "Analysing code..." : "Review Code"}
          </button>

        </form>
      </section>

      {/* ERROR MESSAGE */}

      {error && (
        <div className="rounded border border-red-300 bg-red-50 p-3 text-red-700">
          {error}
        </div>
      )}

      {/* REVIEW RESULTS */}

      {review && (
        <section className="space-y-5">

          <div className="rounded-lg border bg-white p-5 shadow-sm">

            <h2 className="text-2xl font-bold">
              {review.name}
            </h2>

            <p className="mt-2 text-lg font-semibold">
              Code Quality Score:{" "}
              {review.score ?? "Not scored"}
              {review.score !== null && review.score !== undefined
                ? "/100"
                : ""}
            </p>

            <p className="mt-3 text-slate-600">
              {review.summary}
            </p>

          </div>

          {/* FINDING COUNTS */}

          <div className="grid grid-cols-3 gap-3">

            <div className="rounded-lg border bg-white p-4 text-center">
              <p className="text-2xl font-bold text-red-600">
                {counts.high}
              </p>
              <p className="text-sm">High</p>
            </div>

            <div className="rounded-lg border bg-white p-4 text-center">
              <p className="text-2xl font-bold text-amber-600">
                {counts.medium}
              </p>
              <p className="text-sm">Medium</p>
            </div>

            <div className="rounded-lg border bg-white p-4 text-center">
              <p className="text-2xl font-bold text-slate-600">
                {counts.low}
              </p>
              <p className="text-sm">Low</p>
            </div>

          </div>

          {/* METRICS */}

          <div className="rounded-lg border bg-white p-5 shadow-sm">

            <h3 className="mb-4 text-xl font-bold">
              Code Metrics
            </h3>

            {Object.entries(metrics).map(([file, values]) => (

              <div key={file} className="mb-5">

                <h4 className="mb-2 font-semibold">
                  {file}
                </h4>

                <div className="grid grid-cols-2 gap-3 md:grid-cols-3">

                  {Object.entries(values).map(([key, value]) => (

                    <div
                      key={key}
                      className="rounded border bg-slate-50 p-3"
                    >
                      <p className="text-sm text-slate-500">
                        {key.replaceAll("_", " ")}
                      </p>

                      <p className="text-lg font-bold">
                        {value ?? "N/A"}
                      </p>
                    </div>

                  ))}

                </div>

              </div>

            ))}

            {!Object.keys(metrics).length && (
              <p>No metrics available.</p>
            )}

          </div>

          {/* FINDINGS */}

          <div className="rounded-lg border bg-white p-5 shadow-sm">

            <h3 className="mb-4 text-xl font-bold">
              Code Review Findings
            </h3>

            {!findings.length && (
              <p>No issues detected.</p>
            )}

            {findings.map((f, i) => (

              <div
                key={i}
                className={`mb-4 border-l-4 bg-slate-50 p-4 ${
                  severityColor[f.severity] || severityColor.low
                }`}
              >

                <h4 className="font-bold">
                  {f.severity?.toUpperCase()}: {f.issue}
                </h4>

                <p className="mt-1 text-sm text-slate-500">
                  {f.file_name} — Line {f.line_number ?? "N/A"}
                </p>

                <p className="mt-2">
                  {f.explanation}
                </p>

                <p className="mt-2 text-sm">
                  <b>Suggestion:</b> {f.suggestion}
                </p>

              </div>

            ))}

          </div>

          {/* DOCUMENTATION */}

          {review.details?.documentation && (
            <div className="rounded-lg border bg-white p-5 shadow-sm">

              <h3 className="mb-3 text-xl font-bold">
                Generated Documentation
              </h3>

              <pre className="whitespace-pre-wrap text-sm">
                {review.details.documentation}
              </pre>

            </div>
          )}

          {/* EXPORT OPTIONS */}

          <div className="rounded-lg border bg-white p-5 shadow-sm">

            <h3 className="mb-4 text-xl font-bold">
              Download Review Report
            </h3>

            <div className="flex flex-wrap gap-3">

              <button
                onClick={() => downloadReport("md")}
                disabled={!!downloading}
              >
                {downloading === "md" ? "Downloading..." : "Markdown"}
              </button>

              <button
                onClick={() => downloadReport("html")}
                disabled={!!downloading}
              >
                {downloading === "html" ? "Downloading..." : "HTML"}
              </button>

              <button
                onClick={() => downloadReport("pdf")}
                disabled={!!downloading}
              >
                {downloading === "pdf" ? "Downloading..." : "PDF"}
              </button>

              <button
                onClick={remove}
                disabled={!!downloading}
                className="bg-red-700"
              >
                Delete Review
              </button>

            </div>

          </div>

        </section>
      )}

      {/* PROJECT COMPARISON */}

      <section className="rounded-lg border bg-white p-5 shadow-sm">

        <h2 className="mb-2 text-xl font-bold">
          Compare Projects
        </h2>

        <p className="mb-4 text-sm text-slate-600">
          Compare the quality scores, findings and code metrics
          of two previous reviews.
        </p>

        <div className="grid gap-4 md:grid-cols-2">

          <div>
            <label className="mb-2 block text-sm font-medium">
              First Review
            </label>

            <select
              value={compareFirst}
              onChange={(e) => setCompareFirst(e.target.value)}
              className="w-full"
            >
              <option value="">
                Select first review
              </option>

              {list.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} (Score: {item.score ?? "N/A"})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium">
              Second Review
            </label>

            <select
              value={compareSecond}
              onChange={(e) => setCompareSecond(e.target.value)}
              className="w-full"
            >
              <option value="">
                Select second review
              </option>

              {list.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} (Score: {item.score ?? "N/A"})
                </option>
              ))}
            </select>
          </div>

        </div>

        <button
          onClick={compareReviews}
          disabled={comparing || list.length < 2}
          className="mt-4"
        >
          {comparing ? "Comparing..." : "Compare Reviews"}
        </button>

        {list.length < 2 && (
          <p className="mt-2 text-sm text-slate-500">
            You need at least two previous reviews to use this feature.
          </p>
        )}

        {/* COMPARISON RESULTS */}

        {comparison && (
          <div className="mt-6">

            <h3 className="mb-4 text-lg font-bold">
              Comparison Results
            </h3>

            <div className="grid gap-4 md:grid-cols-2">

              {[comparison.first, comparison.second].map((item) => (

                <div
                  key={item.id}
                  className="rounded-lg border p-4"
                >

                  <h4 className="mb-3 font-bold">
                    {item.project_name}
                  </h4>

                  <p className="mb-4 text-3xl font-bold text-blue-700">
                    {item.score ?? "N/A"}
                    <span className="text-sm text-slate-500">
                      /100
                    </span>
                  </p>

                  <div className="space-y-2 text-sm">

                    <p>
                      <b>High:</b>{" "}
                      <span className="text-red-600">
                        {item.findings.high}
                      </span>
                    </p>

                    <p>
                      <b>Medium:</b>{" "}
                      <span className="text-amber-600">
                        {item.findings.medium}
                      </span>
                    </p>

                    <p>
                      <b>Low:</b>{" "}
                      {item.findings.low}
                    </p>

                    <p>
                      <b>Total Findings:</b>{" "}
                      {item.findings.total}
                    </p>

                  </div>

                  {/* REVIEW SUMMARY */}

                  <div className="mt-4 border-t pt-3">

                    <h5 className="mb-2 font-semibold">
                      Review Summary
                    </h5>

                    <p className="text-sm text-slate-600">
                      {item.summary || "No summary available."}
                    </p>

                  </div>

                  {/* CODE METRICS */}

                  <div className="mt-4 border-t pt-3">

                    <h5 className="mb-2 font-semibold">
                      Code Metrics
                    </h5>

                    {Object.entries(item.metrics || {}).map(
                      ([file, values]) => (

                        <div key={file} className="mb-3">

                          <p className="mb-1 text-sm font-medium">
                            {file}
                          </p>

                          <div className="grid grid-cols-2 gap-2">

                            {Object.entries(values || {}).map(
                              ([key, value]) => (

                                <div
                                  key={key}
                                  className="rounded bg-slate-50 p-2"
                                >
                                  <p className="text-xs capitalize text-slate-500">
                                    {key.replaceAll("_", " ")}
                                  </p>

                                  <p className="font-semibold">
                                    {value ?? "N/A"}
                                  </p>
                                </div>

                              )
                            )}

                          </div>

                        </div>

                      )
                    )}

                    {!Object.keys(item.metrics || {}).length && (
                      <p className="text-sm text-slate-500">
                        No metrics available.
                      </p>
                    )}

                  </div>

                </div>

              ))}

            </div>

          </div>
        )}

      </section>

      {/* REVIEW HISTORY */}

      <section className="rounded-lg border bg-white p-5 shadow-sm">

        <h2 className="mb-4 text-xl font-bold">
          Previous Reviews
        </h2>

        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search by project name"
          className="mb-3"
        />

        <select
          value={min}
          onChange={(e) => setMin(e.target.value)}
          className="mb-4"
        >
          <option value="">Any score</option>
          <option value="50">50 and above</option>
          <option value="80">80 and above</option>
        </select>

        {!list.length && (
          <p className="text-slate-500">
            No previous reviews found.
          </p>
        )}

        <div className="space-y-2">

          {list.map((item) => (

            <button
              key={item.id}
              onClick={() =>
                run(async () => {
                  setReview(
                    await api(`/reviews/${item.id}`)
                  );
                })
              }
              className="flex w-full justify-between bg-slate-100 text-left text-slate-900 hover:bg-slate-200"
            >
              <span>{item.name}</span>

              <span>
                Score: {item.score ?? "N/A"}
              </span>

            </button>

          ))}

        </div>

      </section>

    </div>
  );
}