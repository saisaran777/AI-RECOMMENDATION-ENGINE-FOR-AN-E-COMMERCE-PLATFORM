# 🛍️ AI Store - Project Setup Guide
This guide will help you **run the AI Store project locally** on your system step-by-step.

---

## 📌 Step 1: Clone the Project
```bash
git clone https://github.com/Sanjaykris20/AI-Store.git
cd AI-Store
```

---

## 📌 Step 2: Set Up a Virtual Environment
```bash
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
```

---

## 📌 Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 📌 Step 4: Configure Environment Variables
This project uses **Firebase Authentication**, which requires a `.env` file in the project root with the following variables:
FIREBASE_API_KEY=your_api_key
FIREBASE_AUTH_DOMAIN=your_auth_domain
FIREBASE_PROJECT_ID=your_project_id
FIREBASE_STORAGE_BUCKET=your_storage_bucket
FIREBASE_SENDER_ID=your_sender_id
FIREBASE_APP_ID=your_app_id
FIREBASE_DATABASE_URL=your_database_url

> ⚠️ The app will still run without these set, but sign-up/login will fail since Firebase auth depends on them.

---

## 🚀 Step 5: Initialize and Run
This project is built with **[Reflex](https://reflex.dev/)** (a Python web framework), not Node/React.

```bash
reflex init
reflex run
```

👉 App will be available at:
   http://localhost:3000

   (The backend API runs separately at http://127.0.0.1:8000 — you don't need to open this directly.)

---

## ⚠️ Common Errors & Fixes

### ❌ `reflex: command not found`
👉 Make sure your virtual environment is activated and dependencies were installed correctly (`pip install -r requirements.txt`).

### ❌ Firebase auth errors on signup/login
👉 Double check your `.env` file has all required Firebase variables set correctly.

### ❌ Blank Page / Not Loading
* Check the terminal running `reflex run` for errors
* Confirm you're visiting `http://127.0.0.1:8000`, not `localhost:3000`

---

## 🧪 Final Check
Make sure:
* App loads at `http://127.0.0.1:8000`
* UI is visible
* Signup/login works (if `.env` is configured)
* No errors in the terminal

---

## 🎯 Summary
| Step | Action                          |
| ---- | -------------------------------- |
| 1    | Clone the project                |
| 2    | Set up virtual environment       |
| 3    | Install dependencies             |
| 4    | Configure `.env` with Firebase keys |
| 5    | Run with `reflex init` + `reflex run` |

---

## 🚀 You're Ready!
Your AI Store project should now be running locally 🎉

---
💡 If you face any issues, check the terminal output carefully or debug step-by-step.
