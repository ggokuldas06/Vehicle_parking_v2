# 🚗 Vehicle Parking App - V2

**Modern Application Development II - Project**

A full-stack multi-user application for managing 4-wheeler vehicle parking using **Flask** (backend), **Vue.js** (frontend), **Redis + Celery** (asynchronous tasks), and **SQLite** (database). It supports role-based access for admins and users, handles real-time reservations, and includes scheduled jobs like reminders and monthly reports.

---

## 🔧 Tech Stack

| Layer       | Technology |
|-------------|------------|
| Backend     | Flask (REST APIs), SQLite |
| Frontend    | Vue.js, Bootstrap |
| Templates   | Jinja2 (only for entry point) |
| Caching     | Redis |
| Async Tasks | Celery |
| DB          | SQLite (programmatically created) |

---

## 👥 User Roles

### 🛠 Admin (Superuser)
- Only one admin (pre-created, no registration).
- Full control: create/edit/delete parking lots.
- Can add number of spots (not individual spot entries).
- View status of all parking lots/spots.
- View all registered users.
- View charts and analytics.

### 🚗 Registered User
- Register and log in.
- View parking lots and reserve available spots.
- Spot is automatically assigned.
- Can release/vacate spot.
- View reservation history and download CSV.
- View charts of their usage and parking spend.

---

## 📦 Features

### ✅ Core Functionalities
- **User Authentication** (role-based): Admin vs User.
- **Parking Lot Management**: Admin creates, edits, deletes.
- **Reservation System**: Users reserve spots in available lots.
- **Real-time Availability**: Updates on parking spot status.
- **Usage Tracking**: Timestamp-based cost calculation.
- **Dashboard**: Summary view and charts for admin and user.

### 🕐 Background Jobs
1. **Daily Reminder (Scheduled via Celery)**  
   - Sent to users who haven’t booked recently.
   - Email or Google Chat webhook (evening daily).

2. **Monthly Report (Scheduled Job)**  
   - HTML report of user parking activity.
   - Sent via email on 1st of every month.

3. **CSV Export (User-triggered Async Job)**  
   - User can download all their past reservations.
   - Done via background Celery job with email alert.

---

## 📈 Database Models

### 🧍 User
- `id`, `username`, `email`, `password_hash`, `role`

### 🅿️ Parking Lot
- `id`, `name`, `address`, `pin_code`, `price`, `number_of_spots`

### 🔲 Parking Spot
- `id`, `lot_id`, `status` (Available / Occupied)

### 📅 Reservation
- `id`, `spot_id`, `user_id`, `entry_time`, `exit_time`, `cost`, `vehicle_no`

> Additional fields may be present for optimization and tracking.

---

## 💻 Running the Project Locally

### 🗂 Prerequisites
- Python 3
- Node.js & npm
- Redis (running on port `6300`)
- Celery & Flask
- Vue CLI (optional)

### 🔌 Commands to Run

```bash

#1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 1. Install the dependencies
pip install -r requirements.txt
cd frontend
npm install

# 2. Start the backend server
python3 main.py

# 3. Start the frontend Vue server
cd frontend
npm install
npm run dev

# 4. Start Redis server (if not running)
redis-server --port 6300

# 5. Stop Redis (if needed)
redis-cli -p 6300 shutdown

# 6. Start Celery worker
celery --app=services.celery_service.celery_service worker --loglevel=info --pool=gevent

# 7. Start Celery beat for scheduled jobs
celery --app=services.celery_service.celery_service beat --loglevel=info
