# SafeVoice

### AI-Assisted Digital Safety, Awareness & Evidence Preservation Platform

SafeVoice is a survivor-centred digital safety platform designed to help individuals recognize technology-facilitated abuse, understand their options, preserve digital evidence, and access practical safety guidance.

The platform combines an AI-powered awareness assistant with secure evidence capture and management tools. It aims to make digital safety support more accessible while prioritizing user autonomy, privacy, confidentiality, and responsible AI.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Evidence Management](#evidence-management)
- [AI Awareness Assistant](#ai-awareness-assistant)
- [Privacy and Security](#privacy-and-security)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Deployment](#deployment)
- [Responsible AI](#responsible-ai)
- [Project Status](#project-status)

---

## Overview

Technology-facilitated abuse can involve harassment, stalking, impersonation, threats, sextortion, unauthorized sharing of intimate images, and other forms of digital exploitation.

Survivors may struggle to identify abusive patterns, understand what steps to take, or safely preserve digital evidence.

SafeVoice addresses these challenges through three connected capabilities:

1. **Awareness:** Provides accessible information and AI-assisted guidance about digital safety and technology-facilitated abuse.
2. **Evidence preservation:** Allows users to capture screenshots and screen recordings and organize relevant digital evidence.
3. **Evidence understanding:** Uses automated extraction to identify relevant information from captured evidence, with authorized human review where appropriate.

SafeVoice is designed to support survivors, not replace professional, legal, or emergency assistance.

---

## Key Features

### 1. AI Awareness Assistant

An AI-powered assistant that helps users understand technology-facilitated abuse and explore appropriate safety measures.

Capabilities include:

- Conversational digital safety guidance.
- Explanations of common forms of online abuse.
- Practical safety recommendations.
- Survivor-centred responses to sensitive situations.
- Guidance for responding to sextortion and image-based threats.
- Supportive, non-judgmental communication.

### 2. Evidence Capture

Users can preserve digital evidence through two primary methods.

**Screenshot Capture**

- Capture individual screenshots.
- Save screenshots directly to the Evidence Vault.
- Automatically initiate information extraction.
- Associate extracted information with the original evidence.

**Screen Recording**

- Start and stop screen recordings.
- Capture digital interactions over time.
- Upload recording data in chunks.
- Extract relevant visual frames.
- Preserve recordings and associated evidence.

### 3. Evidence Vault

A centralized space for organizing preserved evidence.

Features include:

- Secure evidence storage.
- Screenshot and video evidence management.
- Associated extracted information.
- Evidence organization and retrieval.
- Controlled evidence-sharing workflows.

### 4. Automated Information Extraction

SafeVoice processes captured evidence to identify useful contextual information.

Depending on the available information in the capture, extraction may identify:

- Names and usernames.
- Account identifiers.
- Phone numbers.
- Message content.
- Dates and timestamps.
- Conversation participants.
- Other relevant source information.

Extracted information is stored separately and associated with its original evidence.

Automated extraction is not guaranteed to be accurate. Extracted details should be reviewed and corrected when necessary.

### 5. Authorized Evidence Review

Authorized personnel can review extracted information to identify inaccuracies and missing details.

The review process is intended to:

- Verify extracted information.
- Correct extraction mistakes.
- Improve evidence organization.
- Maintain a record of corrections.

Human review should not replace survivor consent or give reviewers unrestricted access to private evidence.

### 6. Safety and Privacy Features

SafeVoice incorporates privacy-conscious design considerations, including:

- Persistent Quick-Exit functionality.
- Controlled access to evidence.
- Authentication and authorization.
- Encrypted evidence storage.
- Expiring evidence-sharing links.
- Survivor-centred interaction design.

---

## Evidence Management

SafeVoice follows an evidence-preservation workflow:

```text
             USER
               |
       Capture Evidence
               |
        +------+------+
        |             |
     Screenshot   Recording
        |             |
        +------+------+
               |
        Evidence Vault
               |
      Automated Extraction
               |
       Extracted Metadata
               |
       Authorized Review
               |
       Verified Information
               |
       Organized Evidence
```

### Evidence Integrity

The original captured evidence should remain preserved independently of extracted information.

Corrections to extracted metadata should not silently modify the original screenshot or recording.

The system should maintain appropriate records of evidence access and corrections.

---

## AI Awareness Assistant

The assistant is designed around responsible, survivor-centred interaction.

Its principles include:

- **Non-judgment:** Never blame survivors for abuse.
- **Empathy:** Respond with supportive and respectful language.
- **Practical guidance:** Prioritize actionable safety information.
- **User autonomy:** Respect the survivor's decisions.
- **Responsible AI:** Provide guidance without presenting AI-generated conclusions as established facts.
- **Do no harm:** Avoid recommendations that could unnecessarily increase risk.

The assistant supports awareness and decision-making. It does not independently establish whether abuse occurred or provide definitive legal conclusions.

---

## Privacy and Security

Privacy and confidentiality are fundamental design considerations.

### Security Mechanisms

The system incorporates:

| Mechanism                 | Purpose                                      |
| ------------------------- | -------------------------------------------- |
| AES-256-GCM               | Encryption of evidence at rest               |
| Argon2id                  | Password hashing                             |
| TOTP                      | Time-based two-factor authentication         |
| Role-based access control | Restrict access according to permissions     |
| Expiring sharing links    | Limit the lifetime of shared evidence access |
| Quick Exit                | Provide a rapid way to leave the application |

### Important Privacy Considerations

- Evidence should only be accessible to authorized users.
- Access to sensitive evidence should follow consent and authorization policies.
- Encryption keys must be protected and managed securely.
- Temporary files and browser traces require additional security consideration.
- AI-generated extraction results must not be treated as automatically verified facts.

Quick Exit is a safety feature, not a guarantee that all browser, device, operating-system, or network traces are erased.

---

## Technology Stack

### Frontend

- Next.js 15
- React
- TypeScript
- Tailwind CSS

### Backend

- Python 3.11
- FastAPI
- SQLAlchemy 2
- Alembic
- Pydantic v2

### Security and Processing

- AES-256-GCM
- Argon2id
- TOTP
- FFmpeg
- Tesseract OCR
- Amharic OCR language support

### Testing and Deployment

- Vitest
- Docker
- Render (backend hosting)
- Vercel (frontend hosting)

---

## System Architecture

SafeVoice follows a frontend-backend architecture.

```text
              USER
                |
                v
       NEXT.JS FRONTEND
                |
                v
       NEXT.JS API PROXY
                |
                v
         FASTAPI BACKEND
                |
       +--------+---------+
       |        |         |
       v        v         v
   Database  Evidence   AI Services
             Storage
       |        |
       +--------+
                |
                v
       Evidence Management
```

The frontend communicates with the backend through API routes.

The backend handles authentication, evidence processing, database operations, extraction, and application services.

Alembic manages database schema migrations.

---

## Project Structure

The repository is organized into frontend and backend applications.

```text
herVoice/
│
├── frontend/
│   ├── app/
│   │   ├── api/
│   │   └── ...
│   ├── components/
│   ├── public/
│   ├── package.json
│   └── ...
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models/
│   │   ├── ...
│   │   └── seed/
│   ├── alembic/
│   │   └── versions/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── ...
│
└── README.md
```

_The structure above is representative; individual application modules may be organized into additional directories._

---

## Getting Started

### Prerequisites

Install the following:

- Python 3.11 or later.
- Node.js compatible with Next.js 15.
- npm.
- Git.
- FFmpeg.
- Tesseract OCR with Amharic language support.

### 1. Clone the Repository

```bash
git clone https://github.com/kalkidan404/herVoice.git
cd herVoice
```

### 2. Set Up the Backend

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Activate it on Linux/macOS:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend environment variables before running the application.

### 3. Initialize the Database

Run database migrations:

```bash
alembic upgrade head
```

Seed the database:

```bash
python -m app.seed.seed_data
```

### 4. Start the Backend

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend API:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 5. Set Up the Frontend

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Configure the frontend environment variables.

Start the development server:

```bash
npm run dev
```

Frontend:

```text
http://localhost:3000
```

---

## Environment Configuration

The application requires environment-specific configuration.

Examples of configuration categories include:

| Configuration             | Purpose                   |
| ------------------------- | ------------------------- |
| Database URL              | Database connection       |
| Field encryption key      | Evidence encryption       |
| Authentication secrets    | Secure authentication     |
| AI provider configuration | AI assistant integration  |
| Public base URL           | Application URL           |
| CORS origins              | Allowed browser origins   |
| Storage configuration     | Evidence storage location |

Use the project's existing settings definitions and environment templates to identify the exact variable names and required formats.

**Security warning:** Never commit `.env` files, passwords, API keys, authentication secrets, or encryption keys to GitHub.

Do not regenerate an encryption key when encrypted evidence already depends on it. Key rotation requires a controlled migration or re-encryption process.

---

## Deployment

SafeVoice uses separate frontend and backend deployments.

### Backend — Render

The backend is deployed as a Docker service.

Configuration:

- Repository: `kalkidan404/herVoice`
- Root directory: `backend/`
- Dockerfile: `backend/Dockerfile`

The container installs application dependencies and required processing tools.

Database migrations and seed initialization are performed during application startup.

### Frontend — Vercel

The frontend is deployed using Next.js.

Configuration:

- Repository: `kalkidan404/herVoice`
- Root directory: `frontend/`
- Framework: Next.js

Configure the frontend's server-side backend URL:

```env
API_INTERNAL_URL=https://hervoice-v460.onrender.com
```

Use the deployed backend origin without appending `/api`.

### Deployment Storage Warning

The default filesystem of many application hosting environments is ephemeral.

A persistent storage solution is necessary before relying on deployed storage for long-term preservation of sensitive evidence.

A successful application deployment alone does not establish production-grade evidence durability or confidentiality.

---

## Responsible AI

SafeVoice uses AI as an assistance mechanism rather than an authority.

The platform is designed to:

- Help users understand digital safety issues.
- Identify potentially relevant information in evidence.
- Organize extracted information.
- Support human review.

AI-generated results may contain errors, omissions, or incorrect interpretations.

The system should not:

- Automatically declare someone guilty of abuse.
- Present extracted information as independently verified.
- Make legal decisions.
- Replace trained human support.
- Override a survivor's decisions.

---

## Project Status

SafeVoice is under active development.

The project includes:

- Frontend and backend applications.
- Authentication and authorization infrastructure.
- Evidence capture workflows.
- Screenshot and screen-recording functionality.
- Evidence Vault.
- Automated evidence information extraction.
- Evidence review capabilities.
- AI awareness assistant.
- Database migrations and seed initialization.
- Privacy and security mechanisms.

Further validation is required for production deployment, including persistent evidence storage, security testing, access-control verification, and privacy assessment.

---

## Project Mission

SafeVoice aims to make digital safety support more accessible and help survivors preserve and understand their digital experiences without compromising their dignity, autonomy, or safety.

**Technology should empower survivors, not put them at greater risk.**
