# Quiz + dictation pipeline (free only)

1. `catalog.json` lists grade + subject + the public playlist URL the app uses.
2. `generate.py` reads each playlist page (no YouTube API key), asks Gemini 2.5 Flash
   (free tier) for 5 MCQs per lesson plus 8 words with Arabic meanings for English.
3. It writes `quizzes/<gradeKey>-<subject>.json`, committed by the workflow.
4. The app downloads that file from the same raw GitHub path as `update.json`.

The `GEMINI_API_KEY` secret is already set on this repo. No key ships in the APK.
