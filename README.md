# PageBrief — AI Web Summarizer

A full-stack practice implementation for a web-scraping assignment: Python standard-library backend, vanilla HTML/CSS/JavaScript frontend, and Google Gemini Developer API. AI-assisted implementation; review and understand the code before presenting it as your work.

## Features

- Responsive interface, light/dark theme, sample article shortcuts and accessible loading/error messages.
- Three summary lengths, source title/link, input and summary word counts, word reduction and backend processing time.
- Copy or export the summary as plain text. Long pages are explicitly marked when only the first 100,000 extracted characters are sent to Gemini.
- No user account or database required.

## Run locally

1. Install Python 3.11 or newer. No third-party packages required.
2. Create a free-tier API key at https://aistudio.google.com/apikey. Copy `.env.example` to `.env` in the repository root and set `GEMINI_API_KEY`. Do not commit `.env`.
3. Run `python app.py` (or `python3 app.py`). Both the frontend and backend are served by this single process. Open http://localhost:8000. Paste a public static HTML article and click Summarize.
4. Run `python -m unittest -v` for local unit tests.

## Architecture

Browser → POST `/api/summarize` → validated outbound HTTP(S) → HTML parser → Gemini API → JSON summary → browser. `GET /healthz` checks server availability, not AI inference. Scraping excludes common non-content elements, prefers article/main content, and caps HTML downloads at 5 MB and AI input at 100,000 extracted characters. Redirects are checked, only public IPs are accepted, and connections use a validated IP with hostname certificate verification for HTTPS. Model instructions treat page text as untrusted data. API secrets stay server-side. The demo admits at most 3 requests per minute and 50 per rolling 24 hours per running process, including failed scrape attempts. These counters reset when an instance restarts or scales to zero; this is a best-effort throttle, not a durable project-wide quota or spending cap. Each successful summary uses one generation call, with no automatic retries or extra token-counting calls. Actual token usage varies by text and language.

## Deploy to Google Cloud Run

Use a separate service and preferably a separate billing-enabled Google Cloud project for this assessment. The Dockerfile packages the frontend and backend in a single container and uses Cloud Run's PORT. No database is needed. Keep API keys outside Git and the container image.

1. Open [Cloud Shell](https://shell.cloud.google.com/), select the intended billing-enabled project, and clone this repository.
2. From the source directory run `bash deploy-cloud-run.sh YOUR_PROJECT_ID`. Enter a free Gemini API key at the hidden prompt. The script creates a dedicated service account and Secret Manager secret, then builds and deploys a public service in asia-south1 (Mumbai). Required permissions include enabling APIs, build/deploy, creating service accounts and managing the dedicated secret.
3. Open the printed service URL and test with a static article.

The service uses minimum zero instances, maximum one instance, 256 MiB memory and a 90-second timeout. These limits reduce but do not eliminate billing and abuse risk. Cloud Run, Cloud Build, Artifact Registry, Secret Manager and network traffic can incur charges. Remove the service, build artifacts and secret when no longer needed.

Default model: `gemini-3.5-flash-lite`, configurable with `GEMINI_MODEL`. Use an eligible free-tier AI Studio project; do not enable paid AI billing for this assessment.

## Updating the existing Cloud Run service

From the cloned repository in Cloud Shell, run `git pull --ff-only`, then `python3 -m unittest -v`. After passing tests, redeploy using `bash deploy-cloud-run.sh YOUR_PROJECT_ID`. The same service name and URL are retained. The existing secret is reused. Verify the browser UI with https://www.w3.org/DesignIssues/LinkedData.html and https://www.w3.org/TR/cooluris/; these public HTML examples are also linked in the interface. Also test https://en.wikipedia.org/wiki/Game_theory after increasing the download limit. Check the returned summary against the source, and verify invalid URLs are rejected.

The JSON API accepts `url` and optional `length` (`brief`, `standard`, or `detailed`); the response includes summary text, source title and URL, input and output word counts, input truncation status and processing time. Unit tests mock external dependencies; live tests need actual network and Gemini credentials.

## Limitations

Basic HTML only; no login, bot-protection bypass or JavaScript rendering. UTF-8 extraction and heuristic main-text selection may not suit all websites. AI output is not guaranteed factual. Real network and AI tests require outbound connectivity and a configured API key. This demonstration is not intended for production public use without stronger rate limits, monitoring and abuse controls.
