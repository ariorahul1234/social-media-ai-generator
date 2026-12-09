import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import CopyButton from "@/components/CopyButton";
import FieldEditor from "@/components/FieldEditor";
import ProcessingStatus from "@/components/ProcessingStatus";
import StatusBadge from "@/components/StatusBadge";
import type { FieldSpec, Job } from "@/lib/types";

const titleSpec: FieldSpec = {
  name: "title",
  label: "Title",
  kind: "text",
  required: true,
  max_length: 10,
  max_items: null,
  help: "Main headline",
};

const job = (over: Partial<Job> = {}): Job => ({
  id: "j1",
  video_id: "v1",
  job_type: "analyze",
  state: "failed",
  stage: "transcribing",
  progress: 30,
  targets: [],
  warnings: [],
  error_code: "ai_timeout",
  error_message: "The AI provider timed out. Try again.",
  recoverable: true,
  created_at: "",
  started_at: null,
  finished_at: null,
  ...over,
});

describe("CopyButton", () => {
  it("copies text to the clipboard and confirms", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    render(<CopyButton text="hello world" label="Copy all" />);
    fireEvent.click(screen.getByRole("button", { name: "Copy all" }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith("hello world"));
    expect(await screen.findByText("Copied ✓")).toBeInTheDocument();
  });
});

describe("FieldEditor", () => {
  it("edits a field, counts characters and flags over-limit values", async () => {
    const onChange = vi.fn();
    render(<FieldEditor spec={titleSpec} value="Short" onChange={onChange} />);
    const input = screen.getByRole("textbox", { name: "Title" });
    expect(screen.getByText("5/10")).toBeInTheDocument();
    await userEvent.clear(input);
    await userEvent.type(input, "Way too long title");
    expect(onChange).toHaveBeenLastCalledWith("Way too long title");
    expect(input).toHaveAttribute("aria-invalid", "true");
  });

  it("exposes per-field regenerate and copy actions", () => {
    const onRegen = vi.fn();
    render(<FieldEditor spec={titleSpec} value="Hi" onChange={() => {}} onRegenerate={onRegen} />);
    fireEvent.click(screen.getByRole("button", { name: "Regenerate Title" }));
    expect(onRegen).toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Copy Title" })).toBeEnabled();
  });

  it("disables regenerate with a reason while edits are unsaved", () => {
    render(
      <FieldEditor spec={titleSpec} value="Hi" onChange={() => {}} onRegenerate={() => {}} regenerateDisabledReason="Save first" />,
    );
    expect(screen.getByRole("button", { name: "Regenerate Title" })).toBeDisabled();
  });
});

describe("status display", () => {
  it("shows a readable status badge", () => {
    render(<StatusBadge status="generating" />);
    expect(screen.getByTestId("status-badge")).toHaveTextContent("Generating");
  });

  it("shows recoverable errors with a retry button", () => {
    const onRetry = vi.fn();
    render(<ProcessingStatus status="failed" job={job()} onRetry={onRetry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("timed out");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalled();
  });

  it("hides retry for unrecoverable errors", () => {
    render(<ProcessingStatus status="failed" job={job({ recoverable: false })} onRetry={() => {}} />);
    expect(screen.queryByRole("button", { name: "Retry" })).not.toBeInTheDocument();
  });

  it("shows progress while processing", () => {
    render(<ProcessingStatus status="processing" job={job({ state: "processing", error_code: null, progress: 42 })} />);
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "42");
    expect(screen.getByText(/Transcribing speech/)).toBeInTheDocument();
  });
});
