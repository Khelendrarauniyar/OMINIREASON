OmniReason Frontend (Zero-Dependency)

Run locally with Python static server:

1) Open terminal at repository root
2) Start server:
   .\.venv310\Scripts\python.exe -m http.server 5173 --directory frontend
3) Open browser:
   http://127.0.0.1:5173

Requirements:
- API running at http://127.0.0.1:8000 (or update Base URL in UI)
- If OMNI_API_AUTH_REQUIRED=true, enter API key in UI

This frontend supports:
- Query submission with question + evidence
- Option controls (top_k, rerank_k, include_reasoning)
- Answer rendering
- Verification verdict and claim checks
- Evidence panel
- Trace panel
