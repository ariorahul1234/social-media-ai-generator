# User Guide and Visual Documentation Requirements

Claude must create a user-facing `docs/USER_GUIDE.md` with clear, beginner-friendly instructions for operating the completed application.

## Required chapters

1. What the application does and does not do.
2. System requirements and account/API setup.
3. How to start the application locally.
4. How to open the dashboard.
5. How to upload a video.
6. How to add optional topic, audience, language, tone, and context.
7. How to choose platforms and YouTube format.
8. How to start analysis and understand processing states.
9. How to review transcript and video analysis.
10. How to review and edit platform results.
11. How to copy one field or all platform content.
12. How to regenerate a platform or field.
13. How to find previous generations.
14. How to delete a video and its data.
15. Troubleshooting common upload, processing, and AI errors.
16. Privacy, storage, and API cost notes.

## Image requirements

Create `docs/IMAGES/` and include original, useful visuals:
- `system-workflow.svg`: upload-to-results workflow.
- `architecture.svg`: frontend/backend/worker/storage/AI architecture.
- `upload-screen-guide.svg`: annotated illustration of upload screen.
- `processing-states.svg`: explanation of queued, processing, completed, and failed states.
- `results-screen-guide.svg`: annotated illustration of platform tabs, editable fields, and copy buttons.
- `history-delete-guide.svg`: how to find and delete previous generations.

Use actual screenshots of the implemented app only after the app exists and is running. If screenshots cannot be captured, create clearly labeled wireframe illustrations instead. Never label a wireframe as a screenshot.

In the guide, place each image near the relevant instructions and add alt text/captions. Images must be readable, labeled, and consistent with the actual UI. Include Mermaid diagrams where they improve clarity, but also provide rendered SVG/PNG visuals so the guide is easy to read in common Markdown viewers.

## Writing style

- Assume the reader is not a developer.
- Use numbered steps and short explanations.
- Explain what each button does.
- Include expected outcomes after each major action.
- Include troubleshooting steps and explain what information to share when asking for help.
