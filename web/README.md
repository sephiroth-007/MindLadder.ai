# web/ (React + Vite)
```
npm install
npm run dev      # runs on mock data (no backend needed)
```
Set `VITE_API_URL=http://localhost:8000` in `.env` to use the real FastAPI backend.
All API calls live in `src/api.js`; mock engine in `src/mock.js`.
