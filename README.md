# bioreactor-dashboard

Coursework for UCL's *ENGF0001: Engineering Challenges 26-27* course.

# Bioreactor Dashboard

A responsive web dashboard for monitoring and controlling a bioreactor. It provides live sensor readings, historical charts, setpoint controls, and connection status feedback.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
- [Available Commands](#available-commands)
- [Project Structure](#project-structure)

## Features

- Live temperature, pH, and stirring-speed readings
- Historical line charts for the latest 50 sensor packets
- Setpoint controls for each monitored parameter
- Setpoint acceptance and rejection responses
- Connection status indicator
- Responsive Tailwind CSS interface

## Tech Stack

- React 19
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- ESLint

## Prerequisites

- Node.js (a recent LTS release is recommended)
- npm

## Getting Started

1. Clone the repository and enter the project directory:

   ```bash
   git clone https://github.com/christian-boland-ross/bioreactor-dashboard.git
   cd bioreactor-dashboard
   ```

2. Install dependencies:

   ```bash
   npm ci
   ```

   Use `npm install` instead if you need to update the dependency lockfile.

3. Start the Vite development server:

   ```bash
   npm run dev
   ```

4. Open the local URL printed by Vite, normally <http://localhost:5173>.

The development server supports hot module replacement, so changes in `src/` are reflected in the browser automatically.

## Available Commands

| Command | Description |
| --- | --- |
| `npm run dev` | Start the development server |
| `npm run build` | Run the TypeScript project build and create a production bundle |
| `npm run lint` | Run ESLint across the project |
| `npm run preview` | Serve the production build locally for testing |

### Build for Production

Create an optimized bundle in the `dist/` directory:

```bash
npm run build
```

Preview the production bundle locally:

```bash
npm run preview
```

The contents of `dist/` can be deployed to a static web host. No backend server or environment variables are required for the current implementation.

### Run Checks

```bash
npm run lint
npm run build
```

Run these checks before submitting or deploying changes.

## Project Structure

```text
src/
  App.tsx                 # Dashboard composition
  components/
    charts/               # Recharts sensor charts
    controls/             # Setpoint controls
    layout/               # Dashboard layout and metric panels
    sensors/              # Sensor cards
  hooks/                  # Sensor, setpoint, and connection state
  services/               # Mock data and API simulation
  types/                  # Shared TypeScript types
```
