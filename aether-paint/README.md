# Aether Paint (early Android build)

Android 10+ / Kotlin + Jetpack Compose / Chaquopy Python runtime.

## Current scope
- API base URL and API key fields
- OpenAI-compatible `GET /models` discovery
- OpenAI-compatible `POST /chat/completions` chat
- Trusted local Python planner helper with an allow-list validator

## Important limitations
This is an early connection/chat APK, not yet the full drawing editor. It does not currently render editable brush strokes, create real layer stacks, support voice, or translate chat into native drawing commands. Gemini/Anthropic/native provider adapters are not implemented yet. Use an OpenAI-compatible endpoint for this build. API keys are session-only and are not persisted.

Never execute arbitrary Python or code returned by an AI model. Future drawing actions must pass through a strict typed operation validator and undo/budget controls.

## Build
Run the GitHub Actions workflow **Build Aether Paint APK**. The debug APK is uploaded as an Actions artifact.
