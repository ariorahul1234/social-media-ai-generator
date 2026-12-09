# Workflow diagram

```mermaid
flowchart TD
    A[Upload video] --> B[Optional topic and preferences]
    B --> C[Validate and store privately]
    C --> D[Background processing]
    D --> E[Extract audio and sample frames]
    E --> F[Transcribe speech]
    E --> G[Analyze visual frames]
    F --> H[Build evidence-based content brief]
    G --> H
    B --> H
    H --> I[Generate platform-specific drafts]
    I --> J[Review and edit]
    J --> K[Copy content]
    J --> L[Save to history]
```
