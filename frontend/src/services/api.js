export async function fetchWorkflowGraph() {
  const response = await fetch("/api/workflow-graph");
  if (!response.ok) {
    throw new Error("Failed to fetch workflow graph");
  }
  return response.json();
}

function parseSseBlock(block) {
  const lines = block.split("\n").filter(Boolean);
  const dataLines = lines
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.replace(/^data:\s?/, ""));

  if (!dataLines.length) {
    return null;
  }

  const joined = dataLines.join("\n");
  return JSON.parse(joined);
}

export async function analyzeStream(idea, onEvent) {
  const response = await fetch("/api/analyze/stream", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ idea }),
  });

  if (!response.ok || !response.body) {
    throw new Error("Failed to start analysis stream");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");

  let buffer = "";
  let finalPayload = null;

  while (true) {
    const { value, done } = await reader.read();
    if (done) {
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() || "";

    for (const block of blocks) {
      const payload = parseSseBlock(block);
      if (!payload) {
        continue;
      }

      onEvent(payload);

      if (payload.type === "workflow_failed") {
        throw new Error(payload.error || "Workflow failed.");
      }

      if (payload.type === "workflow_completed") {
        finalPayload = payload;
      }
    }
  }

  if (buffer.trim()) {
    const payload = parseSseBlock(buffer.trim());
    if (payload) {
      onEvent(payload);
      if (payload.type === "workflow_failed") {
        throw new Error(payload.error || "Workflow failed.");
      }
      if (payload.type === "workflow_completed") {
        finalPayload = payload;
      }
    }
  }

  return finalPayload;
}