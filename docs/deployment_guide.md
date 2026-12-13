# Streamlit Community Cloud deployment

1. Create a public GitHub repository and push this project yourself. Do not add the assessment PDF, `.env`, `.venv` or secrets.
2. In Streamlit Community Cloud, choose **Create app**, select the repository, branch and `app.py`, then deploy.
3. In the app's **Settings → Secrets**, add:

```toml
ADZUNA_APP_ID = "your-id"
ADZUNA_APP_KEY = "your-key"
GOOGLE_API_KEY = "your-gemini-key"
GEMINI_MODEL = "gemini-2.5-flash"
```

The app can run without Gemini, using deterministic clarification and title fallbacks. Adzuna credentials are required for real jobs. No public deployment is performed by this project setup.
