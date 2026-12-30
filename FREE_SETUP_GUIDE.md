# 5-Minute 100% Free AI Setup Guide (GitHub Pages + Actions)

Zero credit card needed. Your API keys stay hidden inside GitHub Secrets—never on your phone.

## Step 1: Create a Free GitHub Repo
1. Go to https://github.com and create a **public** repository (e.g., `oicl-ao-coach`).
2. Upload ALL files and folders from this zip (`index.html`, `.github/`, `scripts/`, `data/`).

## Step 2: Turn On Free Phone Hosting (GitHub Pages)
1. In your repo, go to **Settings → Pages**.
2. Under **Build and deployment**, pick **Deploy from a branch** → branch `main` → folder `/ (root)` → **Save**.
3. Wait ~1 minute. Open your live link (`https://<your-username>.github.io/oicl-ao-coach/`) on your phone and tap **Add to Home Screen**!

## Step 3: Add Your Free AI Key (Hidden & Safe)
1. Get a free Gemini API key from Google AI Studio: https://aistudio.google.com/apikey
2. In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret**.
3. Name: `GEMINI_API_KEY`, Value: paste your key → **Add secret**.
4. *(Optional)* Add `YOUTUBE_API_KEY` from Google Cloud Console (free quota) if you also want daily checks for newly uploaded OICL AO YouTube videos.

## Step 4: Turn On Daily Auto-Refresh
1. Open the **Actions** tab in your repo → click **Daily Free AI Refresh (OICL AO)** → **Run workflow** once to test.
2. From now on it runs automatically every morning at **5:30 AM IST**, adds 6 fresh OICL/BDS questions to `data/questions.json`, and keeps your keys completely hidden.
3. On your phone app, open **Question Bank** and tap **Sync AI Feed** anytime to pull the latest questions and save them offline!
