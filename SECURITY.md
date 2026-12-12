# SECURITY.md

- Store all API keys (`GEMINI_API_KEY`, `OPENROUTER_API_KEY`) strictly in backend `.env` environment variables.
- Never expose API keys to the React frontend or commit `.env` files.
- Validate all user inputs and external provider responses with Pydantic schemas.
- Never log secrets or credentials in application logs.
