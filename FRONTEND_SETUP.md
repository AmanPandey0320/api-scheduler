# API Scheduler - React UI Setup Guide

A modern React UI for the API Scheduler service with real-time metrics, schedule management, and run monitoring.

## Quick Start

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Start the Backend

Make sure your FastAPI backend is running on `http://localhost:8000`:

```bash
# From the project root
cd /home/aman/Documents/projects/api-schdeuler
venv/bin/python -m uvicorn app.main:app --reload
```

### 3. Start the Frontend

```bash
cd frontend
npm run dev
```

The UI will be available at **http://localhost:3000**

## Features

### Dashboard
- Real-time metrics display
- System performance overview
- Schedule and run statistics
- HTTP response monitoring
- Auto-refreshes every 5 seconds

### Targets Management
- Create HTTP targets with custom methods, headers, and body templates
- Edit existing targets
- Delete targets (cascades to schedules and runs)
- Support for GET, POST, PUT, PATCH, DELETE
- JSON header configuration
- Request body templating

### Schedules Management
- Create schedules with three types:
  - **Interval**: Run every N seconds
  - **Cron**: Use cron expressions (e.g., `0 * * * *`)
  - **Window**: Run for N seconds then stop
- Pause/Resume schedules
- Edit schedule metadata
- Delete schedules
- View run counts and failure statistics
- See next run time

### Runs Monitoring
- View execution history
- Filter by status (success, failed, timeout)
- Real-time updates (auto-refresh every 5 seconds)
- Detailed run inspection with:
  - HTTP status codes
  - Response latency
  - Response size
  - Error messages
  - Complete attempt history
  - Request/response headers and bodies

## Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool and dev server
- **TanStack Query** - Server state management and caching
- **React Router** - Client-side routing
- **Tailwind CSS** - Utility-first styling
- **Axios** - HTTP client
- **Lucide React** - Icon library
- **date-fns** - Date formatting

## Architecture

```
frontend/
├── src/
│   ├── components/       # Reusable UI components
│   │   ├── Layout.jsx    # Main layout with navigation
│   │   ├── TargetModal.jsx    # Create/edit target form
│   │   └── ScheduleModal.jsx  # Create/edit schedule form
│   ├── pages/           # Route pages
│   │   ├── Dashboard.jsx      # Metrics overview
│   │   ├── Targets.jsx        # Targets management
│   │   ├── Schedules.jsx      # Schedules management
│   │   ├── Runs.jsx           # Runs list
│   │   └── RunDetails.jsx     # Individual run details
│   ├── lib/
│   │   └── api.js       # API client and endpoints
│   ├── App.jsx          # App routing
│   ├── main.jsx         # Entry point
│   └── index.css        # Global styles
├── package.json
├── vite.config.js       # Vite configuration with API proxy
└── tailwind.config.js   # Tailwind configuration
```

## API Integration

The frontend uses a proxy configured in `vite.config.js` to forward API requests to the backend:

```javascript
server: {
  port: 3000,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    },
  },
}
```

All API calls use the `/api/v1` prefix and are automatically proxied to the backend.

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

## Common Issues

### 1. Connection Refused
**Problem**: Frontend can't connect to backend
**Solution**: Make sure the backend is running on port 8000:
```bash
venv/bin/python -m uvicorn app.main:app --reload
```

### 2. CORS Errors
**Problem**: Browser blocks requests due to CORS
**Solution**: The backend already includes CORS middleware for `http://localhost:3000`. If using a different port, update `app/main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:YOUR_PORT"],
    ...
)
```

### 3. Stale Data
**Problem**: UI shows outdated information
**Solution**: TanStack Query automatically refetches data. You can also manually refresh by navigating away and back.

## Production Build

### 1. Build the frontend
```bash
cd frontend
npm run build
```

This creates an optimized build in the `dist/` folder.

### 2. Serve with FastAPI

You can serve the built frontend from FastAPI using `StaticFiles`:

```python
# In app/main.py
from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="static")
```

Then deploy both backend and frontend together as a single application.

## Customization

### Change Theme Colors

Edit `tailwind.config.js`:
```javascript
theme: {
  extend: {
    colors: {
      primary: {...},
      secondary: {...},
    },
  },
}
```

### Add New Pages

1. Create component in `src/pages/`
2. Add route in `src/App.jsx`
3. Add navigation item in `src/components/Layout.jsx`

### Modify API Endpoints

Update `src/lib/api.js` to add or modify API calls.

## Development Tips

- **Hot Reload**: Changes automatically reload in browser
- **Query Devtools**: Add React Query Devtools for debugging:
  ```bash
  npm install @tanstack/react-query-devtools
  ```
- **Tailwind IntelliSense**: Install VS Code extension for autocomplete

## Support

For issues or questions:
1. Check the API documentation: `API_REFERENCE.md`
2. Review backend logs
3. Check browser console for errors
4. Verify backend is running and accessible
