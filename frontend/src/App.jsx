import { useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";

import WorkflowGraph from "./components/WorkflowGraph";
import { analyzeStream, fetchWorkflowGraph } from "./services/api";

const DEFAULT_IDEA =
  "A platform that helps early-stage startups validate business ideas and build execution plans quickly.";

export default function App() {
  const [idea, setIdea] = useState(DEFAULT_IDEA);
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [showGraph, setShowGraph] = useState(true);
  const [currentNode, setCurrentNode] = useState(null);
  const [nodeOutputs, setNodeOutputs] = useState({});
  const [statusLine, setStatusLine] = useState("Waiting for startup idea...");
  const [reportMarkdown, setReportMarkdown] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchWorkflowGraph()
      .then((payload) => setGraph(payload))
      .catch((_error) => {
        setError("Unable to load workflow graph from backend.");
      });
  }, []);

  const runLabel = useMemo(() => {
    if (isRunning) {
      return "Running Workflow...";
    }
    return "Build Startup Report";
  }, [isRunning]);

  const handleDownload = () => {
    if (!reportMarkdown) {
      return;
    }
    const blob = new Blob([reportMarkdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "startup-builder-report.md";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  };

  const handleRun = async (event) => {
    event.preventDefault();
    const trimmed = idea.trim();
    if (!trimmed || isRunning) {
      return;
    }

    setIsRunning(true);
    setError("");
    setReportMarkdown("");
    setNodeOutputs({});
    setCurrentNode(null);
    setStatusLine("Starting workflow...");

    try {
      await analyzeStream(trimmed, (payload) => {
        switch (payload.type) {
          case "workflow_started": {
            if (payload.graph?.nodes) {
              setGraph(payload.graph);
            }
            setStatusLine("Workflow started.");
            break;
          }
          case "node_started": {
            setCurrentNode(payload.node);
            setStatusLine(`Running node: ${payload.node}`);
            break;
          }
          case "node_completed": {
            setNodeOutputs((prev) => ({
              ...prev,
              [payload.node]: payload.output,
            }));
            setStatusLine(`Completed node: ${payload.node}`);
            break;
          }
          case "workflow_retry": {
            setCurrentNode(null);
            setStatusLine(`Critic requested retry: ${payload.reason}`);
            break;
          }
          case "workflow_completed": {
            setCurrentNode(null);
            setReportMarkdown(payload.report_markdown || "");
            setStatusLine("Workflow completed. Report is ready.");
            break;
          }
          case "workflow_failed": {
            setCurrentNode(null);
            setError(payload.error || "Workflow failed due to backend error.");
            setStatusLine("Workflow failed.");
            break;
          }
          default:
            break;
        }
      });
    } catch (_error) {
      setError("Analysis failed. Ensure backend is running at http://127.0.0.1:8000.");
      setStatusLine("Workflow failed.");
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="page-shell">
      <div className="bg-shape bg-shape-1" aria-hidden="true" />
      <div className="bg-shape bg-shape-2" aria-hidden="true" />

      <header className="hero">
        <div>
          <p className="kicker">Startup Builder</p>
          <h1>From Raw Idea to Investor-Ready Markdown Report</h1>
          <p className="subtitle">
            This interface runs your multi-agent workflow, shows each node in motion, and keeps node outputs inspectable directly on the graph.
          </p>
        </div>

        <div className="top-actions">
          <button
            className="ghost-btn"
            onClick={() => setShowGraph((prev) => !prev)}
            type="button"
          >
            {showGraph ? "Hide Workflow Graph" : "Show Workflow Graph"}
          </button>
          <button
            className="ghost-btn"
            onClick={handleDownload}
            type="button"
            disabled={!reportMarkdown}
          >
            Download Markdown
          </button>
        </div>
      </header>

      {showGraph && (
        <WorkflowGraph
          nodes={graph.nodes}
          edges={graph.edges}
          currentNode={currentNode}
          nodeOutputs={nodeOutputs}
        />
      )}

      <main className="content-grid">
        <section className="control-panel">
          <h2>Startup Idea Input</h2>
          <form onSubmit={handleRun}>
            <label htmlFor="idea-input">Describe your startup idea</label>
            <textarea
              id="idea-input"
              value={idea}
              onChange={(event) => setIdea(event.target.value)}
              rows={8}
              placeholder="Type your startup idea..."
            />
            <button className="primary-btn" type="submit" disabled={isRunning}>
              {runLabel}
            </button>
          </form>

          <div className="status-box" aria-live="polite">
            <strong>Status</strong>
            <p>{statusLine}</p>
          </div>

          {error && (
            <div className="error-box" role="alert">
              {error}
            </div>
          )}
        </section>

        <section className="report-panel">
          <div className="report-header">
            <h2>Generated Markdown Report</h2>
            <span>{reportMarkdown ? "Ready" : "Not generated yet"}</span>
          </div>

          <article className="markdown-card">
            {reportMarkdown ? (
              <ReactMarkdown>{reportMarkdown}</ReactMarkdown>
            ) : (
              <p>
                Submit your startup idea to run the workflow. The final output will appear here as a structured markdown report.
              </p>
            )}
          </article>
        </section>
      </main>
    </div>
  );
}